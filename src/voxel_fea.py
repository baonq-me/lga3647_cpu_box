"""Line-resolved simulations of printed plastic on a voxel grid (0.15 x 0.15 mm x one layer), every printed line taken from the G-code.
Each voxel that a line covers is an 8-node brick with the bead stiffness turned to that line's direction.  GPU (CuPy) only.

  voxel_fea.py cell CUBE.gcode OUT.json
        Effective stiffness of the sparse infill pattern: a 24 x 24 x 16 mm block cut from the middle of a sliced infill
        cube is given six unit strains on its boundary; stress is averaged over the inner half of the block.
  voxel_fea.py strip LID.gcode LID.stl OUT_DIR [WIDTH_MM]
        A slice of the lid (full width, WIDTH_MM long) under the stacking pressure, solved twice on the same grid:
        with the printed lines resolved, and with the region model used for the whole-box runs (printed_material.py).
"""
import sys, json, time, os, numpy as np, cupy as cp, cupyx.scipy.sparse as csp
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_regions as G, printed_material as pm
PXF, NB = 0.05, 3; VX = PXF * NB
T0 = time.time()
def log(*a): print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)

def draw_layer(seg, x0, y0, nx, ny, classes):
    """-> coverage share and mean cos2/sin2 per voxel for the given feature classes."""
    im = [Image.new("F", (nx * NB, ny * NB), 0.0) for _ in range(3)]; dr = [ImageDraw.Draw(i) for i in im]
    seg = seg[np.isin(seg[:, 5], classes)]; p = (seg[:, :4] - np.tile((x0, y0), 2)) / PXF
    ang = 2 * np.arctan2(seg[:, 3] - seg[:, 1], seg[:, 2] - seg[:, 0]); wpx = np.maximum(1, np.round(seg[:, 4] / PXF)).astype(int)
    for i in range(len(seg)):
        xy = (p[i, 0], p[i, 1], p[i, 2], p[i, 3])
        for j, v in enumerate((1.0, np.cos(ang[i]), np.sin(ang[i]))): dr[j].line(xy, fill=float(v), width=int(wpx[i]))
    blk = lambda a: np.asarray(a).reshape(ny, NB, nx, NB).mean((1, 3))
    return blk(im[0]), blk(im[1]), blk(im[2])

def ori_from(c2, s2):
    n = np.hypot(c2, s2); n[n < 1e-9] = 1; c, s = c2 / n, s2 / n
    return np.stack([c, s, 2 * c * c - 1, 2 * s * c], -1)

# ---- 8-node brick ---------------------------------------------------------------------------------------
CORN = np.array([[i, j, k] for k in (0, 1) for j in (0, 1) for i in (0, 1)])           # local node -> (ix, iy, iz) offset
def brick_B(dx, dy, dz):
    g = 1 / np.sqrt(3); out = []
    for gz in (-g, g):
        for gy in (-g, g):
            for gx in (-g, g):
                xi = np.array([gx, gy, gz]); B = np.zeros((6, 24))
                for a, c in enumerate(CORN):
                    sgn = 2 * c - 1; N = (1 + sgn * xi) / 2
                    d = np.array([sgn[0] / 2 * N[1] * N[2] * 2 / dx, N[0] * sgn[1] / 2 * N[2] * 2 / dy, N[0] * N[1] * sgn[2] / 2 * 2 / dz])
                    B[0, 3 * a] = d[0]; B[1, 3 * a + 1] = d[1]; B[2, 3 * a + 2] = d[2]
                    B[3, 3 * a + 1] = d[2]; B[3, 3 * a + 2] = d[1]; B[4, 3 * a] = d[2]; B[4, 3 * a + 2] = d[0]; B[5, 3 * a] = d[1]; B[5, 3 * a + 1] = d[0]
                out.append(B)
    Bc = np.zeros((6, 24))
    for a, c in enumerate(CORN):
        sgn = 2 * c - 1; d = np.array([sgn[0] / 4 * 2 / dx, sgn[1] / 4 * 2 / dy, sgn[2] / 4 * 2 / dz])
        Bc[0, 3 * a] = d[0]; Bc[1, 3 * a + 1] = d[1]; Bc[2, 3 * a + 2] = d[2]
        Bc[3, 3 * a + 1] = d[2]; Bc[3, 3 * a + 2] = d[1]; Bc[4, 3 * a] = d[2]; Bc[4, 3 * a + 2] = d[0]; Bc[5, 3 * a] = d[1]; Bc[5, 3 * a + 1] = d[0]
    return np.array(out), Bc, dx * dy * dz / 8

class Grid:
    """Voxel model: filled[nz, ny, nx] bool; C per filled voxel [n, 6, 6]; voxel sizes dx, dy and dz per layer (uniform dz)."""
    def __init__(self, filled, dx, dy, dz):
        self.filled, self.d = filled, (dx, dy, dz); nz, ny, nx = filled.shape
        self.ijk = np.argwhere(filled)                                           # (iz, iy, ix)
        nid = lambda iz, iy, ix: (iz * (ny + 1) + iy) * (nx + 1) + ix
        conn = np.stack([nid(self.ijk[:, 0] + c[2], self.ijk[:, 1] + c[1], self.ijk[:, 2] + c[0]) for c in CORN], 1)
        used, inv = np.unique(conn, return_inverse=True); self.conn = inv.reshape(conn.shape).astype(np.int32); self.nn = len(used)
        iz, r = np.divmod(used, (ny + 1) * (nx + 1)); iy, ix = np.divmod(r, nx + 1)
        self.xyz = np.stack([ix * dx, iy * dy, iz * dz], 1); self.node_ijk = np.stack([ix, iy, iz], 1)
        self.B, self.Bc, self.wdet = brick_B(dx, dy, dz)
        self.dofs = (3 * self.conn[:, :, None] + np.arange(3)).reshape(len(self.conn), 24)
    def assemble(self, C, chunk=20000):
        N = 3 * self.nn; B = cp.asarray(self.B); pend = []
        for s in range(0, len(self.conn), chunk):
            Cc = cp.asarray(C[s:s + chunk]); d = cp.asarray(self.dofs[s:s + chunk])
            Ke = cp.einsum("gsi,est,gtj->eij", B, Cc, B) * self.wdet
            rows = cp.broadcast_to(d[:, :, None], Ke.shape).ravel(); cols = cp.broadcast_to(d[:, None, :], Ke.shape).ravel()
            pend.append(csp.coo_matrix((Ke.ravel(), (rows, cols)), shape=(N, N)).tocsr()); del Ke, rows, cols
            while len(pend) > 1 and pend[-1].nnz >= pend[-2].nnz * 0.7:
                b = pend.pop(); a = pend.pop(); pend.append(a + b)
            cp.get_default_memory_pool().free_all_blocks()
        while len(pend) > 1:
            b = pend.pop(); a = pend.pop(); pend.append(a + b); cp.get_default_memory_pool().free_all_blocks()
        return pend[0]
    def solve(self, K, fixed, ufix, f=None, tol=1e-7, maxit=300000):
        """fixed: dof indices with prescribed values ufix [n] (or [n, m] for m right-hand sides solved in turn); f: load vector."""
        N = 3 * self.nn; free = np.setdiff1d(np.arange(N), fixed); fr = cp.asarray(free); fx = cp.asarray(fixed)
        Kff = K[fr][:, fr].tocsr(); Kfc = K[fr][:, fx].tocsr(); Minv = 1.0 / Kff.diagonal()
        ufix = np.atleast_2d(ufix.T).T if ufix.ndim == 1 else ufix; out = []
        for m in range(ufix.shape[1]):
            uc = cp.asarray(ufix[:, m]); b = -(Kfc @ uc)
            if f is not None: b = b + cp.asarray(f)[fr]
            x = cp.zeros_like(b); r = b.copy(); z = Minv * r; p = z.copy(); rz = float(r @ z); bn = float(cp.linalg.norm(b)); it = 0
            while True:
                Ap = Kff @ p; a = rz / float(p @ Ap); x += a * p; r -= a * Ap; it += 1
                if it % 50 == 0:
                    rn = float(cp.linalg.norm(r)) / bn
                    if rn < tol or it >= maxit: break
                z = Minv * r; rz2 = float(r @ z); p = z + (rz2 / rz) * p; rz = rz2
            res = float(cp.linalg.norm(b - Kff @ x)) / bn; log(f"   solve {m}: {len(free)} unknowns, {it} iterations, true residual {res:.1e}")
            u = cp.zeros(N); u[fr] = x; u[fx] = uc; out.append(cp.asnumpy(u))
        del Kff, Kfc; cp.get_default_memory_pool().free_all_blocks()
        return out
    def stress(self, u, C):
        eps = np.einsum("si,ei->es", self.Bc, u[self.dofs]); return eps, np.einsum("est,et->es", C, eps)

def von_mises(s):
    return np.sqrt(0.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2) + 3 * (s[:, 3] ** 2 + s[:, 4] ** 2 + s[:, 5] ** 2))

def unit_cell(gcode, out_json):
    g = G.parse(gcode); L = g["layers"]; dz = L[len(L) // 2]["h"]
    allseg = np.concatenate([l["seg"] for l in L]); cx, cy = (allseg[:, 0].min() + allseg[:, 0].max()) / 2, (allseg[:, 1].min() + allseg[:, 1].max()) / 2
    n = int(round(24 / VX)); x0, y0 = cx - 12, cy - 12; lay = [l for l in L if 2.0 < l["z"] <= 18.0 + 1e-6]
    filled = np.zeros((len(lay), n, n), bool); oris = np.zeros((len(lay), n, n, 4), np.float32)
    for k, l in enumerate(lay):
        cov, c2, s2 = draw_layer(l["seg"], x0, y0, n, n, [G.SPARSE]); filled[k] = cov >= 0.5; oris[k] = ori_from(c2, s2)
    gr = Grid(filled, VX, VX, dz); dens = filled.mean()
    ex = sum(l["seg"][(l["seg"][:, 5] == G.SPARSE), 6].sum() for l in lay) * G.A_FIL       # plastic extruded in these layers (whole cube cross-section)
    log(f"block {filled.shape}, {len(gr.conn)} bricks, voxel density {dens:.4f}")
    Cb = pm.bead_stiffness(); C = pm.oriented(Cb, oris[filled].astype(float))
    K = gr.assemble(C); log("assembled", K.shape, K.nnz)
    ix, iy, iz = gr.node_ijk.T; bnd = (ix == 0) | (ix == n) | (iy == 0) | (iy == n) | (iz == 0) | (iz == len(lay))
    fixed = (3 * np.where(bnd)[0][:, None] + np.arange(3)).ravel(); X = gr.xyz[bnd]
    VM = [(0, 0), (1, 1), (2, 2), (1, 2), (0, 2), (0, 1)]; U = np.zeros((len(fixed), 6))
    for m, (i, j) in enumerate(VM):
        e = np.zeros((3, 3)); e[i, j] += 0.5; e[j, i] += 0.5                      # unit (engineering) strain m
        U[:, m] = (X @ e.T).ravel()
    us = gr.solve(K, fixed, U)
    c = (gr.ijk + 0.5) / np.array(filled.shape); inner = np.all((c > 0.25) & (c < 0.75), 1); vin = 0.5 ** 3 * filled.size
    Ceff = np.zeros((6, 6)); Call = np.zeros((6, 6))
    for m, u in enumerate(us):
        _, sg = gr.stress(u, C); Ceff[:, m] = sg[inner].sum(0) / vin; Call[:, m] = sg.sum(0) / filled.size
    dens_in = filled.reshape(-1)[np.ravel_multi_index(gr.ijk[inner].T, filled.shape)].sum() / vin
    Cs = (Ceff + Ceff.T) / 2; orth = Cs.copy()
    for i in range(6):
        for j in range(6):
            if (i < 3) != (j < 3) or (i >= 3 and i != j): orth[i, j] = 0
    S = np.linalg.inv(orth); eng = dict(Ex=1 / S[0, 0], Ey=1 / S[1, 1], Ez=1 / S[2, 2], Gyz=orth[3, 3], Gxz=orth[4, 4], Gxy=orth[5, 5])
    res = dict(gcode=os.path.basename(os.path.dirname(gcode)), voxel_mm=[VX, VX, dz], block=list(filled.shape), bricks=len(gr.conn), density_voxels=float(dens), density_inner=float(dens_in),
               C_inner=Ceff.tolist(), C_whole_block=Call.tolist(), C_orthotropic=orth.tolist(), engineering_MPa=eng,
               asymmetry=float(np.abs(Ceff - Ceff.T).max() / np.abs(Ceff).max()), dropped_coupling=float(np.abs(Cs - orth).max() / np.abs(Cs).max()),
               upper_bound_density_times_E=float(dens_in * pm.E_L))
    log(json.dumps({k: res[k] for k in ("density_voxels", "density_inner", "engineering_MPa", "asymmetry", "dropped_coupling", "upper_bound_density_times_E")}))
    json.dump(res, open(out_json, "w"), indent=1)

def lid_strip(gcode, stl, out, width=10.0):
    os.makedirs(out, exist_ok=True)
    R = G.Regions(gcode, stl, log=lambda *a: None); L = R.g["layers"]; dz = L[len(L) // 2]["h"]; lo, hi = R.mesh.bounds
    nx = int(np.ceil((hi[0] - lo[0] + 0.6) / VX)); ny = int(round(width / VX)); x0, y0 = lo[0] - 0.3, -width / 2
    import trimesh
    from trimesh.intersections import mesh_multiplane
    zs = R.ztop - R.h / 2 + 1e-4; secs, _, _ = mesh_multiplane(R.mesh, [0, 0, 0], [0, 0, 1], zs)
    filled = np.zeros((len(L), ny, nx), bool); inside = np.zeros_like(filled); oris = np.zeros((len(L), ny, nx, 4), np.float32)
    px_save = G.PX; G.PX = PXF
    for k, l in enumerate(L):
        seg = l["seg"].copy(); seg[:, :4] -= np.tile(R.shift, 2)
        cov, c2, s2 = draw_layer(seg, x0, y0, nx, ny, [G.WALL, G.SKIN, G.SPARSE])
        I = G.section_mask(np.asarray(secs[k]), x0, y0, nx * NB, ny * NB).reshape(ny, NB, nx, NB).mean((1, 3)) >= 0.5
        inside[k] = I; filled[k] = (cov >= 0.5) & I; oris[k] = ori_from(c2, s2)
    G.PX = px_save
    zc = (np.arange(len(L)) + 0.5) * dz; yc = y0 + (np.arange(ny) + 0.5) * VX; xc = x0 + (np.arange(nx) + 0.5) * VX
    results = {}
    A_top = (hi[0] - lo[0]) * (hi[1] - lo[1]); p = 100.0 / A_top                         # same pressure as the 100 N stacking case
    for name, mask in (("lines", filled), ("regions", inside)):
        gr = Grid(mask, VX, VX, dz); iz, iy, ix = gr.ijk.T
        if name == "lines": C = pm.oriented(pm.bead_stiffness(), oris[mask].astype(float))
        else:
            pts = np.stack([xc[ix], yc[iy], zc[iz]], 1); fs, fi, ori, known = R.sample(pts)
            mat = pm.Printed(R.stats["infill_density"], R.g.get("sparse_infill_pattern", "gyroid")); C = mat.C(fs.astype(float), fi.astype(float), ori.astype(float), known)
            results["infill_density"] = R.stats["infill_density"]
        log(name, "bricks", len(gr.conn), "nodes", gr.nn); K = gr.assemble(C); log("assembled", K.nnz)
        nix, niy, niz = gr.node_ijk.T
        rim = np.where(niz == niz.max())[0]; fixed = (3 * rim[:, None] + np.arange(3)).ravel()       # rim end face (printed last) held
        f = np.zeros(3 * gr.nn); bot = np.where(iz == 0)[0]                                     # pressure on the printed-first face = lid top
        for a in range(4): np.add.at(f, 3 * gr.conn[bot, a] + 2, p * VX * VX / 4)
        u = gr.solve(K, fixed, np.zeros(len(fixed)), f=f, tol=1e-8)[0]; del K; cp.get_default_memory_pool().free_all_blocks()
        eps, sg = gr.stress(u, C); vm = von_mises(sg); uz = u[2::3]
        ctr = np.abs(gr.xyz[:, 0] + x0) < 2.0; face = niz == 0
        results[name] = dict(bricks=len(gr.conn), applied_N=float(f.sum()), sag_centre_mm=float(uz[ctr & face].mean()), sag_max_mm=float(np.abs(u.reshape(-1, 3)).max()),
                             vm_max=float(vm.max()), vm_p999=float(np.percentile(vm, 99.9)), szz_max=float(sg[:, 2].max()), szz_p999=float(np.percentile(sg[:, 2], 99.9)),
                             strain_energy=float(0.5 * f @ u))
        np.savez_compressed(f"{out}/strip_{name}.npz", ijk=gr.ijk.astype(np.int16), vm=vm.astype(np.float32), szz=sg[:, 2].astype(np.float32), uz=uz.astype(np.float32), conn=gr.conn, x0=x0, y0=y0, vx=VX, dz=dz)
        log(json.dumps(results[name]))
    results["ratio_regions_over_lines"] = {k: results["regions"][k] / results["lines"][k] for k in ("sag_centre_mm", "sag_max_mm", "vm_p999", "szz_p999", "strain_energy")}
    results.update(width_mm=width, voxel_mm=[VX, VX, dz], gpu=cp.cuda.runtime.getDeviceProperties(cp.cuda.Device().id)["name"].decode())
    json.dump(results, open(f"{out}/strip_result.json", "w"), indent=1); log(json.dumps(results["ratio_regions_over_lines"]))

def table(cell_dir, material_json):
    """Collect the unit-cell results into the material file used by printed_material.py."""
    import glob
    mat = json.load(open(material_json)); tab = {}
    for f in sorted(glob.glob(f"{cell_dir}/*.json")):
        r = json.load(open(f)); pat = "".join(c for c in os.path.basename(f)[:-5] if c.isalpha())
        tab.setdefault(pat, []).append((r["density_inner"], r["C_orthotropic"], r["engineering_MPa"]))
    mat["infill"] = {p: dict(density=[d for d, _, _ in sorted(v)], C=[c for _, c, _ in sorted(v)], engineering_MPa=[e for _, _, e in sorted(v)]) for p, v in tab.items()}
    mat["infill"]["note"] = "effective stiffness of the sparse infill from voxel_fea.py cell; density = plastic share of the zone; Voigt order xx yy zz yz xz xy"
    json.dump(mat, open(material_json, "w"), indent=1)
    for p, v in tab.items():
        for d, _, e in sorted(v): print(p, f"{d:.3f}", {k: round(x, 1) for k, x in e.items()})

if __name__ == "__main__":
    if sys.argv[1] == "cell": unit_cell(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "table": table(sys.argv[2], sys.argv[3])
    else: lid_strip(sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]) if len(sys.argv) > 5 else float(os.environ.get("STRIP_WIDTH", "10")))
