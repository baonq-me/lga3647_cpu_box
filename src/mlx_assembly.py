"""Stiffness-matrix assembly on an Apple GPU (MLX, Metal) for linear elasticity on quadratic tetrahedra: the same
arithmetic as gpu_assembly.assemble (CuPy), in the same degree-of-freedom numbering as scikit-fem.
Differences forced by the hardware and the library:
  - Apple GPUs compute in float32 (no float64 on Metal), so the matrix agrees with scikit-fem to about 1e-7, not 1e-15;
  - MLX has no sparse matrices, so the coordinate triplets are merged on the GPU by sorting the keys row * N + col and
    summing equal keys (scatter-add), batch by batch, with similar-sized pieces merged pairwise as in gpu_assembly.py.
usage (benchmark):  mlx_assembly.py MESH.msh [compare]      'compare' also assembles with scikit-fem (small meshes only)."""
import os, sys, time, resource, numpy as np, scipy.sparse as sps
import mlx.core as mx
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpu_assembly import local_layout, XQ, WQ

def _inv_det(J):                          # 3x3 inverse and |det| per element, written out (mx.linalg.inv runs on the CPU only)
    a, b, c = J[:, 0, 0], J[:, 0, 1], J[:, 0, 2]; d, e, f = J[:, 1, 0], J[:, 1, 1], J[:, 1, 2]; g, h, i = J[:, 2, 0], J[:, 2, 1], J[:, 2, 2]
    A, B, C = e * i - f * h, -(d * i - f * g), d * h - e * g
    det = a * A + b * B + c * C
    inv = mx.stack([mx.stack([A, -(b * i - c * h), b * f - c * e], 1), mx.stack([B, a * i - c * g, -(a * f - c * d)], 1),
                    mx.stack([C, -(a * h - b * g), a * e - b * d], 1)], 1) / det[:, None, None]
    return inv, mx.abs(det)

def _dedupe(r, c, vals, N):              # sort by row * N + col and sum equal entries -> unique sorted (row, col), summed values
    o = mx.argsort(r.astype(mx.int64) * N + c.astype(mx.int64)); r, c, v = r[o], c[o], vals[o]     # 64-bit key for sorting only:
    new = mx.concatenate([mx.array([True]), (r[1:] != r[:-1]) | (c[1:] != c[:-1])])                   # GPU scatter takes 32-bit integers
    seg = mx.cumsum(new.astype(mx.int32)) - 1; n = int(seg[-1].item()) + 1
    z = mx.zeros((n,), dtype=mx.int32)
    return (z.at[seg].add(mx.where(new, r, 0)), z.at[seg].add(mx.where(new, c, 0)), mx.zeros((n,), dtype=v.dtype).at[seg].add(v))

def _merge(a, b, N): return _dedupe(mx.concatenate([a[0], b[0]]), mx.concatenate([a[1], b[1]]), mx.concatenate([a[2], b[2]]), N)

def assemble(m, ib, lam, mu, rho_g, chunk=40000, log=print):
    t0 = time.time(); N = ib.N; nel = m.t.shape[1]
    li, sval, sgrad = local_layout(ib)
    D = mx.array(np.ascontiguousarray(ib.element_dofs[li.ravel()].T).astype(np.int32)).reshape(nel, 10, 3)
    P = mx.array(m.p.T.astype(np.float32)); T = mx.array(m.t.T.astype(np.int32))
    dref = mx.array(sgrad.astype(np.float32)); phis = mx.array((sval.sum(1) * WQ).astype(np.float32)); eye = mx.eye(3)
    fz = mx.zeros((N,)); fy = mx.zeros((N,)); pend = []
    for s in range(0, nel, chunk):
        t = T[s:s + chunk]; E = t.shape[0]; d = D[s:s + chunk]
        x0 = P[t[:, 0]]; J = mx.stack([P[t[:, 1]] - x0, P[t[:, 2]] - x0, P[t[:, 3]] - x0], axis=2)
        iJ, det = _inv_det(J)
        G = mx.einsum("akq,ekc->eqac", dref, iJ).reshape(E, XQ.shape[1], 30)
        S = (mx.matmul(G.transpose(0, 2, 1), G) * (det * WQ)[:, None, None]).reshape(E, 10, 3, 10, 3)
        tr = mx.einsum("eakbk->eab", S)
        Ke = lam * S + mu * S.transpose(0, 1, 4, 3, 2) + mu * tr[:, :, None, :, None] * eye[None, None, :, None, :]
        rows = mx.broadcast_to(d[:, :, :, None, None], Ke.shape).reshape(-1); cols = mx.broadcast_to(d[:, None, None, :, :], Ke.shape).reshape(-1)
        pend.append(_dedupe(rows, cols, Ke.reshape(-1), N))
        w = det[:, None] * phis[None, :]
        fz = fz.at[d[:, :, 2].reshape(-1)].add((-rho_g * w).reshape(-1)); fy = fy.at[d[:, :, 1].reshape(-1)].add((rho_g * w).reshape(-1))
        mx.eval(pend[-1], fz, fy)
        while len(pend) > 1 and pend[-1][0].size >= pend[-2][0].size * 0.7:
            b = pend.pop(); a = pend.pop(); pend.append(_merge(a, b, N)); mx.eval(pend[-1])
    while len(pend) > 1:
        b = pend.pop(); a = pend.pop(); pend.append(_merge(a, b, N)); mx.eval(pend[-1])
    rows, cols, vals = pend[0]
    indptr = mx.concatenate([mx.zeros((1,), dtype=mx.int64), mx.cumsum(mx.zeros((N,), dtype=mx.int32).at[rows].add(mx.ones_like(rows)).astype(mx.int64))])
    mx.eval(indptr, cols, vals); t1 = time.time()
    K = sps.csr_matrix((np.array(vals).astype(np.float64), np.array(cols), np.array(indptr)), shape=(N, N))
    FZ, FY = np.array(fz).astype(np.float64), np.array(fy).astype(np.float64)
    peak = mx.get_peak_memory() / 2 ** 30
    log(f"Apple GPU assembly (MLX, float32): {nel} tets, {N} dofs, nnz {K.nnz}; {t1 - t0:.1f}s on GPU + {time.time() - t1:.1f}s to SciPy; peak GPU memory {peak:.1f} GiB")
    return K, FZ, FY

if __name__ == "__main__":
    from skfem import MeshTet, Basis, ElementVector, ElementTetP2
    from skfem.models.elasticity import lame_parameters
    mx.set_default_device(mx.gpu); mx.reset_peak_memory()
    m = MeshTet.load(sys.argv[1]); ib = Basis(m, ElementVector(ElementTetP2())); lam, mu = lame_parameters(1600.0, 0.38); rho_g = 1.27e-6 * 9.81
    K, fz, fy = assemble(m, ib, lam, mu, rho_g)
    print(f"{mx.device_info().get('device_name', 'Apple GPU')} | {os.path.basename(sys.argv[1])} | peak system RAM of the process {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 30:.1f} GiB | MLX {mx.__version__}")
    if len(sys.argv) > 2 and sys.argv[2] == "compare":
        from skfem import asm
        from skfem.models.elasticity import linear_elasticity
        t = time.time(); Kc = asm(linear_elasticity(lam, mu), ib); print(f"CPU reference, 1 process: {time.time() - t:.1f}s")
        d = abs(K - Kc).max(); print("max |K_mlx - K_cpu| =", d, "; max |K| =", abs(Kc).max(), "; rel", d / abs(Kc).max(), "; symmetric:", abs(K - K.T).max())
