"""Linear-elastic FEA of the CPU box: quadratic tetrahedra, stiffness matrix assembled on the GPU
(gpu_assembly.py), solved on the same GPU with NVIDIA cuDSS (default) or Jacobi-preconditioned conjugate gradients.
usage: [ASM=gpu|cpu] [SOLVER=cudss|cg] [NPROC=n] [OUT=dir] [GCODE=part.gcode] [SCALE=s] [LOAD_N=n] fea_solve.py CASE[,CASE...] DIR
Several cases of one part, separated by commas, share one mesh, one material labelling and one matrix assembly.
DIR holds PART.msh and params_PART.json (from fea_mesh.py or fea_mesh_stl.py); results go to OUT (default DIR).
Without GCODE the material is solid, isotropic PETG.  With GCODE the material at every quadrature point comes from
the sliced print (gcode_regions.py, printed_material.py): walls and skins with their bead directions, sparse infill
as its effective stiffness, unfilled gaps as nearly nothing.  SCALE multiplies all stiffnesses (heat, creep).
ASM=gpu (default) aborts when no GPU is present.  ASM=cpu: solid material uses a cached matrix from cpu_assembly.py or
assembles with scikit-fem, the as-printed material is assembled with NumPy; without CuPy the system is solved with
pyamg multigrid + CG.
SOLVER=cudss (default): NVIDIA cuDSS direct solve (Cholesky, nvmath-python); SOLVER=cg: Jacobi-preconditioned CG.  The factorization is kept for the next
case with the same supports (LC1, LC7, LC8 share theirs: list them together and they cost one factorization).  When the
factors do not fit in GPU memory, cuDSS keeps them in host memory (hybrid mode); CUDSS_LIMIT_GIB caps the GPU memory it uses.
Same results as CG within 1e-5 (docs/data/faster_solver_experiment.json)."""
import sys, os, json, time, types, hashlib, numpy as np
from skfem import MeshTet, Basis, FacetBasis, ElementVector, ElementTetP2, asm, LinearForm
from skfem.models.elasticity import linear_elasticity, lame_parameters
try:
    import cupy as cp, cupyx.scipy.sparse as csp
except Exception:                       # no GPU: algebraic multigrid + CG on the CPU
    cp = None; import pyamg
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_lga3647_box as GEN

CASES, DIR = sys.argv[1].split(","), sys.argv[2]; CASE = CASES[0]
SOLVER = os.environ.get("SOLVER", "cudss")
if SOLVER not in ("cg", "cudss"): raise SystemExit(f"SOLVER must be cg or cudss, not {SOLVER}")
OUT = os.environ.get("OUT", DIR); os.makedirs(OUT, exist_ok=True)
GCODE = os.environ.get("GCODE"); SCALE = float(os.environ.get("SCALE", "1")); PRINTED = GCODE is not None
part = "base" if "base" in CASE else "lid"
if any(("base" if "base" in c else "lid") != part for c in CASES): raise SystemExit("all cases of one run must be of the same part")
B = types.SimpleNamespace(**json.load(open(f"{DIR}/params_{part}.json")))
E, NU = 1600.0, 0.38
RHO_G = 1.27e-6 * 9.81                  # weight of solid PETG, N/mm3
W_CPU = 0.112 * 9.81
YIELD, BOND = 39.0, 16.4
lam, mu = lame_parameters(E, NU)
hx = B.IN_X / 2
T0 = time.time()
def log(*a): print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)
def von_mises(s): return np.sqrt(0.5 * ((s[0] - s[1]) ** 2 + (s[1] - s[2]) ** 2 + (s[2] - s[0]) ** 2) + 3 * (s[3] ** 2 + s[4] ** 2 + s[5] ** 2))

def cg(Kc, fc, x0=None):
    A = csp.csr_matrix(Kc); b = cp.asarray(fc); Minv = 1.0 / cp.asarray(Kc.diagonal())
    x = cp.zeros_like(b) if x0 is None else cp.asarray(x0); r = b - A @ x; z = Minv * r; p = z.copy(); rz = float(r @ z); bn = float(cp.linalg.norm(b)); it = 0; rn = 1.0
    while True:
        Ap = A @ p; a = rz / float(p @ Ap); x += a * p; r -= a * Ap; it += 1
        if it % 50 == 0:
            rn = float(cp.linalg.norm(r)) / bn
            if it % 2000 == 0: log(f"   it {it} rel res {rn:.2e}")
            if it >= 200000: break
            if rn < 1e-8:                         # the running residual can drift from the true one: check, and restart from the true residual if needed
                r = b - A @ x; rt = float(cp.linalg.norm(r)) / bn
                if rt < 2e-8: break
                log(f"   it {it}: true residual {rt:.1e} above the running one, restarting"); z = Minv * r; p = z.copy(); rz = float(r @ z); continue
        z = Minv * r; rz2 = float(r @ z); p = z + (rz2 / rz) * p; rz = rz2
    true_res = float(cp.linalg.norm(b - A @ x)) / bn; out = cp.asnumpy(x)
    del A, b, x, r, z, p; cp.get_default_memory_pool().free_all_blocks()
    return out, it, rn, true_res

CUDSS = {}                              # the last factorization: key (supports, contact springs) -> solver
def cudss_solve(Kc, fc, key):
    """Direct solve with cuDSS; returns the solution and the timings.  Hybrid memory mode when the factors do not fit."""
    from nvmath.sparse.advanced import DirectSolver, DirectSolverOptions, DirectSolverMatrixType, ExecutionCUDA, HybridMemoryModeOptions
    sync = cp.cuda.Device().synchronize; info = {}; b = cp.asarray(fc)
    if key in CUDSS:
        s = CUDSS[key]; t = time.time(); s.reset_operands(b=b); x = s.solve(); sync()
        info.update(cudss_reused_factorization=True, cudss_solve_s=round(time.time() - t, 3))
    else:
        for old in CUDSS.values(): old.free()
        CUDSS.clear(); cp.get_default_memory_pool().free_all_blocks()                  # assembly leaves several GiB in CuPy's pool
        cp.cuda.runtime.memPoolTrimTo(cp.cuda.runtime.deviceGetDefaultMemPool(cp.cuda.Device().id), 0); sync()   # cuDSS frees into CUDA's default pool, which keeps it
        A = csp.csr_matrix(Kc)
        def make(hybrid):
            lim = None
            if hybrid:
                env = os.environ.get("CUDSS_LIMIT_GIB")                                  # else free GPU memory - 3 GiB
                lim = int((float(env) if env else max(4.0, cp.cuda.runtime.memGetInfo()[0] / 2**30 - 3.0)) * 2**30)
                info["cudss_device_limit_gib"] = round(lim / 2**30, 2)
            s = DirectSolver(A, b, options=DirectSolverOptions(sparse_system_type=DirectSolverMatrixType.SPD),
                             execution=ExecutionCUDA(hybrid_memory_mode_options=HybridMemoryModeOptions(hybrid_memory_mode=hybrid, hybrid_device_memory_limit=lim)))
            t = time.time(); s.plan(); sync(); est = s.plan_info.memory_estimates
            return s, round(time.time() - t, 1), {k: round(float(est[k]) / 2**30, 2) for k in est.dtype.names if k != "reserved"}
        hybrid = bool(os.environ.get("CUDSS_LIMIT_GIB")); free = cp.cuda.runtime.memGetInfo()[0] / 2**30
        s, tp, est = make(hybrid)
        log(f"cuDSS analysis {tp} s; needs {est['peak_device_memory']:.1f} GiB on the GPU ({free:.1f} GiB free), hybrid {hybrid}")
        if not hybrid and est["peak_device_memory"] > free - 1.0:                   # does not fit: factors in host memory
            s.free(); hybrid = True; s, tp2, est = make(True); tp += tp2
            log(f"cuDSS factors do not fit on the GPU: hybrid mode, {est['peak_device_memory']:.1f} GiB on the GPU, {est['peak_host_memory']:.1f} GiB in host memory")
        t = time.time(); s.factorize(); sync(); tf = time.time() - t
        t = time.time(); x = s.solve(); sync(); ts = time.time() - t
        info.update(cudss_reused_factorization=False, cudss_hybrid=hybrid, cudss_analysis_s=tp, cudss_factorize_s=round(tf, 1), cudss_solve_s=round(ts, 3),
                    cudss_peak_device_gib=est["peak_device_memory"], cudss_peak_host_gib=est["peak_host_memory"])
        log(f"cuDSS factorization {tf:.1f} s, solve {ts:.2f} s"); CUDSS[key] = s
    out = cp.asnumpy(x).ravel(); del b, x
    return out, info

def solve(m, ib, K, f, D, note, kdiag=None, x0=None, excl=0.0, extra=None, write=True):
    """kdiag: springs to ground added to the diagonal (contact); excl: stresses nearer than this to a support are left out of the 'away' peaks."""
    I = ib.complement_dofs(D); sinfo = {}
    Kc = K[I][:, I].tocsr(); fc = f[I]
    if kdiag is not None: Kc = (Kc + sps.diags(kdiag[I])).tocsr()
    if cp is None:
        log(f"free dofs {len(I)}, nnz {Kc.nnz}; CPU multigrid")
        X = ib.doflocs[:, I]; comp0 = np.zeros(ib.N, int)
        for i in range(3): comp0[ib.nodal_dofs[i]] = i; comp0[ib.edge_dofs[i]] = i
        c = comp0[I]; Rb = np.zeros((len(I), 6))
        for i in range(3): Rb[c == i, i] = 1
        x_, y_, z_ = X - X.mean(1, keepdims=True)
        Rb[c == 0, 3] = -y_[c == 0]; Rb[c == 1, 3] = x_[c == 1]; Rb[c == 1, 4] = -z_[c == 1]; Rb[c == 2, 4] = y_[c == 2]; Rb[c == 2, 5] = -x_[c == 2]; Rb[c == 0, 5] = z_[c == 0]
        ml = pyamg.smoothed_aggregation_solver(Kc, B=Rb, max_coarse=500); log("multigrid hierarchy built")
        rs = []; uc = ml.solve(fc, tol=1e-8, accel="cg", maxiter=6000, residuals=rs); it = len(rs)
        true_res = float(np.linalg.norm(fc - Kc @ uc) / np.linalg.norm(fc)); rn = true_res
        log(f"AMG-CG done: {it} it, true residual {true_res:.1e}")
    else:
        log(f"free dofs {len(I)}, nnz {Kc.nnz}; moving to GPU {cp.cuda.Device().id} ({cp.cuda.runtime.getDeviceProperties(cp.cuda.Device().id)['name'].decode()}), solver {SOLVER}")
        if SOLVER == "cudss":
            key = hashlib.md5(np.ascontiguousarray(D).tobytes() + (b"" if kdiag is None else np.ascontiguousarray(kdiag).tobytes())).hexdigest()
            uc, sinfo = cudss_solve(Kc, fc, key); it = 0
            true_res = rn = float(np.linalg.norm(fc - Kc @ uc) / np.linalg.norm(fc))   # on the CPU, in float64
            log(f"cuDSS done: true residual {true_res:.1e}")
        else:
            uc, it, rn, true_res = cg(Kc, fc, None if x0 is None else x0[I])
            log(f"CG done: {it} it, rel res {rn:.1e}, true residual {true_res:.1e}")
    u = np.zeros(ib.N); u[I] = uc
    cen = m.p[:, m.t].mean(1); more = {}
    if PRINTED:
        eps, sig = gpu_assembly.strain_stress(m, ib, u, Cq)                     # [nel, 4, 6]
        s = np.moveaxis(sig, 2, 0); vme = von_mises(s).mean(1); s = s.mean(2); szz = s[2]
        s_across = (s[0] + s[1]) / 2 - (s[0] - s[1]) / 2 * ORI_E[:, 0] - s[5] * ORI_E[:, 1]    # mean stress normal to the beads, within the layer
    else:
        g = ib.interpolate(u).grad
        eps = 0.5 * (g + g.transpose(1, 0, 2, 3)); tr = eps[0, 0] + eps[1, 1] + eps[2, 2]
        s = 2 * mu * eps
        for i in range(3): s[i, i] += lam * tr
        vm = np.sqrt(0.5 * ((s[0, 0] - s[1, 1]) ** 2 + (s[1, 1] - s[2, 2]) ** 2 + (s[2, 2] - s[0, 0]) ** 2) + 3 * (s[0, 1] ** 2 + s[1, 2] ** 2 + s[0, 2] ** 2))
        vme = vm.mean(1); szz = s[2, 2].mean(1)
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
    if excl > 0 and dn.any():
        from scipy.spatial import cKDTree
        far &= cKDTree(m.p[:, dn].T).query(cen.T)[0] > excl
    at = lambda i: [round(float(v), 1) for v in cen[:, i]]
    kf = int(np.argmax(np.where(far, vme, 0))); kzf = int(np.argmax(np.where(far, szz, -1))); kcf = int(np.argmin(np.where(far, szz, 1)))
    if PRINTED:
        solid = far & (FS_E > 0.5); infill = far & (FI_E > 0.5)
        ks = int(np.argmax(np.where(solid, vme, 0))); kt = int(np.argmax(np.where(solid, s_across, -1))); kzs = int(np.argmax(np.where(solid, szz, -1)))
        more = dict(material="as printed", gcode_settings=STATS["settings"], stiffness_scale=SCALE, infill_density=STATS["infill_density"], model_mass_g=MASS_G, slicer_mass_g=STATS["slicer_g"],
                    unlabelled_point_share=UNKNOWN, gap_share=GAP_SHARE, solid_packing=STATS["solid_packing"], vm_solid_max_away=float(vme[ks]), vm_solid_at=at(ks),
                    szz_tension_solid_max_away=float(szz[kzs]), szz_solid_at=at(kzs), across_bead_tension_max_away=float(s_across[kt]), across_bead_at=at(kt),
                    infill_zone_vm_max_away=float(vme[infill].max()) if infill.any() else 0.0)
    res = dict(case=CASE, mesh=DIR, note=note, tets=int(m.t.shape[1]), dofs=int(len(I)), cg_iters=it, true_rel_res=true_res,
               applied_N=applied, reaction_N=R,
               vm_max=float(vme[k]), vm_max_at=at(k), vm_p999=float(np.percentile(vme, 99.9)),
               vm_max_away_from_supports=float(vme[kf]), vm_away_at=at(kf),
               szz_tension_max=float(szz[kz]), szz_at=at(kz),
               szz_tension_max_away=float(szz[kzf]), szz_away_at=at(kzf), szz_compression_max_away=float(-szz[kcf]), szz_compression_at=at(kcf),
               disp_max=float(disp[kd]), disp_at=[round(float(v), 1) for v in m.p[:, kd]], strain_energy_Nmm=float(0.5 * f @ u),
               solver=SOLVER if cp is not None else "amg-cpu", **sinfo, **more, **(extra or {}))
    res["seconds"] = round(time.time() - T0)
    if write:
        log(json.dumps(res))
        json.dump(res, open(f"{OUT}/res_{CASE}{SUF}.json", "w"), indent=1)
        fld = dict(p=m.p.astype(np.float32), t=m.t.astype(np.int32), u=np.stack([ux, uy, uz]).astype(np.float32), vme=vme.astype(np.float32), szz=szz.astype(np.float32))
        if PRINTED: fld.update(solid=FS_E.astype(np.float16), infill=FI_E.astype(np.float16), across=s_across.astype(np.float32))
        np.savez_compressed(f"{OUT}/field_{CASE}{SUF}.npz", **fld)
    return u, res

def slot_y(y): return ((y - B.Y0) % B.PITCH) < B.GAP
@LinearForm
def selfweight(v, w): return -RHO_G * v.value[2]
@LinearForm
def selfweight_y(v, w): return RHO_G * v.value[1]
@LinearForm
def one_x(v, w): return v.value[0]
@LinearForm
def one_y(v, w): return v.value[1]
@LinearForm
def one_z(v, w): return v.value[2]
ONE = (one_x, one_y, one_z)

m = MeshTet.load(f"{DIR}/{part}.msh")
ib = Basis(m, ElementVector(ElementTetP2()))
log(CASE, "mesh", m.t.shape[1], "tets; assembling")
import multiprocessing as mp, scipy.sparse as sps
NPROC = int(os.environ.get("NPROC", "1"))
CACHE = f"{DIR}/K_{part}.npz"
if os.environ.get("ASM", "gpu") == "gpu" and cp is None: raise SystemExit("ASM=gpu requested but no GPU/CuPy available")
FG = None
if PRINTED:
    xp = cp if cp is not None else np
    import gpu_assembly, gcode_regions, printed_material as pmat
    nel = m.t.shape[1]; mc = f"{OUT}/material_{part}.npz"
    if os.path.exists(mc):
        z = np.load(mc); fs, fi, ori, known = z["fs"], z["fi"], z["ori"], z["known"]; STATS = json.loads(str(z["stats"]))
    else:
        # every quadrature point stands for a quarter of its tetrahedron (the corner cell at one vertex): average the print over KS points of that cell
        KS = 8; rng = np.random.default_rng(0); lamb = np.sort(rng.dirichlet(np.ones(4), KS), axis=1)[:, ::-1]      # largest weight first
        P4 = m.p.T[m.t.T]; xq = np.concatenate([np.einsum("kv,evc->ekc", np.roll(lamb, q, axis=1), P4) for q in range(4)], 1).reshape(-1, 3); del P4     # [nel * 4 * KS, 3]
        pts = xq if part == "base" else np.stack([xq[:, 0], -xq[:, 1], B.Z_TOTAL - xq[:, 2]], 1)      # the lid STL is stored flipped
        here = os.path.dirname(os.path.abspath(__file__)); stl = os.path.join(here, "..", "models", f"lga3647_cpu_box_{part}.stl")
        if not os.path.exists(stl): stl = os.path.join(here, f"lga3647_cpu_box_{part}.stl")
        Rg = gcode_regions.Regions(GCODE, stl, log=lambda *a: None); fs, fi, ori, known = Rg.sample(pts); STATS = Rg.stats; del pts, xq
        if part == "lid": ori[:, [1, 3]] *= -1                                               # flipping the part mirrors the bead angles
        fs = np.where(known, fs, 1.0).reshape(-1, KS); fi = np.where(known, fi, 0.0).reshape(-1, KS); ori = ori.reshape(-1, KS, 4); unknown = float(1 - known.mean())
        wsum = np.maximum(fs.sum(1), 1e-9); ori = (ori * fs[:, :, None]).sum(1) / wsum[:, None]; fs = fs.mean(1); fi = fi.mean(1)
        STATS["unlabelled_point_share"] = unknown; known = np.ones(len(fs), bool)
        tmp = f"{mc[:-4]}.{os.getpid()}.tmp.npz"      # written under another name and renamed, so that a job reading the cache never sees half a file
        np.savez_compressed(tmp, fs=fs.astype(np.float32), fi=fi.astype(np.float32), ori=ori.astype(np.float32), known=known, stats=json.dumps(STATS)); os.replace(tmp, mc)
        log("material sampled from the G-code at", nel * 4 * KS, "points")
    fs = fs.reshape(nel, 4).astype(np.float64); fi = fi.reshape(nel, 4).astype(np.float64); ori = ori.reshape(nel, 4, 4).astype(np.float64); known = known.reshape(nel, 4)
    MAT = pmat.Printed(STATS["infill_density"], STATS["settings"]["sparse_infill_pattern"], scale=SCALE)
    Cq = lambda s, e: MAT.C(xp.asarray(fs[s:e]), xp.asarray(fi[s:e]), xp.asarray(ori[s:e]), xp.asarray(known[s:e]), xp=xp)
    rel = np.where(known, fs * STATS["solid_packing"] + fi * STATS["infill_density"], 1.0)                 # plastic share of the volume
    K, F = gpu_assembly.assemble_general(m, ib, Cq, rho_q=rel, log=log)
    FG = RHO_G * F; FG_Z, FG_Y = -FG[2], FG[1]
    Pm = m.p.T[m.t.T]; vol = np.abs(np.linalg.det(np.stack([Pm[:, 1] - Pm[:, 0], Pm[:, 2] - Pm[:, 0], Pm[:, 3] - Pm[:, 0]], axis=2))) / 6; del Pm
    MASS_G = float((rel.mean(1) * vol).sum() * 1.27e-3); UNKNOWN = STATS.get("unlabelled_point_share", 0.0)
    GAP_SHARE = float((np.maximum(0.0, 1 - fs - fi).mean(1) * vol).sum() / vol.sum())
    FS_E = np.where(known, fs, 1.0).mean(1); FI_E = np.where(known, fi, 0.0).mean(1); ORI_E = ori.mean(1)
    if (abs(MASS_G / STATS["slicer_g"] - 1) > 0.05 or UNKNOWN > 0.01) and not os.environ.get("ALLOW_MODEL_MISMATCH"):
        raise SystemExit(f"as-printed model does not match the print: mass {MASS_G:.1f} g against the slicer's {STATS['slicer_g']} g, {100 * UNKNOWN:.1f}% of the points outside the sliced part. "
                         "The STL, the mesh and the G-code are probably not from the same shape (delete OUT/material_PART.npz after fixing).")
    log(f"as-printed model: mass {MASS_G:.1f} g (slicer {STATS['slicer_g']} g), infill density {STATS['infill_density']:.3f}, solid share {(FS_E * vol).sum() / vol.sum():.3f}, infill-zone share {(FI_E * vol).sum() / vol.sum():.3f}, unlabelled points {UNKNOWN:.4f}")
elif cp is not None and os.environ.get("ASM", "gpu") == "gpu":      # assemble on the GPU (seconds instead of minutes)
    import gpu_assembly
    K, FG_Z, FG_Y = gpu_assembly.assemble(m, ib, lam * SCALE, mu * SCALE, RHO_G, log=log)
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
TOL = 1e-4 if getattr(B, "from_stl", False) else 1e-6      # STL coordinates are single precision
def facet_load(sel):                          # unit traction on the boundary facets picked by sel -> one load vector per direction
    fb = FacetBasis(m, ib.elem, facets=m.facets_satisfying(sel, boundaries_only=True)); return [asm(o, fb) for o in ONE]
def unit(v): v = np.array(v, float); return v / np.linalg.norm(v)
CG_Z = 30.0                                   # centre of gravity of the loaded, closed box above its bottom (approx.)
G_MMS2 = 9810.0
def drop(d, D, loads, mass_kg, note, excl):
    """Impact screening: the part decelerates at 1 g along d while held at the contact patch D; the peak deceleration for a drop
    height h follows from energy:  m g h = a^2 U(1 g).  Stresses scale with a."""
    f = sum(loads); u, res = solve(m, ib, K, f, D, note, excl=excl, write=False); U1 = res["strain_energy_Nmm"]
    ex = dict(direction=[round(float(v), 3) for v in d], decelerated_mass_kg=mass_kg, strain_energy_at_1g_Nmm=U1, drops={})
    for h in (750.0, 1000.0):
        a = float(np.sqrt(mass_kg * 9.81 * h / U1))
        ex["drops"][f"{h / 1000:.2f} m"] = dict(peak_g=a, vm_solid_peak=a * res.get("vm_solid_max_away", res["vm_max_away_from_supports"]), layer_tension_peak=a * res.get("szz_tension_solid_max_away", res["szz_tension_max_away"]),
                                                 across_bead_tension_peak=a * res.get("across_bead_tension_max_away", 0.0), deflection_peak_mm=a * res["disp_max"])
    solve(m, ib, K, f, D, note, excl=excl, extra=ex, x0=u)

for CASE in CASES:                            # cases of one part share the mesh and the matrix (and, with cuDSS, the factorization)
    SUF = os.environ.get("SUF", ""); log("case", CASE)
    if part == "base":
        floor = m.facets_satisfying(lambda x: (np.abs(x[2] - B.ZF) < TOL) & (np.abs(x[0]) < hx) & slot_y(x[1]), boundaries_only=True)
        a = asm(one_z, FacetBasis(m, ib.elem, facets=floor))
        f_cpu = -(B.N * W_CPU / a.sum()) * a
        fg = FG_Z
        Zt = B.ZF + GEN.H_PLATE
        def divider_y(k): return B.Y0 + B.PITCH * (k - 1) + B.GAP + B.RAIL            # land-side face of divider k (between slots k and k+1)
        if CASE == "LC1_base_on_table":
            solve(m, ib, K, fg + f_cpu, ib.get_dofs(lambda x: x[2] < TOL).all(), f"bottom fully supported; {B.N} CPUs + self-weight")
        if CASE == "LC2_base_carried_by_ends":
            D = ib.get_dofs(lambda x: (x[2] < TOL) & (np.abs(x[1]) > B.OUT_Y / 2 - 10)).all()
            solve(m, ib, K, fg + f_cpu, D, f"supported only on 10 mm strips at both short ends; {B.N} CPUs + self-weight")
        if CASE == "LC3_base_held_one_end":
            D = ib.get_dofs(lambda x: (x[1] < -B.OUT_Y / 2 + 25) & (x[2] < B.SHOULDER + TOL) & ((x[2] < TOL) | (np.abs(x[0]) > B.OUT_X / 2 - TOL))).all()
            solve(m, ib, K, fg + f_cpu, D, f"gripped at one short end of the plinth only (25 mm); {B.N} CPUs + self-weight")
        if CASE == "LC4_base_on_end_cpus_on_rails":
            rails = m.facets_satisfying(lambda x: (np.abs(((x[1] - B.Y0) % B.PITCH) - B.GAP) < TOL) & (np.abs(x[0]) < hx) & (x[2] > B.ZF), boundaries_only=True)
            ay = asm(one_y, FacetBasis(m, ib.elem, facets=rails))
            D = ib.get_dofs(lambda x: x[1] > B.OUT_Y / 2 - TOL).all()
            solve(m, ib, K, FG_Y + (B.N * W_CPU / ay.sum()) * ay, D, "box standing on one short end; CPU weight carried by rails/dividers")
        if CASE == "LC4b_base_on_long_side":          # box lying on one long side: the CPUs rest with a side edge on that side wall
            ax = facet_load(lambda x: (np.abs(x[0] + hx) < TOL) & (x[2] > B.ZF) & slot_y(x[1]))[0]
            D = ib.get_dofs(lambda x: (x[0] < -B.OUT_X / 2 + TOL) & (x[2] < B.SHOULDER + TOL)).all()        # only the plinth's side face touches the table: the upper wall is set back
            if FG is None: raise SystemExit("LC4b needs the as-printed model (GCODE=)")
            solve(m, ib, K, -FG[0] - (B.N * W_CPU / ax.sum()) * ax, D, f"base lying on one long side, resting on the plinth's side face only; {B.N} CPUs on the lower side wall + self-weight")
        if CASE == "LC7_base_divider_lever_10N":      # a CPU levered against the top edge of the middle divider while it is pulled out
            yB = divider_y(B.N // 2)
            ay = facet_load(lambda x: (np.abs(x[2] - Zt) < TOL) & (x[1] > yB - TOL) & (x[1] < yB + GEN.PLATE + TOL) & (np.abs(x[0]) < 10))[1]
            solve(m, ib, K, (10.0 / ay.sum()) * ay, ib.get_dofs(lambda x: x[2] < TOL).all(), "10 N sideways (+y) on 20 mm of the top edge of the middle divider; bottom supported")
        if CASE == "LC8_base_rail_segment_10N":       # the same pull, bearing on one top rail segment only
            yB = divider_y(B.N // 2)
            ay = facet_load(lambda x: (np.abs(x[1] - (yB - B.RAIL)) < TOL) & (x[0] > GEN.SEG_X[0] - TOL) & (x[0] < GEN.SEG_X[1] + TOL) & (x[2] > B.ZF + GEN.SEG_Z0 - TOL))[1]
            solve(m, ib, K, (10.0 / ay.sum()) * ay, ib.get_dofs(lambda x: x[2] < TOL).all(), "10 N (+y) on the face of one top rail segment of the middle divider; bottom supported")
        if CASE.startswith("DROP_base"):
            LID_KG = float(os.environ.get("LID_G", "79.9")) / 1000; m_tot = MASS_G / 1000 + B.N * 0.112 + LID_KG
            sh = facet_load(lambda x: (np.abs(x[2] - B.SHOULDER) < TOL) & ((np.abs(x[0]) > GEN.UP_X / 2) | (np.abs(x[1]) > GEN.UP_Y / 2)))
            rails = facet_load(lambda x: (np.abs(((x[1] - B.Y0) % B.PITCH) - B.GAP) < TOL) & (np.abs(x[0]) < hx) & (x[2] > B.ZF))[1]
            side = facet_load(lambda x: (np.abs(x[0] + hx) < TOL) & (x[2] > B.ZF) & slot_y(x[1]))[0]
            ox, oy = B.OUT_X / 2, B.OUT_Y / 2
            cfg = {"DROP_base_bottom_flat": ((0, 0, -1), lambda x: x[2] < TOL, 0.0, "lands flat on its bottom"),
                   "DROP_base_long_edge": ((-ox, 0, -CG_Z), lambda x: (x[0] < -ox + 1.5) & (x[2] < 1.5), 8.0, "lands on a long bottom edge"),
                   "DROP_base_short_edge": ((0, oy, -CG_Z), lambda x: (x[1] > oy - 1.5) & (x[2] < 1.5), 8.0, "lands on a short bottom edge"),
                   "DROP_base_corner": ((-ox, oy, -CG_Z), lambda x: (x[0] + ox) ** 2 + (x[1] - oy) ** 2 + x[2] ** 2 < 4.0 ** 2, 8.0, "lands on a bottom corner")}[CASE]
            d = unit(cfg[0]); wc = B.N * W_CPU; wl = LID_KG * 9.81
            loads = [FG[0] * d[0] + FG[1] * d[1] + FG[2] * d[2], (-d[2] * wc / a.sum()) * -a, (d[1] * wc / rails.sum()) * rails, (d[0] * wc / side.sum()) * side] + [(d[c] * wl / sh[c].sum()) * sh[c] for c in range(3)]
            drop(d, ib.get_dofs(cfg[1]).all(), loads, m_tot, f"closed, loaded box {cfg[3]}; base with {B.N} CPUs and the lid's weight, decelerating at 1 g", cfg[2])
    else:
        rim = ib.get_dofs(lambda x: x[2] < B.SHOULDER + TOL).all()
        top = m.facets_satisfying(lambda x: np.abs(x[2] - B.Z_TOTAL) < TOL, boundaries_only=True)
        ceil = m.facets_satisfying(lambda x: np.abs(x[2] - B.Z_CEIL) < TOL, boundaries_only=True)
        at = asm(one_z, FacetBasis(m, ib.elem, facets=top)); ac = asm(one_z, FacetBasis(m, ib.elem, facets=ceil))
        if CASE == "LC5_lid_stack_100N":
            solve(m, ib, K, -(100.0 / at.sum()) * at + FG_Z, rim, "100 N spread on lid top, lid on base shoulder (dividers not counted)")
        if CASE == "LC6_lid_inverted_cpus":
            solve(m, ib, K, (B.N * W_CPU / ac.sum()) * ac, rim, f"inverted: {B.N} CPUs on the lid ceiling, lid held at rim")
        if CASE == "LC5_lid_stack_contact":           # as LC5, but the ceiling may come to rest on the divider tops once the gap closes
            P = float(os.environ.get("LOAD_N", "100")); SUF = f"_{P:.0f}N"; gap = GEN.CEIL_GAP; f = -(P / at.sum()) * at + FG_Z
            X = ib.doflocs; zd = np.concatenate([ib.nodal_dofs[2], ib.edge_dofs[2]]); yrel = (X[1, zd] - B.Y0) % B.PITCH
            cand = zd[(np.abs(X[2, zd] - B.Z_CEIL) < TOL) & (np.abs(X[0, zd]) < GEN.PLATE_UP - 1.5) & ((yrel >= B.GAP + B.RAIL) | (np.abs(X[1, zd]) > B.IN_Y / 2))]
            kn = 1000.0; active = np.zeros(len(cand), bool); u = None                  # N/mm per contact point
            for it_c in range(15):
                kd = np.zeros(ib.N); kd[cand[active]] = kn; fc = f.copy(); fc[cand[active]] += kn * -gap
                u, res = solve(m, ib, K, fc, rim, "", kdiag=kd, x0=u, write=False)
                new = u[cand] < -gap; log(f"contact pass {it_c}: {int(active.sum())} points in contact -> {int(new.sum())}, lowest ceiling point {u[cand].min():.4f} mm")
                if (new == active).all(): break
                active = new
            force = float((kn * (-gap - u[cand[active]])).sum())
            kd = np.zeros(ib.N); kd[cand[active]] = kn; fc = f.copy(); fc[cand[active]] += kn * -gap
            solve(m, ib, K, fc, rim, f"{P:.0f} N spread on lid top, lid on base shoulder; ceiling may rest on divider tops after the {gap} mm gap closes (dividers rigid)", kdiag=kd, x0=u,
                  extra=dict(load_N=P, contact_points=int(active.sum()), candidate_points=int(len(cand)), contact_force_N=force, contact_passes=it_c + 1, deepest_penetration_mm=float(max(0.0, (-gap - u[cand]).max()))))
        if CASE.startswith("DROP_lid"):
            BASE_KG = float(os.environ.get("BASE_G", "178.8")) / 1000; m_tot = MASS_G / 1000 + B.N * 0.112 + BASE_KG
            xw, yw = GEN.UP_X / 2 + GEN.LID_CLR, GEN.UP_Y / 2 + GEN.LID_CLR; ox, oy = B.OUT_X / 2, B.OUT_Y / 2; up = B.Z_TOTAL - CG_Z
            rimf = facet_load(lambda x: np.abs(x[2] - B.SHOULDER) < TOL)[2]
            wx = facet_load(lambda x: (np.abs(x[0] + xw) < TOL) & (x[2] < B.Z_CEIL - 3.5))[0]; wy = facet_load(lambda x: (np.abs(x[1] - yw) < TOL) & (x[2] < B.Z_CEIL - 2))[1]
            cfg = {"DROP_lid_top_flat": ((0, 0, 1), lambda x: x[2] > B.Z_TOTAL - TOL, 0.0, "lands flat on the lid top"),
                   "DROP_lid_long_edge": ((-ox, 0, up), lambda x: (x[0] < -ox + 1.5) & (x[2] > B.Z_TOTAL - 1.5), 8.0, "lands on a long top edge of the lid"),
                   "DROP_lid_corner": ((-ox, oy, up), lambda x: (x[0] + ox) ** 2 + (x[1] - oy) ** 2 + (x[2] - B.Z_TOTAL) ** 2 < 4.0 ** 2, 8.0, "lands on a top corner of the lid")}[CASE]
            d = unit(cfg[0]); wc = B.N * W_CPU; wb = BASE_KG * 9.81
            loads = [FG[0] * d[0] + FG[1] * d[1] + FG[2] * d[2], (d[2] * wc / ac.sum()) * ac, (d[2] * wb / rimf.sum()) * rimf, (d[0] * (wc + wb) / wx.sum()) * wx, (d[1] * (wc + wb) / wy.sum()) * wy]
            drop(d, ib.get_dofs(cfg[1]).all(), loads, m_tot, f"closed, loaded box upside down, {cfg[3]}; lid carrying the base and {B.N} CPUs, decelerating at 1 g", cfg[2])
