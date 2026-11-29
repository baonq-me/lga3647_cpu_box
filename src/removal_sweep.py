"""Single-CPU removal: can one CPU be lifted out, with any tilt it may take on the way, while the other 11 stay seated?
For a slot, the CPU is lifted in 1 mm steps; at each height it is tilted about its bottom edge in 0.25 deg steps (and
pushed to either end of the slot), and the overlap volume with the base and with the seated neighbours is computed.
Reported per height: the range of tilt angles that touch nothing.  Writes docs/data/removal_sweep.json and
docs/images/removal_sweep.png.     usage: removal_sweep.py [plot]
"plot" redraws the picture from docs/data/removal_sweep.json without recomputing the sweep."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_lga3647_box as B
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLOT_ONLY = sys.argv[1:] == ["plot"]
base = None if PLOT_ONLY else B.make_base()
def tilted(k, side, dz, ang, dx):
    c = B.cpu(k, side, dz, dx=dx) if dx else B.cpu(k, side, dz)
    yp = B.Y0 + B.PITCH * (k - 1) + B.GAP / 2; zp = B.ZF + dz
    return c.translate([0, -yp, -zp]).rotate([ang, 0, 0]).translate([0, yp, zp])
ANG = np.arange(-8, 8.01, 0.25); DZ = np.arange(0, B.H_PLATE + 7, 1.0); slop = (B.SLOT_L - B.CPU_X) / 2 - 0.02
out = dict(angles_deg=ANG.tolist(), lift_mm=DZ.tolist(), slots={}, tolerance_mm3=1e-6)
for k in (() if PLOT_ONLY else (1, B.N // 2, B.N)):
    for side in (False, True):
        nb = [B.cpu(j, s) for j in (k - 1, k + 1) if 1 <= j <= B.N for s in (side,)]
        free = np.zeros((len(DZ), len(ANG)), bool); nb_hit = 0.0
        for i, dz in enumerate(DZ):
            for j, a in enumerate(ANG):
                v = 0.0
                for dx in (0.0, -slop, slop):
                    c = tilted(k, side, dz, a, dx); v = max(v, (base ^ c).volume())
                    if v > 1e-6: break
                    vn = max((n ^ c).volume() for n in nb); nb_hit = max(nb_hit, vn); v = max(v, vn)
                free[i, j] = v <= 1e-6
        lo = [float(ANG[r].min()) if r.any() else None for r in free]; hi = [float(ANG[r].max()) if r.any() else None for r in free]
        width = [h - l if l is not None else 0.0 for l, h in zip(lo, hi)]
        contiguous = all(r.any() for r in free) and all((free[i] & free[i + 1]).any() for i in range(len(DZ) - 1))
        out["slots"][f"slot{k}_{'flipped' if side else 'normal'}"] = dict(free_angle_min=lo, free_angle_max=hi, narrowest_window_deg=float(min(width)), at_lift_mm=float(DZ[int(np.argmin(width))]),
            straight_lift_clear=bool(free[:, list(ANG).index(0.0)].all()), path_exists=bool(contiguous), window_seated_deg=[lo[0], hi[0]], window_at_30mm_deg=[lo[30], hi[30]], window_at_half_height_deg=[lo[len(DZ) // 2], hi[len(DZ) // 2]],
            max_overlap_with_neighbour_inside_base_free_poses_mm3=float(nb_hit), free=free.astype(int).tolist())
        print(k, side, "straight lift clear:", free[:, list(ANG).index(0.0)].all(), "| path exists:", contiguous, "| narrowest tilt window", min(width), "deg at lift", DZ[int(np.argmin(width))], "| seated window", lo[0], hi[0], flush=True)
out["grip"] = dict(cpu_height_mm=B.CPU_Z, side_wall_height_above_floor_mm=B.H_SIDE, cpu_end_exposed_above_side_wall_mm=round(B.CPU_Z - B.H_SIDE, 2),
                   cpu_top_below_divider_top_mm=round(B.H_PLATE - B.CPU_Z, 2), pitch_mm=B.PITCH, free_gap_between_neighbouring_cpus_mm=round(B.PITCH - B.CPU_T_MAX, 2),
                   end_play_in_slot_mm=round(B.SLOT_L - B.CPU_X, 2))
if PLOT_ONLY: out = json.load(open(os.path.join(ROOT, "docs", "data", "removal_sweep.json"))); ANG = np.array(out["angles_deg"]); DZ = np.array(out["lift_mm"])
else: json.dump(out, open(os.path.join(ROOT, "docs", "data", "removal_sweep.json"), "w"))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
fig, ax = plt.subplots(1, len(out["slots"]), figsize=(15, 4.6), sharey=True)
for a, (name, s) in zip(ax, out["slots"].items()):
    a.imshow(np.array(s["free"]), origin="lower", aspect="auto", extent=[ANG[0] - .125, ANG[-1] + .125, DZ[0] - .5, DZ[-1] + .5], cmap="Greens", vmin=0, vmax=1.4)
    a.axvline(0, color="k", lw=0.6); a.set_title(name.replace("_", ", "), fontsize=10); a.set_xlabel("tilt about the bottom edge (deg)")
ax[0].set_ylabel("lift above the slot floor (mm)")
fig.suptitle("Single-CPU removal: tilt angles that touch neither the base nor the seated neighbours", fontsize=11)
cm = plt.get_cmap("Greens")
fig.legend(handles=[Patch(color=cm(1 / 1.4), label="no contact (free)"), Patch(color=cm(0.0), ec="#bbbbbb", label="touches the base or a neighbour"), Line2D([], [], color="k", lw=0.6, label="no tilt (0°)")],
           loc="upper center", bbox_to_anchor=(0.5, 0.94), ncol=3, frameon=False, fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.88))
fig.savefig(os.path.join(ROOT, "docs", "images", "removal_sweep.png"), dpi=130)
