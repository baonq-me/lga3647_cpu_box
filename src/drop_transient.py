"""Drop impact in time: the part (as printed) with the masses it carries hits a rigid floor at the speed of a fall.
Implicit Newmark time stepping (average acceleration) with the consistent mass matrix; the floor is a one-sided
penalty contact on the nodes near the impact point; each step is solved by conjugate gradients on the GPU.
Linear material: where the stress exceeds the strength the result says only "exceeds", not what breaks.
usage: [OUT=dir] [HEIGHT_M=1.0] [DT=2e-5] [T_END=4e-3] GCODE=part.gcode drop_transient.py CASE DIR
CASE: DROP_base_bottom_flat | DROP_base_long_edge | DROP_base_short_edge | DROP_base_corner | DROP_lid_top_flat | DROP_lid_long_edge | DROP_lid_corner
Units: mm, N, tonne, s.  Reuses OUT/material_PART.npz written by fea_solve.py."""
import sys, os, json, time, types, numpy as np, scipy.sparse as sps
import cupy as cp, cupyx.scipy.sparse as csp
from skfem import MeshTet, Basis, FacetBasis, ElementVector, ElementTetP2, asm, LinearForm
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_lga3647_box as GEN, gpu_assembly, printed_material as pmat

CASE, DIR = sys.argv[1], sys.argv[2]; OUT = os.environ.get("OUT", DIR); part = "base" if "base" in CASE else "lid"
H = float(os.environ.get("HEIGHT_M", "1.0")); DT = float(os.environ.get("DT", "2e-5")); T_END = float(os.environ.get("T_END", "4e-3"))
B = types.SimpleNamespace(**json.load(open(f"{DIR}/params_{part}.json"))); TOL = 1e-4; hx = B.IN_X / 2
T0 = time.time()
def log(*a): print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)
m = MeshTet.load(f"{DIR}/{part}.msh"); ib = Basis(m, ElementVector(ElementTetP2())); nel = m.t.shape[1]; N = ib.N
z = np.load(f"{OUT}/material_{part}.npz"); STATS = json.loads(str(z["stats"]))
fs = z["fs"].reshape(nel, 4).astype(float); fi = z["fi"].reshape(nel, 4).astype(float); ori = z["ori"].reshape(nel, 4, 4).astype(float); known = z["known"].reshape(nel, 4)
MAT = pmat.Printed(STATS["infill_density"], STATS["settings"]["sparse_infill_pattern"])
Cq = lambda s, e: MAT.C(cp.asarray(fs[s:e]), cp.asarray(fi[s:e]), cp.asarray(ori[s:e]), cp.asarray(known[s:e]), xp=cp)
rel = fs * STATS["solid_packing"] + fi * STATS["infill_density"]
K, F = gpu_assembly.assemble_general(m, ib, Cq, rho_q=rel, log=log)
M = gpu_assembly.assemble_mass(m, ib, pmat.RHO * rel.mean(1)); log("mass matrix ready")
FS_E = fs.mean(1); ORI_E = ori.mean(1)

# ---- carried masses, attached to the faces that carry them in each direction (tonne per dof) ----------------
ONE = [LinearForm(lambda v, w, c=c: v.value[c]) for c in range(3)]
def face(sel, c):
    a = asm(ONE[c], FacetBasis(m, ib.elem, facets=m.facets_satisfying(sel, boundaries_only=True))); return a / a.sum()
slot_y = lambda y: ((y - B.Y0) % B.PITCH) < B.GAP
ox, oy = B.OUT_X / 2, B.OUT_Y / 2; CG_Z = 30.0; m_cpu = B.N * 0.112e-3; added = np.zeros(N)
if part == "base":
    m_other = float(os.environ.get("LID_G", "79.9")) * 1e-6
    added += m_cpu * face(lambda x: (np.abs(x[2] - B.ZF) < TOL) & (np.abs(x[0]) < hx) & slot_y(x[1]), 2)
    added += m_cpu * face(lambda x: (np.abs(((x[1] - B.Y0) % B.PITCH) - B.GAP) < TOL) & (np.abs(x[0]) < hx) & (x[2] > B.ZF), 1)
    added += m_cpu * face(lambda x: (np.abs(x[0] + hx) < TOL) & (x[2] > B.ZF) & slot_y(x[1]), 0)
    for c in range(3): added += m_other * face(lambda x: (np.abs(x[2] - B.SHOULDER) < TOL) & ((np.abs(x[0]) > GEN.UP_X / 2) | (np.abs(x[1]) > GEN.UP_Y / 2)), c)
    cfg = {"DROP_base_bottom_flat": (0, 0, -1), "DROP_base_long_edge": (-ox, 0, -CG_Z), "DROP_base_short_edge": (0, oy, -CG_Z), "DROP_base_corner": (-ox, oy, -CG_Z)}[CASE]
else:
    m_other = float(os.environ.get("BASE_G", "178.8")) * 1e-6; xw, yw = GEN.UP_X / 2 + GEN.LID_CLR, GEN.UP_Y / 2 + GEN.LID_CLR
    added += m_cpu * face(lambda x: np.abs(x[2] - B.Z_CEIL) < TOL, 2) + m_other * face(lambda x: np.abs(x[2] - B.SHOULDER) < TOL, 2)
    added += (m_cpu + m_other) * (face(lambda x: (np.abs(x[0] + xw) < TOL) & (x[2] < B.Z_CEIL - 3.5), 0) + face(lambda x: (np.abs(x[1] - yw) < TOL) & (x[2] < B.Z_CEIL - 2), 1))
    cfg = {"DROP_lid_top_flat": (0, 0, 1), "DROP_lid_long_edge": (-ox, 0, B.Z_TOTAL - CG_Z), "DROP_lid_corner": (-ox, oy, B.Z_TOTAL - CG_Z)}[CASE]
d = np.array(cfg, float); d /= np.linalg.norm(d)
m_part = float(F[2].sum() * pmat.RHO); m_tot = m_part + m_cpu + m_other; log(f"mass: part {m_part * 1e6:.1f} g + carried {(m_cpu + m_other) * 1e6:.1f} g; direction {d.round(3)}")

# ---- floor contact candidates: nodes within 4 mm of the first point to touch -------------------------------
X = ib.doflocs; comp = np.zeros(N, int)
for c in range(3): comp[ib.nodal_dofs[c]] = c; comp[ib.edge_dofs[c]] = c
dof3 = np.stack([np.concatenate([ib.nodal_dofs[c], ib.edge_dofs[c]]) for c in range(3)], 1)          # [nodes, 3]
Xn = X[:, dof3[:, 0]].T; s0 = Xn @ d; s_floor = s0.max(); cand = np.where(s0 > s_floor - 4.0)[0]; log("contact candidates", len(cand))
v0 = np.sqrt(2 * 9810.0 * H * 1000.0)                                   # mm/s
beta, gamma = 0.25, 0.5; a0 = 1 / (beta * DT ** 2)
Mt = (M + sps.diags(added)).tocsr(); A0 = (K + a0 * Mt).tocsr(); del K
Ag = csp.csr_matrix(A0); Mg = csp.csr_matrix(Mt); diag0 = cp.asarray(A0.diagonal()); del A0
kp = float(os.environ.get("KP", "2e4"))                                  # N/mm per contact node
dg = cp.asarray(d); cd = cp.asarray(dof3[cand]); sc = cp.asarray(s0[cand] - s_floor)
gvec = cp.asarray(Mt @ (9810.0 * d[comp]))                               # gravity along the fall
def step_solve(rhs, active, x0):
    diag = diag0.copy(); act = cp.where(active)[0]
    for c in range(3): diag[cd[act, c]] += kp * dg[c] ** 2
    def mv(p):
        y = Ag @ p
        if act.size:
            pn = p[cd[act]] @ dg
            for c in range(3): y[cd[act, c]] += kp * dg[c] * pn
        return y
    x = x0.copy(); r = rhs - mv(x); zz = r / diag; p = zz.copy(); rz = float(r @ zz); bn = float(cp.linalg.norm(rhs)); it = 0
    while it < 20000:
        Ap = mv(p); al = rz / float(p @ Ap); x += al * p; r -= al * Ap; it += 1
        if it % 10 == 0 and float(cp.linalg.norm(r)) < 1e-7 * bn: break
        zz = r / diag; rz2 = float(r @ zz); p = zz + (rz2 / rz) * p; rz = rz2
    return x, it
u = cp.zeros(N); v = cp.asarray(v0 * d[comp]); acc = cp.zeros(N) + cp.asarray(9810.0 * d[comp])
hist = []; peak = dict(vm=0.0); steps = int(round(T_END / DT)); active = cp.zeros(len(cand), bool)
far = None
for n in range(1, steps + 1):
    pred = u + DT * v + DT ** 2 * (0.5 - beta) * acc
    for _ in range(6):
        rhs = Mg @ (a0 * pred) + gvec
        act = cp.where(active)[0]
        if act.size:                                                  # penalty force -kp * (s + u.d - s_floor) d on penetrating nodes
            for c in range(3): rhs[cd[act, c]] += -kp * dg[c] * sc[act]
        un, it = step_solve(rhs, active, u)
        pen = sc + un[cd] @ dg; new = pen > 0
        if bool((new == active).all()): break
        active = new
    acc_n = a0 * (un - pred); v = v + DT * ((1 - gamma) * acc + gamma * acc_n); acc = acc_n; u = un
    force = float(kp * cp.maximum(pen, 0)[active].sum()) if bool(active.any()) else 0.0
    rec = dict(t=n * DT, contact_force_N=force, contact_nodes=int(active.sum()), cg_iters=it, mean_velocity_mm_s=float((Mg @ v) @ cp.asarray(d[comp])) / m_tot)
    if n % 2 == 0 or force > 0:
        uh = cp.asnumpy(u); eps, sig = gpu_assembly.strain_stress(m, ib, uh, Cq); s = np.moveaxis(sig, 2, 0)
        vme = np.sqrt(0.5 * ((s[0] - s[1]) ** 2 + (s[1] - s[2]) ** 2 + (s[2] - s[0]) ** 2) + 3 * (s[3] ** 2 + s[4] ** 2 + s[5] ** 2)).mean(1); s = s.mean(2)
        across = (s[0] + s[1]) / 2 - (s[0] - s[1]) / 2 * ORI_E[:, 0] - s[5] * ORI_E[:, 1]
        if far is None:
            cen = m.p[:, m.t].mean(1); far = (cKDTree(Xn[cand[cp.asnumpy(sc) > -1.0]]).query(cen.T)[0] > 8.0) & (FS_E > 0.5)      # solid plastic further than 8 mm from the first contact
        k1 = int(np.argmax(np.where(far, vme, 0))); rec.update(vm_solid_away=float(vme[k1]), layer_tension_away=float(np.where(far, s[2], -1).max()), across_bead_tension_away=float(np.where(far, across, -1).max()),
                                                              yielded_volume_share=float((vme[far] > 39.0).mean()))
        if rec["vm_solid_away"] > peak["vm"]:
            peak = dict(vm=rec["vm_solid_away"], t=rec["t"], at=[round(float(x), 1) for x in cen[:, k1]]); pk = (uh.copy(), vme.astype(np.float32), s[2].astype(np.float32))
    hist.append(rec)
    if n % 10 == 0: log(json.dumps(rec))
    if n > 20 and force == 0 and rec["mean_velocity_mm_s"] < 0 and max(h["contact_force_N"] for h in hist) > 0: log("rebounded"); break
fmax = max(h["contact_force_N"] for h in hist); st = [h for h in hist if "vm_solid_away" in h]
res = dict(case=CASE, height_m=H, impact_speed_m_s=v0 / 1000, dt_s=DT, steps=len(hist), decelerated_mass_kg=m_tot * 1000, direction=d.round(3).tolist(), contact_stiffness_N_per_mm_per_node=kp,
           peak_contact_force_N=fmax, peak_g=fmax / (m_tot * 9810.0), contact_duration_ms=1000 * DT * sum(h["contact_force_N"] > 0 for h in hist),
           vm_solid_peak_away=peak["vm"], vm_peak_time_ms=1000 * peak.get("t", 0), vm_peak_at=peak.get("at"),
           layer_tension_peak_away=max(h["layer_tension_away"] for h in st), across_bead_tension_peak_away=max(h["across_bead_tension_away"] for h in st),
           yielded_volume_share_peak=max(h["yielded_volume_share"] for h in st), rebound_speed_m_s=-hist[-1]["mean_velocity_mm_s"] / 1000,
           gcode_settings=STATS["settings"], seconds=round(time.time() - T0), history=hist)
json.dump(res, open(f"{OUT}/transient_{CASE}.json", "w"), indent=1)
ux, uy, uz = (pk[0][ib.nodal_dofs[c]] for c in range(3))
np.savez_compressed(f"{OUT}/field_transient_{CASE}.npz", p=m.p.astype(np.float32), t=m.t.astype(np.int32), u=np.stack([ux, uy, uz]).astype(np.float32), vme=pk[1], szz=pk[2], solid=FS_E.astype(np.float16))
log(json.dumps({k: v for k, v in res.items() if k != "history"}))
