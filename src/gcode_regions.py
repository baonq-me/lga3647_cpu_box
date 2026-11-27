"""Read sliced G-code (Bambu Studio) and tell, for any point of the part, what the printer puts there.
Every layer is drawn on a 0.1 mm grid from the extrusion moves and their line widths, and compared with the
cross-section of the STL at that height.  A point is then one of
   solid   - covered by walls or solid skins; the local bead direction is kept (as cos/sin of 2x and 4x the angle)
   infill  - inside the part, not solid, in the zone the sparse infill pattern fills
   empty   - inside the part but left unfilled (small gaps between walls)
Coordinates are those of the STL file (the slicer only shifts the part on the bed; the shift is found by overlap).
usage: gcode_regions.py PART.gcode PART.stl          prints the registration and volume/mass checks"""
import re, sys, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

WALL, SKIN, SPARSE = 0, 1, 2
FEATURES = {"Outer wall": WALL, "Inner wall": WALL, "Overhang wall": WALL, "Gap infill": WALL, "Floating vertical shell": WALL,
            "Internal solid infill": SKIN, "Top surface": SKIN, "Bottom surface": SKIN, "Bridge": SKIN, "Sparse infill": SPARSE}
A_FIL = np.pi * 1.75 ** 2 / 4            # filament cross-section, mm2
RHO = 1.27e-3                            # g/mm3
PX = 0.1                                 # raster pixel, mm
_num = {c: re.compile(c + r"(-?\d*\.?\d+)") for c in "XYE"}

def parse(path):
    """-> dict(layers=[dict(z, h, seg=array[n,7]: x0 y0 x1 y1 width class e)], header values, extruded mm3 per class)."""
    layers, cur, feat, width, x, y, wipe = [], None, None, 0.42, 0.0, 0.0, False
    info = {}
    with open(path, errors="ignore") as f:
        for line in f:
            c0 = line[0]
            if c0 == ";":
                if line.startswith("; FEATURE: "): feat = FEATURES.get(line[11:].strip())
                elif line.startswith("; LINE_WIDTH: "): width = float(line[14:])
                elif line.startswith("; Z_HEIGHT: "): cur = dict(z=float(line[12:]), h=None, seg=[]); layers.append(cur)
                elif line.startswith("; LAYER_HEIGHT: ") and cur is not None: cur["h"] = float(line[16:])
                elif line.startswith("; WIPE_START"): wipe = True
                elif line.startswith("; WIPE_END"): wipe = False
                elif line.startswith("; total filament weight [g] : "): info["slicer_g"] = float(line.split(":")[1])
                elif line.startswith("; model printing time: "): info["time"] = line[2:].strip()
                else:
                    m = re.match(r"; (wall_loops|top_shell_layers|bottom_shell_layers|sparse_infill_density|sparse_infill_pattern|layer_height) = (.+)", line)
                    if m: info[m.group(1)] = m.group(2).strip()
                continue
            if c0 != "G" or line[1] != "1" or line[2] != " ": continue
            mx, my, me = _num["X"].search(line), _num["Y"].search(line), _num["E"].search(line)
            nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
            if me and (mx or my) and not wipe and feat is not None and cur is not None:
                e = float(me.group(1))
                if e > 0: cur["seg"].append((x, y, nx, ny, width, feat, e))
            x, y = nx, ny
    layers = [dict(z=l["z"], h=l["h"], seg=np.array(l["seg"], float).reshape(-1, 7)) for l in layers if l["seg"]]
    vol = np.zeros(3)
    for l in layers: np.add.at(vol, l["seg"][:, 5].astype(int), l["seg"][:, 6] * A_FIL)
    info.update(layers=layers, extruded_mm3=vol.tolist())
    return info

def section_mask(segs, x0, y0, nx, ny):
    """Even-odd fill of a planar cross-section given as unordered 2D line segments [n,2,2]."""
    a, b = segs[:, 0], segs[:, 1]
    sw = a[:, 1] > b[:, 1]; a, b = np.where(sw[:, None], b, a), np.where(sw[:, None], a, b)
    ra = np.ceil((a[:, 1] - y0) / PX - 0.5).astype(int); rb = np.ceil((b[:, 1] - y0) / PX - 0.5).astype(int)      # rows whose centre lies in [ya, yb)
    n = np.clip(rb - ra, 0, None); idx = np.repeat(np.arange(len(a)), n)
    rows = np.concatenate([np.arange(s, e) for s, e in zip(ra, ra + n)]) if len(idx) else np.zeros(0, int)
    yc = y0 + (rows + 0.5) * PX; t = (yc - a[idx, 1]) / (b[idx, 1] - a[idx, 1]); xc = a[idx, 0] + t * (b[idx, 0] - a[idx, 0])
    cols = np.clip(np.ceil((xc - x0) / PX - 0.5).astype(int), 0, nx); ok = (rows >= 0) & (rows < ny)
    par = np.zeros((ny, nx + 1), np.int32); np.add.at(par, (rows[ok], cols[ok]), 1)
    return (np.cumsum(par, 1)[:, :nx] % 2).astype(bool)

class Regions:
    def __init__(self, gcode, stl, log=print, reach=2.0):
        import trimesh
        self.g = parse(gcode); self.mesh = trimesh.load(stl); self.log = log
        L = self.g["layers"]; self.ztop = np.array([l["z"] for l in L]); self.h = np.array([l["h"] for l in L])
        lo, hi = self.mesh.bounds
        self.x0, self.y0 = lo[0] - 1.0, lo[1] - 1.0
        self.nx, self.ny = int(np.ceil((hi[0] - lo[0] + 2) / PX)), int(np.ceil((hi[1] - lo[1] + 2) / PX))
        w = np.concatenate([l["seg"][l["seg"][:, 5] == WALL][:, :4] for l in L])
        gmin = np.minimum(w[:, :2].min(0), w[:, 2:].min(0)); gmax = np.maximum(w[:, :2].max(0), w[:, 2:].max(0))
        self.shift = (gmin + gmax) / 2 - (lo[:2] + hi[:2]) / 2            # bed = stl + shift
        dens = float(self.g.get("sparse_infill_density", "15%").rstrip("%")) / 100
        self.reach = int(round(reach * min(8.0, 0.45 / max(dens, 0.02)) / PX)) | 1   # how far from an infill line a point still counts as infill zone
        zs = self.ztop - self.h / 2 + 1e-4
        from trimesh.intersections import mesh_multiplane
        lines, _, _ = mesh_multiplane(self.mesh, [0, 0, 0], [0, 0, 1], zs)
        self.sections = lines
        self._cache = {}
        self.stats = None

    def layer(self, k):
        """-> fields on the pixel grid, each the local share (0..1) of the part's cross-section, averaged over 0.3 mm:
        S solid, R infill zone, and C2, S2, C4, S4 = S times cos/sin of 2x and 4x the bead angle."""
        if k in self._cache: return self._cache[k]
        seg = self.g["layers"][k]["seg"]; nx, ny = self.nx, self.ny
        im = [Image.new("F", (nx, ny), 0.0) for _ in range(5)]; ln = Image.new("L", (nx, ny), 0); dr = [ImageDraw.Draw(i) for i in im]; dl = ImageDraw.Draw(ln)
        p = (seg[:, :4] - np.tile(self.shift + (self.x0, self.y0), 2)) / PX
        ang = np.arctan2(seg[:, 3] - seg[:, 1], seg[:, 2] - seg[:, 0]); tr = np.stack([np.ones_like(ang), np.cos(2 * ang), np.sin(2 * ang), np.cos(4 * ang), np.sin(4 * ang)], 1)
        wpx = np.maximum(1, np.round(seg[:, 4] / PX)).astype(int)
        for i in range(len(seg)):
            xy = (p[i, 0], p[i, 1], p[i, 2], p[i, 3]); w = int(wpx[i])
            if seg[i, 5] == SPARSE: dl.line(xy, fill=1, width=w)
            else:
                for j in range(5): dr[j].line(xy, fill=float(tr[i, j]), width=w)
        A = [np.asarray(i) for i in im]; Lm = np.asarray(ln) > 0
        sec = self.sections[k]
        I = section_mask(np.asarray(sec), self.x0, self.y0, nx, ny) if len(sec) else np.zeros((ny, nx), bool)
        # Lines are drawn a whole number of pixels wide, which leaves one-pixel slits between neighbouring beads and along the part's
        # outline that the real, squeezed beads do not have: grow the drawn area by one pixel and give the new pixels the nearest bead's direction.
        drawn = A[0] > 0
        if drawn.any():
            grown = ndi.binary_dilation(drawn, structure=np.ones((3, 3), bool)); new = grown & ~drawn
            idx = ndi.distance_transform_edt(~drawn, return_distances=False, return_indices=True); A = [a.copy() for a in A]
            for j in range(5): A[j][new] = A[j][idx[0][new], idx[1][new]]
        Sb = (A[0] > 0) & I
        R = I & ~Sb & (ndi.uniform_filter(Lm.astype(np.float32), self.reach) > 1e-6) if Lm.any() else np.zeros_like(I)
        raw = dict(solid=int(Sb.sum()), infill=int(R.sum()), inside=int(I.sum()), drawn=int((A[0] > 0).sum()))
        If = I.astype(np.float32); d3 = ndi.uniform_filter(If, 3); d9 = ndi.uniform_filter(If, 9); near = d3 > 1e-3; far = ~near & (d9 > 1e-4)
        def share(a):                         # share of the cross-section; just outside the outline the nearest inside values are used
            a = a.astype(np.float32); out = np.zeros_like(a)
            out[near] = ndi.uniform_filter(a, 3)[near] / d3[near]; out[far] = ndi.uniform_filter(a, 9)[far] / d9[far]; return out
        out = (share(Sb), share(R), [share(A[j] * Sb) for j in range(1, 5)], near | far, raw)
        self._cache[k] = out
        for old in [j for j in self._cache if abs(j - k) > 2]: del self._cache[old]
        return out

    def sample(self, pts):
        """pts [n,3] in STL coordinates -> fs, fi (solid / infill-zone share), ori [n,4] (mean cos2, sin2, cos4, sin4 of the bead angle, taken
        over the layer and its two neighbours), known (False where the point is outside every drawn cross-section)."""
        n = len(pts); fs = np.zeros(n, np.float32); fi = np.zeros(n, np.float32); ori = np.zeros((n, 4), np.float32); wsum = np.zeros(n, np.float32); known = np.zeros(n, bool)
        k = np.clip(np.searchsorted(self.ztop, pts[:, 2] - 1e-9), 0, len(self.ztop) - 1)
        ix = np.clip(((pts[:, 0] - self.x0) / PX).astype(int), 0, self.nx - 1); iy = np.clip(((pts[:, 1] - self.y0) / PX).astype(int), 0, self.ny - 1)
        order = np.argsort(k, kind="stable"); ks = k[order]; bounds = np.searchsorted(ks, np.arange(len(self.ztop) + 1))
        tot = dict(solid=0.0, infill=0.0, inside=0.0, drawn=0.0)
        for j in range(len(self.ztop)):
            S, R, O, ok, raw = self.layer(j)
            for key in tot: tot[key] += raw[key] * PX * PX * self.h[j]
            for dj, wgt in ((0, 0.5), (-1, 0.25), (1, 0.25)):          # points of layer j+dj take orientation from layer j with this weight
                jj = j + dj
                if jj < 0 or jj >= len(self.ztop): continue
                sel = order[bounds[jj]:bounds[jj + 1]]
                if not len(sel): continue
                a, b = iy[sel], ix[sel]
                for c in range(4): ori[sel, c] += wgt * O[c][a, b]
                wsum[sel] += wgt * S[a, b]
                if dj == 0: fs[sel] = S[a, b]; fi[sel] = R[a, b]; known[sel] = ok[a, b]
            if j % 50 == 0: self.log(f"   layer {j}/{len(self.ztop)}")
        nz = wsum > 1e-6; ori[nz] /= wsum[nz, None]
        ex = self.g["extruded_mm3"]
        self.stats = dict(region_mm3=tot, extruded_mm3=dict(wall=ex[0], skin=ex[1], sparse=ex[2]),
                          solid_packing=(ex[0] + ex[1]) / tot["solid"], infill_density=ex[2] / tot["infill"] if tot["infill"] else 0.0,
                          stl_mm3=float(self.mesh.volume), section_mm3=tot["inside"], drawn_inside_ratio=tot["solid"] / tot["drawn"],
                          slicer_g=self.g.get("slicer_g"), extruded_g=float(sum(ex) * RHO), shift=self.shift.tolist(), layers=len(self.ztop),
                          settings={k: self.g.get(k) for k in ("wall_loops", "top_shell_layers", "bottom_shell_layers", "sparse_infill_density", "sparse_infill_pattern", "layer_height")})
        return fs, fi, ori, known

if __name__ == "__main__":
    r = Regions(sys.argv[1], sys.argv[2]); lo, hi = r.mesh.bounds
    rng = np.random.default_rng(0); pts = lo + rng.random((400000, 3)) * (hi - lo)
    fs, fi, ori, known = r.sample(pts)
    st = r.stats; print(json.dumps(st, indent=1)); t = st["region_mm3"]
    print(f"section volume / STL volume = {st['section_mm3'] / st['stl_mm3']:.4f}")
    print(f"inside the STL section: solid {t['solid'] / t['inside']:.4f}, infill zone {t['infill'] / t['inside']:.4f}, empty {1 - (t['solid'] + t['infill']) / t['inside']:.4f}; drawn inside the section {st['drawn_inside_ratio']:.4f}")
    print(f"orientation strength in solid: mean |cos2,sin2| {np.hypot(ori[:, 0], ori[:, 1])[fs > 0.9].mean():.3f}, |cos4,sin4| {np.hypot(ori[:, 2], ori[:, 3])[fs > 0.9].mean():.3f}")
