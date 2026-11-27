"""Simplified solid model of one bare LGA-3647 CPU, for visualisation and as a printable fit-test dummy.

Run:  python src/make_lga3647_cpu.py   -> models/lga3647_cpu_model.stl + checks.
Overall dimensions are the nominal values of Intel's package drawing (TMSDG 616776): substrate
76.0 x 56.5 mm, 5.525 mm from the lands to the top of the heat spreader, land-side components
up to 1.219 mm.  The heat-spreader outline, the edge notches and the component layout are
simplified, and the contact lands are not modelled.
STL frame: x = long edge, y = short edge, z = up; heat spreader on top, components at z = 0.
"""
import os, sys, numpy as np
from shapely.geometry import box as sbox, Point
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_lga3647_box as B

L, W = 76.0, 56.5             # substrate
T = 5.525                     # lands -> heat-spreader top
SUB = 0.942                   # substrate thickness used for the model
LSC = B.LSC                   # land-side components, maximum height
CY = W / 2

def make_cpu():
    z_land = LSC; z_sub = z_land + SUB; z_top = z_land + T
    sub = sbox(-L / 2, 0, L / 2, W)
    for x, y in ((-L / 2, 44.5), (L / 2, 44.5), (-L / 2, CY), (L / 2, CY), (-9, 0), (-2, 0)):   # keying notches
        sub = sub.difference(Point(x, y).buffer(1.1))
    step = sbox(-35.4, 3.5, 35.4, 53).buffer(-1.5).buffer(1.5)                                    # heat-spreader flange
    top = sbox(-29.7, 7.5, 27.7, 49).union(sbox(-14.15, 3.5, 14.15, 53)).buffer(-1.2).buffer(1.2)   # raised contact face
    m = B.extrude(sub, z_land, z_sub) + B.extrude(step, z_sub - 0.05, z_top - 1.45) + B.extrude(top, z_top - 1.5, z_top)
    for x, y in ((-24, 43), (22, 12)):                                                            # two dimples in the top face
        m -= B.extrude(Point(x, y).buffer(0.9), z_top - 0.3, z_top + 1)
    for x in np.arange(-9.5, 10, 2.4):                                                            # land-side components
        for y in np.arange(CY - 6, CY + 6.1, 2.0):
            if abs(x) + abs(y - CY) <= 13:
                m += B.box(x - 0.8, x + 0.8, y - 0.45, y + 0.45, 0, z_land + 0.05)
    return m.translate([0, -CY, 0])

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
    os.makedirs(out, exist_ok=True)
    m = make_cpu(); tm = B.to_trimesh(m); ext = tm.extents; ok = True
    def check(name, cond, detail=""):
        global ok
        ok &= bool(cond); print(f"[{'PASS' if cond else 'FAIL'}] {name} {detail}")
    check("watertight, single body", tm.is_watertight and tm.is_winding_consistent and len(m.decompose()) == 1, f"{len(tm.faces)} tris, {tm.volume / 1000:.2f} cm3")
    check("outline equals the substrate", abs(ext[0] - L) < 1e-6 and abs(ext[1] - W) < 1e-6, f"{ext[0]:.2f} x {ext[1]:.2f} mm")
    check("height = lands-to-top + land-side components", abs(ext[2] - (T + LSC)) < 1e-6, f"{ext[2]:.3f} mm")
    # the box holds the CPU upright: its long edge is the box's z, its short edge the box's x
    check("inside the worst-case envelope used for the box checks", L <= B.CPU_L and W <= B.CPU_W and T <= B.CPU_T_MAX
          and B.CAP_Z[0] <= L / 2 - 9.5 - 0.8 and L / 2 + 9.5 + 0.8 <= B.CAP_Z[1] and 6 + 0.45 <= B.CAP_HALF_X)
    tm.export(os.path.join(out, "lga3647_cpu_model.stl"))
    sys.exit(0 if ok else 1)
