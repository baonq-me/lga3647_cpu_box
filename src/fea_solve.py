"""Linear-elastic FEA of the CPU box: quadratic tetrahedra, stiffness matrix assembled on the GPU
(gpu_assembly.py), Jacobi-preconditioned conjugate gradients on the same GPU via CuPy.
usage: [ASM=gpu|cpu] [NPROC=n] fea_solve.py CASE DIR     (DIR holds PART.msh and params_PART.json from fea_mesh.py)
ASM=gpu (default) aborts when no GPU is present; ASM=cpu uses a cached matrix from cpu_assembly.py or
assembles with scikit-fem, and without CuPy the system is solved with pyamg multigrid + CG."""
import sys, json, time, types, numpy as np
from skfem import MeshTet, Basis, FacetBasis, ElementVector, ElementTetP2, asm, LinearForm
from skfem.models.elasticity import linear_elasticity, lame_parameters
try:
    import cupy as cp, cupyx.scipy.sparse as csp
except Exception:                       # no GPU: algebraic multigrid + CG on the CPU
    cp = None; import pyamg

CASE, DIR = sys.argv[1], sys.argv[2]
SUF = ""
part = "base" if "base" in CASE else "lid"
B = types.SimpleNamespace(**json.load(open(f"{DIR}/params_{part}.json")))
E, NU = 1600.0, 0.38
RHO_G = 1.27e-6 * 9.81
W_CPU = 0.112 * 9.81
lam, mu = lame_parameters(E, NU)
hx = B.IN_X / 2
T0 = time.time()
def log(*a): print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)

def solve(m, ib, K, f, D, note):
    I = ib.complement_dofs(D)
    Kc = K[I][:, I].tocsr(); fc = f[I]
    if cp is None:
        log(f"free dofs {len(I)}, nnz {Kc.nnz}; CPU multigrid")
        X = ib.doflocs[:, I]; comp0 = np.zeros(ib.N, int)
        for i in range(3): comp0[ib.nodal_dofs[i]] = i; comp0[ib.edge_dofs[i]] = i
        c = comp0[I]; Rb = np.zeros((len(I), 6))
        for i in range(3): Rb[c == i, i] = 1
        x_, y_, z_ = X - X.mean(1, keepdims=True)
        Rb[c == 0, 3] = -y_[c == 0]; Rb[c == 1, 3] = x_[c == 1]; Rb[c == 1, 4] = -z_[c == 1]; Rb[c == 2, 4] = y_[c == 2]; Rb[c == 2, 5] = -x_[c == 2]; Rb[c == 0, 5] = z_[c == 0]
        ml = pyamg.smoothed_aggregation_solver(Kc, B=Rb, max_coarse=500); log("multigrid hierarchy built")
        rs = []; uc = ml.solve(fc, tol=1e-8, accel="cg", maxiter=800, residuals=rs); it = len(rs)
        true_res = float(np.linalg.norm(fc - Kc @ uc) / np.linalg.norm(fc)); rn = true_res
        log(f"AMG-CG done: {it} it, true residual {true_res:.1e}")
        u = np.zeros(ib.N); u[I] = uc
    else:
        log(f"free dofs {len(I)}, nnz {Kc.nnz}; moving to GPU {cp.cuda.Device().id} ({cp.cuda.runtime.getDeviceProperties(cp.cuda.Device().id)['name'].decode()})")
        A = csp.csr_matrix(Kc); b = cp.asarray(fc); Minv = 1.0 / cp.asarray(Kc.diagonal())
        x = cp.zeros_like(b); r = b.copy(); z = Minv * r; p = z.copy(); rz = float(r @ z); bn = float(cp.linalg.norm(b)); it = 0
        while True:
            Ap = A @ p; a = rz / float(p @ Ap); x += a * p; r -= a * Ap; it += 1
            if it % 50 == 0:
                rn = float(cp.linalg.norm(r)) / bn
                if it % 2000 == 0: log(f"   it {it} rel res {rn:.2e}")
                if rn < 1e-8 or it >= 200000: break
            z = Minv * r; rz2 = float(r @ z); p = z + (rz2 / rz) * p; rz = rz2
        true_res = float(cp.linalg.norm(b - A @ x)) / bn
        log(f"CG done: {it} it, rel res {rn:.1e}, true residual {true_res:.1e}")
        u = np.zeros(ib.N); u[I] = cp.asnumpy(x)
        del A, b, x, r, z, p; cp.get_default_memory_pool().free_all_blocks()
    g = ib.interpolate(u).grad
    eps = 0.5 * (g + g.transpose(1, 0, 2, 3)); tr = eps[0, 0] + eps[1, 1] + eps[2, 2]
    s = 2 * mu * eps
    for i in range(3): s[i, i] += lam * tr
    vm = np.sqrt(0.5 * ((s[0, 0] - s[1, 1]) ** 2 + (s[1, 1] - s[2, 2]) ** 2 + (s[2, 2] - s[0, 0]) ** 2) + 3 * (s[0, 1] ** 2 + s[1, 2] ** 2 + s[0, 2] ** 2))
    vme = vm.mean(1); szz = s[2, 2].mean(1); cen = m.p[:, m.t].mean(1)
    k = int(np.argmax(vme)); kz = int(np.argmax(szz))
    ux, uy, uz = (u[ib.nodal_dofs[i]] for i in range(3)); disp = np.sqrt(ux ** 2 + uy ** 2 + uz ** 2); kd = int(np.argmax(disp))
    react = -(K @ u - f)[D]                                   # support reactions
    comp = np.zeros(ib.N, int)
    for i in range(3): comp[ib.nodal_dofs[i]] = i; comp[ib.edge_dofs[i]] = i
    R = [float(-react[comp[D] == i].sum()) for i in range(3)]
    applied = [float(f[comp == i].sum()) for i in range(3)]
    # stress away from the supports (clamped nodes give artificial peaks)
    dn = np.zeros(m.p.shape[1], bool); dn[np.unique(np.concatenate([np.where(np.isin(ib.nodal_dofs[i], D))[0] for i in range(3)]))] = True
    far = ~dn[m.t].any(0)
    kf = int(np.argmax(np.where(far, vme, 0))); kzf = int(np.argmax(np.where(far, szz, -1)))
    res = dict(case=CASE, mesh=DIR, note=note, tets=int(m.t.shape[1]), dofs=int(len(I)), cg_iters=it, true_rel_res=true_res,
               applied_N=applied, reaction_N=R,
               vm_max=float(vme[k]), vm_max_at=[round(float(v), 1) for v in cen[:, k]], vm_p999=float(np.percentile(vme, 99.9)),
               vm_max_away_from_supports=float(vme[kf]), vm_away_at=[round(float(v), 1) for v in cen[:, kf]],
               szz_tension_max=float(szz[kz]), szz_at=[round(float(v), 1) for v in cen[:, kz]],
               szz_tension_max_away=float(szz[kzf]), szz_away_at=[round(float(v), 1) for v in cen[:, kzf]],
               disp_max=float(disp[kd]), disp_at=[round(float(v), 1) for v in m.p[:, kd]], seconds=round(time.time() - T0))
    log(json.dumps(res))
    json.dump(res, open(f"{DIR}/res_{CASE}.json", "w"), indent=1)
    np.savez_compressed(f"{DIR}/field_{CASE}.npz", p=m.p.astype(np.float32), t=m.t.astype(np.int32), u=np.stack([ux, uy, uz]).astype(np.float32), vme=vme.astype(np.float32), szz=szz.astype(np.float32))

def slot_y(y): return ((y - B.Y0) % B.PITCH) < B.GAP
@LinearForm
def selfweight(v, w): return -RHO_G * v.value[2]
@LinearForm
def selfweight_y(v, w): return RHO_G * v.value[1]
@LinearForm
def one_z(v, w): return v.value[2]
@LinearForm
def one_y(v, w): return v.value[1]

m = MeshTet.load(f"{DIR}/{part}.msh")
ib = Basis(m, ElementVector(ElementTetP2()))
log(CASE, "mesh", m.t.shape[1], "tets; assembling")
import os, multiprocessing as mp, scipy.sparse as sps
NPROC = int(os.environ.get("NPROC", "1"))
CACHE = f"{DIR}/K_{part}.npz"
if os.environ.get("ASM", "gpu") == "gpu" and cp is None: raise SystemExit("ASM=gpu requested but no GPU/CuPy available")
if cp is not None and os.environ.get("ASM", "gpu") == "gpu":      # assemble on the GPU (seconds instead of minutes)
    import gpu_assembly
    K, FG_Z, FG_Y = gpu_assembly.assemble(m, ib, lam, mu, RHO_G, log=log)
elif os.path.exists(CACHE):                   # stiffness matrix assembled once per mesh (possibly on another machine)
    z = np.load(CACHE); K = sps.csr_matrix((z["data"], z["indices"], z["indptr"]), shape=tuple(z["shape"]))
    z = np.load(f"{DIR}/F_{part}.npz"); FG_Z, FG_Y = z["FG_Z"], z["FG_Y"]
    assert K.shape[0] == ib.N and int(z["tets"]) == m.t.shape[1]
    log("loaded cached stiffness matrix", CACHE)
else:
    def _chunk(idx):
        sub = Basis(m, ib.elem, elements=idx)
        return asm(linear_elasticity(lam, mu), sub).tocsr(), asm(selfweight, sub), asm(selfweight_y, sub)
    if NPROC > 1:
        chunks = np.array_split(np.arange(m.t.shape[1]), NPROC * 2)
        with mp.get_context("fork").Pool(NPROC) as pool:
            parts = pool.map(_chunk, chunks, chunksize=1)
        ks = [p[0] for p in parts]
        while len(ks) > 1:                      # pairwise sum of the per-chunk matrices
            ks = [ks[i] + ks[i + 1] if i + 1 < len(ks) else ks[i] for i in range(0, len(ks), 2)]
        K = ks[0].tocsr()
        FG_Z = sum(p[1] for p in parts); FG_Y = sum(p[2] for p in parts)
        del parts
    else:
        K = asm(linear_elasticity(lam, mu), ib).tocsr(); FG_Z = asm(selfweight, ib); FG_Y = asm(selfweight_y, ib)

log("stiffness matrix ready", K.shape, K.nnz)
if part == "base":
    floor = m.facets_satisfying(lambda x: (np.abs(x[2] - B.ZF) < 1e-6) & (np.abs(x[0]) < hx) & slot_y(x[1]), boundaries_only=True)
    a = asm(one_z, FacetBasis(m, ib.elem, facets=floor))
    f_cpu = -(B.N * W_CPU / a.sum()) * a
    fg = FG_Z
    if CASE == "LC1_base_on_table":
        solve(m, ib, K, fg + f_cpu, ib.get_dofs(lambda x: x[2] < 1e-6).all(), f"bottom fully supported; {B.N} CPUs + self-weight")
    if CASE == "LC2_base_carried_by_ends":
        D = ib.get_dofs(lambda x: (x[2] < 1e-6) & (np.abs(x[1]) > B.OUT_Y / 2 - 10)).all()
        solve(m, ib, K, fg + f_cpu, D, f"supported only on 10 mm strips at both short ends; {B.N} CPUs + self-weight")
    if CASE == "LC3_base_held_one_end":
        D = ib.get_dofs(lambda x: (x[1] < -B.OUT_Y / 2 + 25) & (x[2] < B.SHOULDER + 1e-6) & ((x[2] < 1e-6) | (np.abs(x[0]) > B.OUT_X / 2 - 1e-6))).all()
        solve(m, ib, K, fg + f_cpu, D, f"gripped at one short end of the plinth only (25 mm); {B.N} CPUs + self-weight")
    if CASE == "LC4_base_on_end_cpus_on_rails":
        rails = m.facets_satisfying(lambda x: (np.abs(((x[1] - B.Y0) % B.PITCH) - B.GAP) < 1e-6) & (np.abs(x[0]) < hx) & (x[2] > B.ZF), boundaries_only=True)
        ay = asm(one_y, FacetBasis(m, ib.elem, facets=rails))
        D = ib.get_dofs(lambda x: x[1] > B.OUT_Y / 2 - 1e-6).all()
        solve(m, ib, K, FG_Y + (B.N * W_CPU / ay.sum()) * ay, D, "box standing on one short end; CPU weight carried by rails/dividers")
else:
    rim = ib.get_dofs(lambda x: x[2] < B.SHOULDER + 1e-6).all()
    top = m.facets_satisfying(lambda x: np.abs(x[2] - B.Z_TOTAL) < 1e-6, boundaries_only=True)
    ceil = m.facets_satisfying(lambda x: np.abs(x[2] - B.Z_CEIL) < 1e-6, boundaries_only=True)
    at = asm(one_z, FacetBasis(m, ib.elem, facets=top)); ac = asm(one_z, FacetBasis(m, ib.elem, facets=ceil))
    if CASE == "LC5_lid_stack_100N":
        solve(m, ib, K, -(100.0 / at.sum()) * at + FG_Z, rim, "100 N spread on lid top, lid on base shoulder (dividers not counted)")
    if CASE == "LC6_lid_inverted_cpus":
        solve(m, ib, K, (B.N * W_CPU / ac.sum()) * ac, rim, f"inverted: {B.N} CPUs on the lid ceiling, lid held at rim")
