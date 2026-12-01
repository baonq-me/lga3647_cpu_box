"""12-slot storage box for bare LGA-3647 CPUs (Xeon Scalable, non-fabric).

CPU numbers come from Intel's package mechanical drawings (TMSDG 616776,
Appendix B). Run:  python src/make_lga3647_box.py   -> two STLs in models/ + checks.
The CPUs stand upright on a short edge: x = CPU short edge (56.5 mm), y = stacking direction,
z = up = CPU long edge (76 mm). Units: mm.
"""
import numpy as np, trimesh
from functools import reduce
from shapely.geometry import box as sbox, Polygon
from shapely.geometry.polygon import orient
from manifold3d import Manifold, CrossSection, FillRule
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

# ---- CPU, worst case from the drawing -------------------------------------
CPU_L, CPU_W = 76.0 + 0.07, 56.5 + 0.07      # substrate, max
CPU_T_MAX, CPU_T_MIN = 5.525 + 0.269, 5.525 - 0.269   # lands -> IHS top
LSC = 1.219                                   # land-side components, max
CPU_X, CPU_Z = CPU_W, CPU_L                   # across the slot / standing height: the CPU stands on a short edge
CAP_HALF_X, CAP_Z = 10.25, (23.0, 53.0)       # LSC zone = socket centre cavity (28.4 x 18.5 mm, centred on the package) + margin

# ---- box parameters --------------------------------------------------------
N = 12
FLOOR = 1.0                   # 5 layers of 0.2 mm (2.0 until 2026-12-01; 1.2-1.6 leave zero-volume slivers where the side-wall tops meet the dividers, the STL is not watertight)
SLOT_L = CPU_X + 0.8          # 57.37 slot length (x)
GAP = 6.4                     # IHS-side face -> land-side rails
RAIL = 2.0                    # rail stand-off, keeps lands/caps off the wall
PLATE = 1.0                   # divider thickness (1.4 until 2026-12-01, 1.6 until 2026-11-29)
PITCH = GAP + RAIL + PLATE    # 9.4
WALL = 1.2                    # x-side walls (1.8 until 2026-11-29; 0.85-1.0 fail the CPU-vs-lid check in the end slots); FLOOR, PLATE, WALL and END_WALL are those of variant d10, whose base was load-tested as printed on 2026-12-01
END_WALL = 2.25               # y-end walls (2.4 until 2026-12-01, 3.0 until 2026-11-29): the last slot's relief recess goes END_RECESS deep into one of them
END_RECESS = 1.4              # caps relief of slot N in the end wall (same outline as the divider windows)
MIN_PRINTED = 0.85            # thinnest wall the slicer still prints: two 0.42 mm lines
H_SIDE = 60.0                 # x-side walls (lower: the upper CPU edges stay grippable)
H_PLATE = 76.3                # dividers and y-end walls, above floor (0.23 mm above the tallest CPU)
PLATE_UP = 21.0               # half-width of the dividers above the side walls
RAIL_BOT_H = 1.5              # land-side contact only within 1.5 mm of an edge
SEG_X = (12.5, 19.5)          # top rail segments, |x| range
# relief over the land-side components: window through each divider, pocket in the end wall
WIN = [(-11.25, 21), (11.25, 21), (11.25, 58.5), (0, 69.75), (-11.25, 58.5)]   # (x, z above floor): 45 deg roof to a point, no bridge (shoulder 58 is the lowest that clears a tilted CPU's components)
SEG_Z0 = 74.5
LID_CLR, LID_WALL, LID_TOP = 0.3, 1.8, 3.6      # lid wall 1.8 (2.4 until 2026-11-29); top 3.6: FEA showed the lid top plate is the weakest member
SHOULDER = 22.0               # plinth height = natural grip of the base
CEIL_GAP = 0.2
DET_Z, DET_LEN = 34.0, 60.0
STRAP_Y, STRAP_W, STRAP_D = 45.0, 13.0, 1.0
BED = 220.0
# reinforcement of the stress concentrations found by FEA (0 switches a feature off)
LID_CHAMFER = 1.5             # 45 deg fillet, lid ceiling -> lid walls, all round
BASE_TOP_CHAMFER = 1.6        # matching chamfer on the top outer edge of the base end walls
LID_GUSSET = WALL              # 45 deg gusset along the two long ceiling corners (above the low side walls); since WALL is 1.2 (2026-11-29) it lies inside LID_CHAMFER and adds nothing
SHOULDER_FILLET = 1.0         # 45 deg fillet where the upper walls rise from the plinth shoulder
LEAD_IN = 1.2                 # lid rim lead-in chamfer (must clear SHOULDER_FILLET)
ROOT_FILLET = 1.2             # fillet joining each divider to the side walls, land side only

IN_X = SLOT_L
IN_Y = N * (GAP + RAIL) + (N - 1) * PLATE          # 111.8
Y0 = -IN_Y / 2
UP_X, UP_Y = IN_X + 2 * WALL, IN_Y + 2 * END_WALL    # upper body outer
OUT_X, OUT_Y = UP_X + 2 * (LID_CLR + LID_WALL), UP_Y + 2 * (LID_CLR + LID_WALL)
ZF = FLOOR
Z_TOP_BASE = ZF + H_PLATE
Z_CEIL = Z_TOP_BASE + CEIL_GAP
Z_TOTAL = Z_CEIL + LID_TOP

# ---- helpers ---------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def rings(geom):
    out = []
    for p in (geom.geoms if hasattr(geom, "geoms") else [geom]):
        p = orient(p, 1.0)
        out.append(np.array(p.exterior.coords[:-1]))
        out += [np.array(i.coords[:-1]) for i in p.interiors]
    return out

def extrude(geom, z0, z1):
    cs = CrossSection(rings(geom), FillRule.EvenOdd)
    return Manifold.extrude(cs, z1 - z0).translate([0, 0, z0])

def rrect(w, h, r):
    return sbox(-w / 2 + r, -h / 2 + r, w / 2 - r, h / 2 - r).buffer(r, quad_segs=12)

def prism_yz(pts, x0, x1):          # polygon in (y,z), extruded along +x
    m = extrude(Polygon(pts), 0, x1 - x0)
    return m.transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])

def prism_xz(pts, y0, y1):          # polygon in (x,z), extruded along y
    m = extrude(Polygon(pts), 0, y1 - y0)
    return m.transform([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]])

def loft(*levels):                # convex hull through convex outlines: (outline, z), ...
    pts = [np.c_[r, np.full(len(r), z)] for g, z in levels for r in rings(g)[:1]]
    return Manifold.hull_points(np.vstack(pts))

def text_geom(s, size):
    tp = TextPath((0, 0), s, size=size, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    polys = [Polygon(p).buffer(0) for p in tp.to_polygons() if len(p) >= 3]
    g = reduce(lambda a, b: a.symmetric_difference(b), polys)
    x0, y0, x1, y1 = g.bounds
    from shapely import affinity
    return affinity.translate(g, -(x0 + x1) / 2, -(y0 + y1) / 2)

# ---- base ------------------------------------------------------------------
def make_base(engrave=True, detent=True):    # engrave is unused: the base carries no lettering
    hx, hy = IN_X / 2, IN_Y / 2
    up = rrect(UP_X, UP_Y, 2.0)
    body = extrude(rrect(OUT_X, OUT_Y, 4.7), 0, SHOULDER)
    body += loft((up, 0), (up, Z_TOP_BASE - BASE_TOP_CHAMFER), (up.buffer(-BASE_TOP_CHAMFER), Z_TOP_BASE))
    if SHOULDER_FILLET:
        f = SHOULDER_FILLET
        body += loft((up.buffer(f), SHOULDER - 1), (up.buffer(f), SHOULDER), (up.buffer(-1), SHOULDER + f + 1))
    body -= box(-hx, hx, -hy, hy, ZF, Z_TOP_BASE + 1)
    for s in (-1, 1):   # lower the x-side walls between the full-height end walls
        xa, xb = sorted((s * hx, s * (UP_X / 2 + 1)))
        body -= box(xa, xb, -hy, hy, ZF + H_SIDE, Z_TOP_BASE + 1)
    add = []
    e = 0.2             # overlap into walls/floor for clean unions
    u = PLATE_UP
    plate_prof = [(-hx - e, -e), (hx + e, -e), (hx + e, H_SIDE), (u + 2, H_SIDE), (u, H_SIDE + 2),
                  (u, H_PLATE - 1.5), (u - 1.5, H_PLATE), (-u + 1.5, H_PLATE), (-u, H_PLATE - 1.5),
                  (-u, H_SIDE + 2), (-u - 2, H_SIDE), (-hx - e, H_SIDE)]
    plate_prof = [(x, z + ZF) for x, z in plate_prof]
    for k in range(1, N + 1):
        yB = Y0 + PITCH * (k - 1) + GAP + RAIL        # land-side wall of slot k
        if k < N:
            add.append(prism_xz(plate_prof, yB, yB + PLATE))
        add.append(box(-hx - e, hx + e, yB - RAIL, yB + e, ZF - e, ZF + RAIL_BOT_H))   # bottom rail
        seg = [(yB + e, ZF + SEG_Z0 - RAIL - e), (yB - RAIL, ZF + SEG_Z0), (yB - RAIL, ZF + H_PLATE - 0.8),
               (yB - RAIL + 0.8, ZF + H_PLATE), (yB + e, ZF + H_PLATE)]
        for s in (-1, 1):
            xa, xb = sorted((s * SEG_X[0], s * SEG_X[1]))
            add.append(prism_yz(seg, xa, xb))
            if ROOT_FILLET:     # stays 0.8 mm clear of the land plane (rail stand-off is 2.0)
                tri = Polygon([(s * (hx + e), yB + e), (s * (hx - ROOT_FILLET), yB + e), (s * (hx + e), yB - ROOT_FILLET)])
                add.append(extrude(tri, ZF - e, ZF + H_SIDE))
    for s in ((-1, 1) if detent else ()):   # detent ridges on the x-side walls
        x = s * UP_X / 2
        tri = [(x - s * 0.2, DET_Z - 1.2), (x + s * 0.6, DET_Z), (x - s * 0.2, DET_Z + 1.2)]
        add.append(prism_xz(tri if s > 0 else tri[::-1], -DET_LEN / 2, DET_LEN / 2))
    body = Manifold.batch_boolean([body] + add, __import__("manifold3d").OpType.Add)
    win = [(x, z + ZF) for x, z in WIN]
    for k in range(1, N + 1):
        yB = Y0 + PITCH * (k - 1) + GAP + RAIL
        body -= prism_xz(win, yB - 0.1, yB + (PLATE + 0.1 if k < N else END_RECESS))
    return body

# ---- lid (modelled in closed position, exported flipped) --------------------
def make_lid(engrave=True):
    lid = extrude(rrect(OUT_X, OUT_Y, 4.7), SHOULDER, Z_TOTAL)
    inner = rrect(UP_X + 2 * LID_CLR, UP_Y + 2 * LID_CLR, 2.0 + LID_CLR)
    lid -= loft((inner, SHOULDER - 1), (inner, Z_CEIL - LID_CHAMFER), (inner.buffer(-LID_CHAMFER), Z_CEIL))
    wide = inner.buffer(LEAD_IN)                    # lead-in chamfer on the inner rim
    lid -= loft((wide, SHOULDER - 1), (wide, SHOULDER), (inner.buffer(-1), SHOULDER + LEAD_IN + 1))
    if LID_GUSSET:      # only between the full-height end walls of the base
        yg = IN_Y / 2 - 0.5
        for s in (-1, 1):
            xw = s * (UP_X / 2 + LID_CLR)
            tri = [(xw + s * 0.2, Z_CEIL + 0.2), (xw - s * (LID_GUSSET + 0.2), Z_CEIL + 0.2), (xw + s * 0.2, Z_CEIL - LID_GUSSET - 0.2)]
            lid += prism_xz(tri if s < 0 else tri[::-1], -yg, yg)
    for s in (-1, 1):   # detent grooves
        x = s * (UP_X / 2 + LID_CLR)
        tri = [(x - s * 0.2, DET_Z - 1.5), (x + s * 0.75, DET_Z), (x - s * 0.2, DET_Z + 1.5)]
        lid -= prism_xz(tri if s > 0 else tri[::-1], -DET_LEN / 2 - 1, DET_LEN / 2 + 1)
        lid -= box(-OUT_X, OUT_X, s * STRAP_Y - STRAP_W / 2, s * STRAP_Y + STRAP_W / 2, Z_TOTAL - STRAP_D, Z_TOTAL + 1)
    if engrave:
        from shapely import affinity
        g = affinity.rotate(text_geom(f"LGA3647 x{N}", 8.0), 90, origin=(0, 0))
        lid -= extrude(g, Z_TOTAL - 0.6, Z_TOTAL + 1)
    return lid

# ---- worst-case CPU solid for interference checks ---------------------------
def cpu(k, toward_lands, dz=0.0, t=CPU_T_MAX, shrink=0.02, dx=0.0):
    yA = Y0 + PITCH * (k - 1)
    y = yA + (GAP - t if toward_lands else 0.0)
    return _cpu(y, dz, t, shrink).translate([dx, 0, 0])

def _cpu(y, dz, t, shrink):
    body = box(-CPU_X / 2 + shrink, CPU_X / 2 - shrink, y + shrink, y + t - shrink, ZF + dz + shrink, ZF + dz + CPU_Z)
    caps = box(-CAP_HALF_X, CAP_HALF_X, y + t - shrink, y + t + LSC, ZF + dz + CAP_Z[0], ZF + dz + CAP_Z[1])
    return body + caps

def caps_tilted(k, dz, frac=0.97):
    """Caps block of a min-thickness CPU lifted by dz and pivoted on the top rail
    segments until its bottom edge reaches the land-side wall (worst tilt)."""
    yA = Y0 + PITCH * (k - 1); yl = yA + GAP          # land plane on the rails
    zp = ZF + SEG_Z0
    arm = zp - (ZF + dz)
    if arm <= 1:
        return None, None
    ang = np.degrees(np.arctan(RAIL / arm)) * frac
    caps = box(-CAP_HALF_X, CAP_HALF_X, yl, yl + LSC, ZF + dz + CAP_Z[0], ZF + dz + CAP_Z[1])
    body = box(-CPU_X / 2 + .02, CPU_X / 2 - .02, yl - CPU_T_MIN, yl - .02, ZF + dz + .02, ZF + dz + CPU_Z)
    f = lambda m: m.translate([0, -yl, -zp]).rotate([ang, 0, 0]).translate([0, yl, zp])
    return f(caps), f(body)

def to_trimesh(m):
    mm = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=True)

if __name__ == "__main__":
    import os, sys
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
    os.makedirs(out, exist_ok=True)
    base, lid = make_base(), make_lid()
    ok = True
    def check(name, cond, detail=""):
        global ok
        ok &= bool(cond)
        print(f"[{'PASS' if cond else 'FAIL'}] {name} {detail}")

    worst = 0.0
    for k in range(1, N + 1):
        for side in (False, True):
            for dz in np.arange(0, H_PLATE + 6, 1.0):          # seated + whole insertion path
                worst = max(worst, (base ^ cpu(k, side, dz)).volume())
    check("CPU vs base, all slots, both sides, full insertion sweep", worst < 1e-6, f"max overlap {worst:.6f} mm3")
    hop = Z_CEIL - ZF - (CPU_Z - 0.14)
    worst = max((lid ^ cpu(k, s, dz)).volume() + (base ^ cpu(k, s, dz)).volume()
                for k in range(1, N + 1) for s in (False, True) for dz in (0.0, Z_CEIL - ZF - CPU_Z - 0.02))
    check("CPU vs closed lid + base, seated and lifted to the ceiling", worst < 1e-6, f"max overlap {worst:.6f} mm3")
    check("lid vs base when closed", (lid ^ base).volume() < 0.5 * 2 * DET_LEN, f"{(lid ^ base).volume():.3f} mm3 (detent only)")
    b0, l0 = make_base(False), make_lid(False)
    nodet = (l0 ^ b0).volume()
    strict = (lid ^ make_base(False, detent=False)).volume()
    check("lid vs base without the detent ridges (fillets, chamfers, gussets)", strict < 1e-6, f"{strict:.6f} mm3")
    slop = (SLOT_L - CPU_X) / 2 - 0.02
    worst = max((lid ^ cpu(k, s, dz, dx=d)).volume() + (base ^ cpu(k, s, dz, dx=d)).volume()
                for k in range(1, N + 1) for s in (False, True) for d in (-slop, slop) for dz in (0.0, Z_CEIL - ZF - CPU_Z - 0.02))
    check("CPU pushed to either slot end vs lid + base, seated and lifted", worst < 1e-6, f"max overlap {worst:.6f} mm3")
    print(f"      detent interference volume {nodet:.3f} mm3")
    print(f"      vertical play closed: {hop:.2f} mm (< bottom rail {RAIL_BOT_H} mm)")
    check("caps clear the land-side wall when seated (bottom edge behind rail)", RAIL - LSC >= 0.7, f"margin {RAIL - LSC:.2f} mm")
    wc = wn = wb = 0.0
    for k in range(1, N + 1):
        for dz in np.arange(1.5, H_PLATE - 4.8, 0.5):
            caps, body = caps_tilted(k, dz)
            if caps is None: continue
            wc = max(wc, (base ^ caps).volume()); wb = max(wb, (base ^ body).volume())
            if k < N: wn = max(wn, (cpu(k + 1, False) ^ caps).volume())
    check("caps vs base, CPU lifted and tilted fully toward the land side", wc < 1e-6, f"max overlap {wc:.6f} mm3")
    check("caps vs neighbour CPU through the relief window, same tilt", wn < 1e-6, f"max overlap {wn:.6f} mm3")
    print(f"      (tilted body vs base overlap {wb:.4f} mm3 - confirms the tilt reaches the wall)")
    check("slot clearance on thickness", GAP - CPU_T_MAX >= 0.5, f"{GAP - CPU_T_MAX:.2f} mm")
    check("caps keep-in clear of top rail segments", SEG_X[0] - CAP_HALF_X >= 2, f"{SEG_X[0] - CAP_HALF_X:.1f} mm")
    thin = min(WALL, END_WALL - END_RECESS, FLOOR)
    check("thinnest wall printable (side wall, end wall behind the relief recess, floor)", thin >= MIN_PRINTED, f"{thin:.2f} mm (at least {MIN_PRINTED} mm)")

    for name, m, flip in (("lga3647_cpu_box_base.stl", base, False), ("lga3647_cpu_box_lid.stl", lid, True)):
        if flip:
            m = m.rotate([180, 0, 0])
        tm = to_trimesh(m)
        tm.apply_translation([-tm.bounds[:, 0].mean(), -tm.bounds[:, 1].mean(), -tm.bounds[0, 2]])
        ext = tm.extents
        check(f"{name}: watertight, single body", tm.is_watertight and tm.is_winding_consistent and len(m.decompose()) == 1,
              f"{len(tm.faces)} tris, {tm.volume / 1000:.1f} cm3")
        check(f"{name}: fits {BED:.0f} mm bed", ext[0] <= BED and ext[1] <= BED, f"{ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm")
        tm.export(os.path.join(out, name))
    print(f"closed box: {OUT_X:.1f} x {OUT_Y:.1f} x {Z_TOTAL:.1f} mm, pitch {PITCH:.1f} mm, "
          f"{OUT_X * OUT_Y * Z_TOTAL / 1e6:.2f} L")
    sys.exit(0 if ok else 1)
