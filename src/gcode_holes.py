"""Find places where the G-code leaves a hole that the STL does not have (and extrusion outside the STL).
usage: gcode_holes.py GCODE STL OUT_PREFIX      -> per-layer report + PNG of the worst layers"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_regions as G
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
gc, stl, out = sys.argv[1:4]
R = G.Regions(gc, stl, log=lambda *a: None); PX = G.PX
rows = []
for k in range(len(R.ztop)):
    seg = R.g["layers"][k]["seg"]; nx, ny = R.nx, R.ny
    im = Image.new("L", (nx, ny), 0); dr = ImageDraw.Draw(im)
    p = (seg[:, :4] - np.tile(R.shift + (R.x0, R.y0), 2)) / PX; w = np.maximum(1, np.round(seg[:, 4] / PX)).astype(int)
    for i in range(len(seg)): dr.line((p[i, 0], p[i, 1], p[i, 2], p[i, 3]), fill=1, width=int(w[i]))
    drawn = ndi.binary_dilation(np.asarray(im) > 0, np.ones((3, 3), bool))
    sec = R.sections[k]
    I = G.section_mask(np.asarray(sec), R.x0, R.y0, nx, ny) if len(sec) else np.zeros((ny, nx), bool)
    sparse = np.zeros((ny, nx), bool)
    # infill zone: inside the section and within reach of a sparse line counts as covered (gyroid leaves gaps on purpose)
    S = seg[seg[:, 5] == G.SPARSE]
    if len(S):
        ims = Image.new("L", (nx, ny), 0); ds = ImageDraw.Draw(ims); ps = (S[:, :4] - np.tile(R.shift + (R.x0, R.y0), 2)) / PX
        for i in range(len(S)): ds.line((ps[i, 0], ps[i, 1], ps[i, 2], ps[i, 3]), fill=1, width=4)
        sparse = ndi.uniform_filter((np.asarray(ims) > 0).astype(np.float32), R.reach) > 1e-6
    miss = I & ~drawn & ~sparse
    miss = ndi.binary_opening(miss, np.ones((3, 3), bool))          # drop one-pixel slivers along the outline
    extra = (np.asarray(im) > 0) & ~ndi.binary_dilation(I, np.ones((7, 7), bool))
    lab, n = ndi.label(miss); big = []
    if n:
        sizes = ndi.sum(miss, lab, range(1, n + 1))
        for j in np.argsort(sizes)[::-1][:3]:
            if sizes[j] * PX * PX < 0.5: break
            cy, cx = ndi.center_of_mass(miss, lab, j + 1)
            big.append((round(sizes[j] * PX * PX, 2), round(cx * PX + R.x0, 1), round(cy * PX + R.y0, 1)))
    rows.append((k, round(float(R.ztop[k]), 2), round(I.sum() * PX * PX, 1), round(miss.sum() * PX * PX, 2), round(extra.sum() * PX * PX, 2), big))
    if big and big[0][0] > 2:
        rgb = np.zeros((ny, nx, 3), np.uint8); rgb[I] = (200, 200, 200); rgb[np.asarray(im) > 0] = (60, 110, 180); rgb[miss] = (230, 40, 40); rgb[extra] = (240, 170, 0)
        Image.fromarray(rgb[::-1]).resize((nx * 2, ny * 2), Image.NEAREST).save(f"{out}_layer{k:03d}.png")
tot_miss = sum(r[3] for r in rows)
print(f"layers {len(rows)}; total missing area summed over layers {tot_miss:.1f} mm2")
for r in sorted(rows, key=lambda r: -r[3])[:15]:
    print(f"layer {r[0]:3d} z {r[1]:6.2f}  section {r[2]:7.1f} mm2  missing {r[3]:6.2f} mm2  extra {r[4]:6.2f} mm2  biggest {r[5]}")
