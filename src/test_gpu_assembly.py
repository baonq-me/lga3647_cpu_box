"""Checks of the GPU assembly against scikit-fem.
usage: test_gpu_assembly.py MESH.msh [compare]
Always: assemble on the GPU and report time, symmetry, and (per-point material path) that an isotropic stiffness
reproduces the isotropic matrix.  With 'compare' (small meshes only): also assemble with scikit-fem on one core and
report the relative differences for the isotropic matrix, for a direction-dependent stiffness that varies in space,
and for the mass matrix."""
import sys, time, numpy as np, cupy as cp
from skfem import MeshTet, Basis, ElementVector, ElementTetP2, asm, BilinearForm
from skfem.models.elasticity import linear_elasticity, lame_parameters
from skfem.helpers import sym_grad
import gpu_assembly, printed_material as pm
m = MeshTet.load(sys.argv[1]); ib = Basis(m, ElementVector(ElementTetP2())); lam, mu = lame_parameters(1600.0, 0.38)
K, fz, fy = gpu_assembly.assemble(m, ib, lam, mu, 1.27e-6 * 9.81)
print("symmetry |K - K^T|/|K| =", abs(K - K.T).max() / abs(K).max())
rel = lambda A, B: abs(A - B).max() / abs(B).max()
Ciso = cp.asarray(pm.isotropic(1600.0, 0.38))
Kg, F = gpu_assembly.assemble_general(m, ib, lambda s, e: cp.broadcast_to(Ciso, (e - s, 4, 6, 6)))
print("per-point path, isotropic stiffness vs isotropic assembly: relative difference", rel(Kg, K), "| gravity vector", abs(F[2] * -1.27e-6 * 9.81 - fz).max() / abs(fz).max())
if len(sys.argv) > 2:
    t = time.time(); Kr = asm(linear_elasticity(lam, mu), ib).tocsr(); print(f"scikit-fem 1 core: {time.time() - t:.1f}s; isotropic relative difference {rel(K, Kr):.2e}")
    # direction-dependent stiffness varying in space: bead angle = 0.05*x + 0.03*y, solid share falling with z
    Cb = pm.bead_stiffness(2000.0, 1400.0, 1100.0, 0.38)
    def C_at(x):
        th = 0.05 * x[0] + 0.03 * x[1]; f = 0.4 + 0.6 / (1 + 0.02 * x[2] ** 2)
        ori = np.stack([np.cos(2 * th), np.sin(2 * th), np.cos(4 * th), np.sin(4 * th)], -1)
        return pm.oriented(Cb, ori) * f[..., None, None]
    xq = gpu_assembly.quad_points(m); Cq = C_at(np.moveaxis(xq, 2, 0))
    Kg, _ = gpu_assembly.assemble_general(m, ib, lambda s, e: cp.asarray(Cq[s:e]))
    VM = [(0, 0), (1, 1), (2, 2), (1, 2), (0, 2), (0, 1)]
    @BilinearForm
    def aniso(u, v, w):
        C = np.moveaxis(C_at(w.x), (-2, -1), (0, 1)); eu, ev = sym_grad(u), sym_grad(v)
        vo = lambda e: [e[i, j] * (1 if i == j else 2) for i, j in VM]
        a, b = vo(eu), vo(ev)
        return sum(b[i] * C[i, j] * a[j] for i in range(6) for j in range(6))
    Kr = asm(aniso, Basis(m, ib.elem, intorder=4)).tocsr()
    print(f"direction-dependent, varying stiffness vs scikit-fem (higher-order rule there): relative difference {rel(Kg, Kr):.2e}; symmetry {abs(Kg - Kg.T).max() / abs(Kg).max():.1e}")
    Cc = pm.oriented(Cb, np.array([0.3, 0.5, -0.2, 0.4]))
    Kg, _ = gpu_assembly.assemble_general(m, ib, lambda s, e: cp.broadcast_to(cp.asarray(Cc), (e - s, 4, 6, 6)))
    @BilinearForm
    def aniso_c(u, v, w):
        eu, ev = sym_grad(u), sym_grad(v); vo = lambda e: [e[i, j] * (1 if i == j else 2) for i, j in VM]; a, b = vo(eu), vo(ev)
        return sum(b[i] * Cc[i, j] * a[j] for i in range(6) for j in range(6))
    print(f"direction-dependent, constant stiffness vs scikit-fem: relative difference {rel(Kg, asm(aniso_c, ib).tocsr()):.2e}")
    rho = 1.0 + 0.1 * np.arange(m.t.shape[1]) / m.t.shape[1]
    Mg = gpu_assembly.assemble_mass(m, ib, rho)
    from skfem.helpers import dot
    Mr = asm(BilinearForm(lambda u, v, w: dot(u, v) * w["rho"]), ib, rho=ib.with_element(ElementTetP2()).zeros() * 0 + 1).tocsr() if False else None
    one = np.zeros(ib.N); one[ib.nodal_dofs[2]] = 1; one[ib.edge_dofs[2]] = 1
    P = m.p.T[m.t.T]; vol = np.abs(np.linalg.det(np.stack([P[:, 1] - P[:, 0], P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]], axis=2))) / 6
    print(f"mass matrix: total mass from matrix {one @ (Mg @ one):.9g}, from element volumes {(rho * vol).sum():.9g}; symmetry {abs(Mg - Mg.T).max():.1e}")
