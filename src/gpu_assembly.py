"""Stiffness-matrix assembly on the GPU (CuPy) for linear elasticity on quadratic tetrahedra.
Produces the same matrix and self-weight vectors, in the same degree-of-freedom numbering,
as scikit-fem's  asm(linear_elasticity(lam, mu), Basis(mesh, ElementVector(ElementTetP2()))).
Element matrices are computed in batches on the GPU, emitted as coordinate triplets, and
merged by CuPy's COO -> CSR conversion (which sums duplicates)."""
import time, numpy as np, scipy.sparse as sps
try:
    import cupy as cp, cupyx, cupyx.scipy.sparse as csp
    GPU = True
except Exception:                 # no GPU: the per-point-material routines below fall back to NumPy / SciPy (same arithmetic, slower)
    cp, csp, GPU = np, sps, False
def _free():
    if GPU: cp.get_default_memory_pool().free_all_blocks()
def _host(a): return cp.asnumpy(a) if GPU else np.asarray(a)
def _scatter(target, idx, val):
    if GPU: cupyx.scatter_add(target, idx, val)
    else: np.add.at(target, idx, val)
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

# ---- direction-dependent material (as-printed model) -------------------------------------------------------
# strain (xx, yy, zz, yz, xz, xy) = TS[s, i, c] * d(u_i)/d(x_c)
TS = np.zeros((6, 3, 3))
for _s, (_i, _c) in enumerate(((0, 0), (1, 1), (2, 2))): TS[_s, _i, _c] = 1
for _s, (_i, _c) in zip((3, 4, 5), ((1, 2), (0, 2), (0, 1))): TS[_s, _i, _c] = TS[_s, _c, _i] = 1

def quad_points(m):
    """Physical coordinates of the 4 quadrature points of every tetrahedron -> [nel, 4, 3]."""
    P = m.p.T[m.t.T]; x0 = P[:, 0]; J = np.stack([P[:, 1] - x0, P[:, 2] - x0, P[:, 3] - x0], axis=2)
    return x0[:, None, :] + np.einsum("ekc,cq->eqk", J, XQ)

def _geometry(P, t, dref):
    x0 = P[t[:, 0]]; J = cp.stack([P[t[:, 1]] - x0, P[t[:, 2]] - x0, P[t[:, 3]] - x0], axis=2)
    det = cp.abs(cp.linalg.det(J)); iJ = cp.linalg.inv(J)
    G = cp.einsum("akq,ekc->eqac", dref, iJ)                                                   # d(phi_a)/dx_c at each point
    B = cp.einsum("sic,eqac->eqsai", cp.asarray(TS), G).reshape(t.shape[0], XQ.shape[1], 6, 30)   # strain-displacement, local dof = 3a + i
    return det, B

def assemble_general(m, ib, Cq, rho_q=None, chunk=20000, log=print):
    """Stiffness matrix for a stiffness that differs per quadrature point.  Cq(s, e) -> CuPy array [e - s, 4, 6, 6].
    Returns K (scipy CSR) and the unit-gravity load vectors: f[c] = integral of rho * v_c  (rho_q [nel, 4]; 1 if None)."""
    t0 = time.time(); N = ib.N; nel = m.t.shape[1]
    li, sval, sgrad = local_layout(ib)
    D = cp.asarray(np.ascontiguousarray(ib.element_dofs[li.ravel()].T).astype(np.int32))        # [e, 30], local dof = 3a + i
    P = cp.asarray(m.p.T); T = cp.asarray(m.t.T.astype(np.int64)); dref = cp.asarray(sgrad); sv = cp.asarray(sval)
    F = cp.zeros((3, N)); pend = []
    for s in range(0, nel, chunk):
        t = T[s:s + chunk]; E = t.shape[0]; d = D[s:s + chunk]
        det, B = _geometry(P, t, dref)
        C = Cq(s, s + E)
        Ke = cp.matmul(B.transpose(0, 1, 3, 2), cp.matmul(C * (det * WQ)[:, None, None, None], B)).sum(1)
        rows = cp.broadcast_to(d[:, :, None], Ke.shape).ravel(); cols = cp.broadcast_to(d[:, None, :], Ke.shape).ravel()
        Kc = csp.coo_matrix((Ke.ravel(), (rows, cols)), shape=(N, N)).tocsr()
        del Ke, rows, cols, B, C
        r = cp.ones((E, XQ.shape[1])) if rho_q is None else cp.asarray(rho_q[s:s + E])
        w = cp.einsum("eq,aq->ea", r, sv) * (det * WQ)[:, None]                                 # integral of rho * phi_a
        d3 = d.reshape(E, 10, 3)
        for c in range(3): _scatter(F[c], d3[:, :, c], w)
        pend.append(Kc)
        while len(pend) > 1 and pend[-1].nnz >= pend[-2].nnz * 0.7:
            b = pend.pop(); a = pend.pop(); pend.append(a + b)
        _free()
    while len(pend) > 1:
        b = pend.pop(); a = pend.pop(); pend.append(a + b); _free()
    K = pend[0]; t1 = time.time()
    Kh = sps.csr_matrix((_host(K.data), _host(K.indices), _host(K.indptr)), shape=(N, N)); Fh = _host(F)
    peak = cp.get_default_memory_pool().total_bytes() / 2 ** 30 if GPU else 0.0
    del K, pend, D, P, T; _free()
    log(f"{'GPU' if GPU else 'CPU'} assembly (per-point material): {nel} tets, {N} dofs, nnz {Kh.nnz}; {t1 - t0:.1f}s on GPU + {time.time() - t1:.1f}s copy back; GPU memory pool {peak:.1f} GiB")
    return Kh, Fh

def strain_stress(m, ib, u, Cq, chunk=40000):
    """Strain and stress at the 4 quadrature points of every element -> eps, sig as NumPy [nel, 4, 6]."""
    nel = m.t.shape[1]; li, sval, sgrad = local_layout(ib)
    D = np.ascontiguousarray(ib.element_dofs[li.ravel()].T); P = cp.asarray(m.p.T); dref = cp.asarray(sgrad); ug = cp.asarray(u)
    eps = np.zeros((nel, XQ.shape[1], 6), np.float32); sig = np.zeros_like(eps)
    for s in range(0, nel, chunk):
        t = cp.asarray(m.t.T[s:s + chunk].astype(np.int64)); _, B = _geometry(P, t, dref)
        e = cp.einsum("eqsi,ei->eqs", B, ug[cp.asarray(D[s:s + chunk])]); sg = cp.einsum("eqst,eqt->eqs", Cq(s, s + t.shape[0]), e)
        eps[s:s + chunk] = _host(e); sig[s:s + chunk] = _host(sg)
    _free()
    return eps, sig

def assemble_mass(m, ib, rho_e, chunk=100000):
    """Consistent mass matrix (scipy CSR) for a density per element; element matrix = |det J| * rho * reference matrix."""
    from skfem import MeshTet, Basis, BilinearForm
    li, _, _ = local_layout(ib); N = ib.N; nel = m.t.shape[1]
    rb = Basis(MeshTet.init_refdom(), ElementTetP2())
    Mg = BilinearForm(lambda u, v, w: u * v).assemble(rb).toarray(); ed = rb.element_dofs[:, 0]; Mref = Mg[np.ix_(ed, ed)]     # integral over the reference tet
    P = m.p.T[m.t.T]; det = np.abs(np.linalg.det(np.stack([P[:, 1] - P[:, 0], P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]], axis=2)))
    Dh = np.ascontiguousarray(ib.element_dofs[li.ravel()].T).reshape(nel, 10, 3); M = None
    for s in range(0, nel, chunk):
        sc = (det[s:s + chunk] * rho_e[s:s + chunk])[:, None, None] * Mref[None]
        for c in range(3):
            d = Dh[s:s + chunk, :, c]; part = sps.coo_matrix((sc.ravel(), (np.broadcast_to(d[:, :, None], sc.shape).ravel(), np.broadcast_to(d[:, None, :], sc.shape).ravel())), shape=(N, N)).tocsr()
            M = part if M is None else M + part
    return M
