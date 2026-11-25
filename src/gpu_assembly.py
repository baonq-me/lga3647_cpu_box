"""Stiffness-matrix assembly on the GPU (CuPy) for linear elasticity on quadratic tetrahedra.
Produces the same matrix and self-weight vectors, in the same degree-of-freedom numbering,
as scikit-fem's  asm(linear_elasticity(lam, mu), Basis(mesh, ElementVector(ElementTetP2()))).
Element matrices are computed in batches on the GPU, emitted as coordinate triplets, and
merged by CuPy's COO -> CSR conversion (which sums duplicates)."""
import time, numpy as np, scipy.sparse as sps
import cupy as cp, cupyx, cupyx.scipy.sparse as csp
from skfem import ElementTetP2

A_, B_ = 0.5854101966249685, 0.1381966011250105            # 4-point rule, exact for degree 2
XQ = np.array([[B_, A_, B_, B_], [B_, B_, A_, B_], [B_, B_, B_, A_]]); WQ = 1.0 / 24.0

def local_layout(ib):
    """li[a, c] = local index (0..29) of the vector basis function 'scalar function a, component c'."""
    sc = ElementTetP2()
    sval = np.array([sc.lbasis(XQ, a)[0] for a in range(10)])          # (10, nq)
    sgrad = np.array([sc.lbasis(XQ, a)[1] for a in range(10)])         # (10, 3, nq)
    li = -np.ones((10, 3), int)
    for i in range(30):
        v = np.asarray(ib.elem.gbasis(ib.mapping, XQ, i, tind=np.array([0]))[0].value)[:, 0, :]   # (3, nq)
        c = int(np.argmax(np.abs(v).sum(1))); a = int(np.argmin(np.abs(sval - v[c]).sum(1)))
        assert np.allclose(v[c], sval[a]) and np.allclose(np.delete(v, c, 0), 0) and li[a, c] < 0
        li[a, c] = i
    assert (li >= 0).all()
    return li, sval, sgrad

def assemble(m, ib, lam, mu, rho_g, chunk=40000, log=print):
    t0 = time.time(); N = ib.N; nel = m.t.shape[1]
    li, sval, sgrad = local_layout(ib)
    D = cp.asarray(np.ascontiguousarray(ib.element_dofs[li.ravel()].T).astype(np.int32)).reshape(nel, 10, 3)   # [e, a, c]
    P = cp.asarray(m.p.T); T = cp.asarray(m.t.T.astype(np.int64))
    dref = cp.asarray(sgrad)                                    # [a, k, q]
    phis = cp.asarray(sval.sum(1) * WQ)                         # integral weight of each scalar function / |detJ|
    eye = cp.eye(3)
    fz = cp.zeros(N); fy = cp.zeros(N); K = None; pend = []
    for s in range(0, nel, chunk):
        t = T[s:s + chunk]; E = t.shape[0]; d = D[s:s + chunk]
        x0 = P[t[:, 0]]; J = cp.stack([P[t[:, 1]] - x0, P[t[:, 2]] - x0, P[t[:, 3]] - x0], axis=2)   # columns
        det = cp.abs(cp.linalg.det(J)); iJ = cp.linalg.inv(J)                                       # iJ[e, k, c]
        G = cp.einsum("akq,ekc->eqac", dref, iJ).reshape(E, XQ.shape[1], 30)                          # d(phi_a)/dx_c
        S = (cp.matmul(G.transpose(0, 2, 1), G) * (det * WQ)[:, None, None]).reshape(E, 10, 3, 10, 3)   # [e,a,c,b,d]
        tr = cp.einsum("eakbk->eab", S)
        Ke = lam * S + mu * S.transpose(0, 1, 4, 3, 2) + mu * tr[:, :, None, :, None] * eye[None, None, :, None, :]
        del S, G, tr
        rows = cp.broadcast_to(d[:, :, :, None, None], Ke.shape).ravel(); cols = cp.broadcast_to(d[:, None, None, :, :], Ke.shape).ravel()
        Kc = csp.coo_matrix((Ke.ravel(), (rows, cols)), shape=(N, N)).tocsr()
        del Ke, rows, cols
        w = det[:, None] * phis[None, :]
        cupyx.scatter_add(fz, d[:, :, 2], -rho_g * w); cupyx.scatter_add(fy, d[:, :, 1], rho_g * w)
        pend.append(Kc)
        while len(pend) > 1 and pend[-1].nnz >= pend[-2].nnz * 0.7:        # merge similar-sized pieces (keeps additions cheap)
            b = pend.pop(); a = pend.pop(); pend.append(a + b)
        cp.get_default_memory_pool().free_all_blocks()
    while len(pend) > 1:
        b = pend.pop(); a = pend.pop(); pend.append(a + b); cp.get_default_memory_pool().free_all_blocks()
    K = pend[0]; cp.cuda.Stream.null.synchronize(); t1 = time.time()
    Kh = sps.csr_matrix((cp.asnumpy(K.data), cp.asnumpy(K.indices), cp.asnumpy(K.indptr)), shape=(N, N))
    FZ, FY = cp.asnumpy(fz), cp.asnumpy(fy)
    peak = cp.get_default_memory_pool().total_bytes() / 2 ** 30
    del K, pend, D, P, T; cp.get_default_memory_pool().free_all_blocks()
    log(f"GPU assembly: {nel} tets, {N} dofs, nnz {Kh.nnz}; {t1 - t0:.1f}s on GPU + {time.time() - t1:.1f}s copy back; GPU memory pool {peak:.1f} GiB")
    return Kh, FZ, FY
