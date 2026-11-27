"""Tilt at which the box tips over, from the footprint and the centre of gravity.   usage: tip_over_angle.py [BASE_G LID_G]
Parts are taken as uniform solids of the given printed mass (defaults: the slicer's figures for the baseline settings),
each CPU as 112 g at the middle of its slot.  Writes docs/data/tip_over.json."""
import os, sys, json, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import make_lga3647_box as B
base_g, lid_g = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (186.26, 89.70)
base, lid = B.to_trimesh(B.make_base()), B.to_trimesh(B.make_lid())
cpu_z = B.ZF + B.CPU_L / 2; out = {}
for name, parts in (("closed, 12 CPUs", [(base_g, base.center_mass[2]), (lid_g, lid.center_mass[2]), (12 * 112.0, cpu_z)]), ("closed, empty", [(base_g, base.center_mass[2]), (lid_g, lid.center_mass[2])]),
                    ("base only, 12 CPUs", [(base_g, base.center_mass[2]), (12 * 112.0, cpu_z)]), ("base only, empty", [(base_g, base.center_mass[2])]),
                    ("base only, one CPU in an end slot", [(base_g, base.center_mass[2]), (112.0, cpu_z)])):
    m = sum(a for a, _ in parts); z = sum(a * b for a, b in parts) / m
    y_off = 112.0 * (B.Y0 + B.GAP / 2) / m if "one CPU" in name else 0.0
    out[name] = dict(mass_g=round(m, 1), centre_of_gravity_height_mm=round(z, 1), tips_over_a_long_edge_at_deg=round(math.degrees(math.atan((B.OUT_X / 2) / z)), 1),
                     tips_over_a_short_edge_at_deg=round(math.degrees(math.atan((B.OUT_Y / 2 - abs(y_off)) / z)), 1))
    print(name, out[name])
out["note"] = f"Footprint {B.OUT_X:.1f} x {B.OUT_Y:.1f} mm (the plinth). Uniform-solid centroids of base and lid; printed parts have sparse infill in the floor and lid top, which shifts these by a few millimetres at most."
json.dump(out, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "data", "tip_over.json"), "w"), indent=1)
