"""Compare the GPU-assembled stiffness matrix with scikit-fem's CPU assembly.
usage: test_gpu_assembly.py MESH.msh [compare]   ('compare' also runs the CPU reference; use a small mesh)"""
import sys, time, numpy as np
from skfem import MeshTet, Basis, ElementVector, ElementTetP2, asm, LinearForm
from skfem.models.elasticity import linear_elasticity, lame_parameters
import gpu_assembly
lam, mu = lame_parameters(1600.0, 0.38); RHO_G = 1.27e-6 * 9.81
@LinearForm
def sw(v, w): return -RHO_G * v.value[2]
t = time.time(); m = MeshTet.load(sys.argv[1]); ib = Basis(m, ElementVector(ElementTetP2())); print(f"mesh+basis {time.time()-t:.1f}s, tets {m.t.shape[1]}", flush=True)
K, fz, fy = gpu_assembly.assemble(m, ib, lam, mu, RHO_G)
if len(sys.argv) > 2:
    t = time.time(); K0 = asm(linear_elasticity(lam, mu), ib).tocsr(); f0 = asm(sw, ib); print(f"CPU reference, 1 process: {time.time()-t:.1f}s")
    d = abs(K - K0); print("max |K_gpu - K_cpu| =", d.max(), "; max |K| =", abs(K0).max(), "; rel", d.max() / abs(K0).max())
    print("self-weight max diff", abs(fz - f0).max(), "of", abs(f0).max(), "; symmetric:", abs(K - K.T).max())
