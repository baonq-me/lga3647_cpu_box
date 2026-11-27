import sys, os, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import make_lga3647_box as B
import pyvista as pv
from shapely.geometry import box as sbox, Point
from shapely import affinity

T, SUB = 5.525, 0.942
IH = T - SUB

def pvm(m):
    t = B.to_trimesh(m)
    return pv.PolyData(t.vertices, np.c_[np.full(len(t.faces), 3), t.faces].ravel())

def cpu_parts():
    """Local frame: x = long edge (centred), z = 0..56.5, y = 0 (IHS top) .. T (lands)."""
    # substrate with keying notches
    sub = sbox(-38, 0, 38, 56.5)
    for x, z in ((-38, 44.5), (38, 44.5), (-38, 28.25), (38, 28.25), (-9, 0), (-2, 0)):
        sub = sub.difference(Point(x, z).buffer(1.1))
    step = sbox(-35.4, 3.5, 35.4, 53).buffer(-1.5).buffer(1.5)
    top = sbox(-29.7, 7.5, 27.7, 49).union(sbox(-14.15, 3.5, 14.15, 53)).buffer(-1.2).buffer(1.2)
    def ex(g, y0, y1):          # shapely (x,z) -> solid spanning y0..y1
        return B.extrude(g, 0, y1 - y0).transform([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]])
    ihs = ex(step, 1.45, IH) + ex(top, 0, 1.5)
    ihs -= ex(Point(-24, 43).buffer(0.9), -1, 0.3) + ex(Point(22, 12).buffer(0.9), -1, 0.3)
    txt = B.text_geom("LGA3647", 5.2)
    txt = affinity.translate(txt, 0, 34)
    txt2 = affinity.translate(B.text_geom("XCC 28C 2.70GHZ", 3.0), 0, 26)
    mark = ex(txt.union(txt2), -0.03, 0.02)
    # lands: hex grid of pads, centre gap and cavity left empty
    pts = []
    for r, z in enumerate(np.arange(28.25 - 25.5, 28.25 + 25.6, 0.9906)):
        for x in np.arange(-36.9, 36.95, 0.8585) + (0.43 if r % 2 else 0):
            if abs(x) < 1.3 or abs(x) > 36.95: continue
            dz = abs(z - 28.25)
            if abs(x) < 13.5 and dz < 9.6 and abs(x) + dz < 19.5: continue
            pts.append((x, T + 0.012, z))
    pad = pv.Disc(inner=0, outer=0.33, normal=(0, 1, 0), c_res=8)
    lands = pv.PolyData(np.array(pts)).glyph(geom=pad, scale=False, orient=False)
    caps = None
    rng = np.random.default_rng(3)
    for x in np.arange(-9.5, 10, 2.4):
        for z in np.arange(28.25 - 6, 28.25 + 6.1, 2.0):
            if abs(x) + abs(z - 28.25) > 13: continue
            c = B.box(x - 0.8, x + 0.8, T, T + 0.75, z - 0.45, z + 0.45)
            caps = c if caps is None else caps + c
    return [(pvm(ex(sub, IH, T)), dict(color="#1d6b3c", pbr=True, metallic=0.0, roughness=0.55)),
            (pvm(ihs), dict(color="#aeb3ba", specular=0.5, specular_power=30, diffuse=0.7, ambient=0.12)),
            (pvm(mark), dict(color="#4d5157", specular=0.1, diffuse=0.7, ambient=0.1)),
            (lands, dict(color="#e0b040", specular=0.6, specular_power=20, diffuse=0.85, ambient=0.2)),
            (pvm(caps), dict(color="#a98a5c", pbr=True, metallic=0.2, roughness=0.5))]

PARTS = cpu_parts()

def add_cpu(p, M):
    for mesh, kw in PARTS:
        p.add_mesh(mesh.copy().transform(np.array(M, float), inplace=False), smooth_shading=False, **kw)

def Tm(R=np.eye(3), t=(0, 0, 0)):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M


R_UP = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]])     # CPU upright in its slot: its long edge (local x) becomes the box's z, its short edge the box's x
Rx = lambda a: np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
Rz = lambda a: np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
BOX_COL = "#3a4350"
BASE = pvm(B.make_base())
LID_M = B.make_lid()

def scene(fname, pos, focal, up=(0, 0, 1), mode="open", lifted=6, zoom=1.0, size=(1800, 1260)):
    p = pv.Plotter(off_screen=True, window_size=size, lighting="none")
    box_kw = dict(color=BOX_COL, pbr=True, metallic=0.0, roughness=0.6, smooth_shading=True, split_sharp_edges=True, feature_angle=30)
    p.add_mesh(BASE, **box_kw)
    if mode == "open":
        lid = LID_M.rotate([180, 0, 0]).translate([0, 0, B.Z_TOTAL]).rotate([0, 0, 12]).translate([118, 18, 0])
        p.add_mesh(pvm(lid), **box_kw)
        add_cpu(p, Tm(Rz(np.radians(-18)) @ Rx(np.radians(-90)), (118, -95, T)) @ Tm(t=(0, 0, -28.25)))
        add_cpu(p, Tm(Rz(np.radians(160)) @ Rx(np.radians(90)), (20, -120, 0.0)) @ Tm(t=(0, 0, -28.25)))
    elif mode == "cutaway":      # lid on, front-right quarter removed
        cut = LID_M - B.box(0, 100, -100, 0, 0, 100)
        p.add_mesh(pvm(cut), **box_kw); lifted = None
    elif mode == "closed":
        p.add_mesh(pvm(LID_M), **box_kw); lifted = None
    for k in range(1, B.N + 1):
        yA = B.Y0 + B.PITCH * (k - 1) + 0.25
        add_cpu(p, Tm(R_UP, t=(28.25, yA, B.ZF + 38 + (30 if k == lifted else 0))))
    floor = pv.Plane(center=(40, -20, -0.05), direction=(0, 0, 1), i_size=1400, j_size=1400)
    p.add_mesh(floor, color="#f4f2ee", pbr=True, metallic=0.0, roughness=0.95)
    for posl, inten in (((300, -350, 500), 1.25), ((-400, -200, 350), 0.8), ((100, 400, 300), 0.55), ((0, -100, 600), 0.55)):
        p.add_light(pv.Light(position=posl, focal_point=(30, -20, 20), intensity=inten, light_type="scene light", positional=False))
    p.set_background("#f3f1ec", top="#ffffff")
    try: p.enable_ssao(radius=12, bias=0.5, kernel_size=128, blur=True)
    except Exception as e: print("ssao off", e)
    p.enable_anti_aliasing("ssaa")
    p.camera_position = [pos, focal, up]
    p.camera.view_angle = 28; p.camera.zoom(zoom)
    p.screenshot(fname); p.close()

import os
out = os.path.join(ROOT, "docs", "images", "renders") + os.sep
os.makedirs(out, exist_ok=True)
V = [("01_front_right", (330, -400, 300), (45, -30, 22), {}),
     ("02_front_left", (-300, -420, 260), (30, -30, 22), {}),
     ("03_back_right", (380, 330, 280), (40, 0, 22), {}),
     ("04_top_down", (40, -30, 760), (40, -30, 0), dict(up=(0, 1, 0))),
     ("05_end_view_ihs_faces", (0, -470, 170), (0, -20, 30), dict(zoom=1.5)),
     ("06_side_view", (-520, 0, 110), (0, 0, 32), dict(zoom=1.5)),
     ("07_closeup_slots", (150, -230, 150), (5, -45, 45), dict(zoom=1.1)),
     ("08_closed_cutaway", (300, -330, 230), (0, 0, 28), dict(mode="cutaway", zoom=1.3)),
     ("09_closed", (300, -330, 230), (0, 0, 28), dict(mode="closed", zoom=1.3))]
for name, pos, foc, kw in V:
    scene(f"{out}lga3647_cpu_box_{name}.png", pos, foc, **kw)
from PIL import Image
ims = [Image.open(f"{out}lga3647_cpu_box_{n}.png").resize((900, 630)) for n, *_ in V]
sheet = Image.new("RGB", (2700, 1890), "white")
for i, im in enumerate(ims): sheet.paste(im, ((i % 3) * 900, (i // 3) * 630))
sheet.save(out + "lga3647_cpu_box_all_angles.png")

# interactive 3D model (GLB): base + lid beside + the CPUs
import trimesh
sc = trimesh.Scene()
def addpv(mesh, col, name):
    m = mesh.triangulate()
    t = trimesh.Trimesh(np.asarray(m.points), m.faces.reshape(-1, 4)[:, 1:], process=False)
    rgb = [int(col[i:i + 2], 16) for i in (1, 3, 5)] + [255]
    t.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(baseColorFactor=rgb, metallicFactor=0.1, roughnessFactor=0.6))
    sc.add_geometry(t, node_name=name)
addpv(BASE, BOX_COL, "base")
addpv(pvm(LID_M.rotate([180, 0, 0]).translate([0, 0, B.Z_TOTAL]).translate([110, 0, 0])), BOX_COL, "lid")
cols = ["#1d6b3c", "#aeb3ba", "#4d5157", "#e0b040", "#a98a5c"]
for k in range(1, B.N + 1):
    M = Tm(R_UP, t=(28.25, B.Y0 + B.PITCH * (k - 1) + 0.25, B.ZF + 38 + (30 if k == 6 else 0)))
    for j, (mesh, kw) in enumerate(PARTS):
        addpv(mesh.copy().transform(M, inplace=False), cols[j], f"cpu{k}_{j}")
sc.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))   # z-up -> glTF y-up
sc.export(os.path.join(ROOT, "models", "lga3647_cpu_box_with_cpus_3d.glb"))
