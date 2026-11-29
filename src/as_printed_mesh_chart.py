"""Standard against finer mesh for the as-printed load test of the 3.0 mm base (2026-11-27)
-> docs/images/as_printed_mesh_comparison.png.     usage: as_printed_mesh_chart.py
Reads docs/data/as_printed_results.json, as_printed_checks.json and printed_petg_material.json.
Panel 1: safety factor per case on both meshes (log scale), with the plan's criterion of 3x.
Panels 2 and 3: LC7 / LC8 at 10 N, largest von Mises stress and tension across layers within 1 mm of the deciding
corner and 1 to 2 mm away, both meshes, with the yield and bond limits."""
import os, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
from matplotlib.patches import Patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DD = os.path.join(ROOT, "docs", "data")
L = lambda n: json.load(open(os.path.join(DD, n)))
R, CK, MAT = L("as_printed_results.json"), L("as_printed_checks.json"), L("printed_petg_material.json")
YIELD, BOND = MAT["strength"]["yield_along_beads"], MAT["strength"]["bond_across_layers_or_beads"]
B, F, NC = R["baseline"], R["baseline_fine"], CK["near_corner_stress"]["cases"]
BLUE, ORANGE, TEXT, TEXT2, GRID, SURFACE, MARK = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#ffffff", "#dc3c3d"
NAMES = [("LC3_base_held_one_end", "LC3 held by one end"), ("LC4_base_on_end_cpus_on_rails", "LC4 standing on its end"), ("LC4b_base_on_long_side", "LC4b lying on its long side"),
         ("LC7_base_divider_lever_10N", "LC7 divider levered, 10 N"), ("LC8_base_rail_segment_10N", "LC8 one rail segment, 10 N")]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT})

def sf(r): return min(YIELD / r["vm_solid_max_away"], BOND / max(r["szz_tension_solid_max_away"], 1e-12), BOND / max(r["across_bead_tension_max_away"], 1e-12))
def fx(v): return f"{v:,.0f}×" if v >= 100 else f"{v:.1f}×" if v >= 10 else f"{v:.2f}×"
def style(ax, axis="x"):
    ax.set_facecolor(SURFACE); ax.grid(axis=axis, color=GRID, lw=0.8, zorder=0); ax.tick_params(length=0, colors=TEXT2)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)

fig = plt.figure(figsize=(11, 8.6), dpi=150); fig.patch.set_facecolor(SURFACE)
gs = fig.add_gridspec(2, 2, height_ratios=[5, 4], hspace=0.42, wspace=0.28)

# 1: safety factor per case, both meshes
ax = fig.add_subplot(gs[0, :]); style(ax); cases = [(c, n) for c, n in NAMES if c in B and c in F]; n = len(cases); h = 0.36
for i, (c, name) in enumerate(cases):
    y = n - 1 - i
    for val, col, off in ((sf(B[c]), BLUE, +1), (sf(F[c]), ORANGE, -1)):
        yy = y + off * (h / 2 + 0.015)
        ax.barh(yy, val - 0.1, left=0.1, height=h, color=col, edgecolor=SURFACE, lw=1, zorder=3)
        ax.text(val * 1.08, yy, fx(val), va="center", fontsize=9, color=TEXT, zorder=4)
ax.axvline(3, color=MARK, lw=1.4, ls=(0, (4, 3)), zorder=2); ax.text(3 * 1.05, n - 0.45, "plan's criterion ≥ 3× (carrying cases)", color=MARK, fontsize=9, va="bottom")
ax.set_xscale("log"); ax.set_xlim(0.1, 1000); ax.xaxis.set_major_locator(FixedLocator([0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000])); ax.xaxis.set_minor_locator(NullLocator())
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×")); ax.set_yticks(range(n)); ax.set_yticklabels([nm for _, nm in cases][::-1], color=TEXT); ax.set_ylim(-0.6, n - 0.2)
ax.set_title("Safety factor at the peak, standard and finer mesh (log scale, higher is stronger)", loc="left", fontsize=11, fontweight="bold", pad=24)
ax.legend(handles=[Patch(color=BLUE, label=f"standard mesh, {B[cases[0][0]]['tets']:,} elements"), Patch(color=ORANGE, label=f"finer mesh, {F[cases[0][0]]['tets']:,} elements")],
          loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=9, handlelength=1.2, borderaxespad=0.2)

# 2, 3: near-corner values for LC7 and LC8
LEV = [("LC7_base_divider_lever_10N", "LC7"), ("LC8_base_rail_segment_10N", "LC8")]
for k, (key, title, limit, lname, top) in enumerate((("peak", "LC7 / LC8 at 10 N: von Mises stress (MPa)", YIELD, f"yield {YIELD:.0f}", 115),
                                                      ("layer_tension", "LC7 / LC8 at 10 N: tension across layers (MPa)", BOND, f"bond {BOND}", 30))):
    ax = fig.add_subplot(gs[1, k]); style(ax, "y"); w = 0.19
    for i, (c, lab) in enumerate(LEV):
        d = NC[c][key]
        for j, (zone, mesh, col, alpha) in enumerate((("within_1mm", "baseline", BLUE, 1), ("within_1mm", "baseline_fine", ORANGE, 1),
                                                      ("from_1_to_2mm", "baseline", BLUE, 0.45), ("from_1_to_2mm", "baseline_fine", ORANGE, 0.45))):
            x = i + (j - 1.5) * (w + 0.02) + (0.04 if j >= 2 else -0.04); v = d[mesh][zone]
            ax.bar(x, v, width=w, color=col, alpha=alpha, edgecolor=SURFACE, lw=1, zorder=3)
            ax.text(x, v + top * 0.015, f"{v:.2f}", ha="center", va="bottom", fontsize=7.5, color=TEXT, zorder=4)
    ax.axhline(limit, color=MARK, lw=1.4, ls=(0, (4, 3)), zorder=2); ax.text(1.98, limit, lname, color=MARK, fontsize=9, ha="right", va="center", bbox=dict(fc=SURFACE, ec="none", pad=1), zorder=5)
    ax.set_xticks(range(len(LEV))); ax.set_xticklabels([lab for _, lab in LEV], color=TEXT, fontsize=10)
    ax.set_ylim(0, top); ax.set_xlim(-0.5, 2.0); ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold", pad=8)
fig.legend(handles=[Patch(color=BLUE, label="standard, within 1 mm"), Patch(color=ORANGE, label="finer, within 1 mm"), Patch(color=BLUE, alpha=0.45, label="standard, 1–2 mm away"), Patch(color=ORANGE, alpha=0.45, label="finer, 1–2 mm away")],
           loc="lower center", ncol=4, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.0))
fig.text(0.01, 0.985, "As-printed base with 3.0 mm floor and walls (2026-11-27): corner peaks change with the mesh, values 1–2 mm away agree", fontsize=9.5, color=TEXT2, va="top")
fig.subplots_adjust(left=0.2, right=0.97, top=0.86, bottom=0.11)
out = os.path.join(ROOT, "docs", "images", "as_printed_mesh_comparison.png"); fig.savefig(out, facecolor=SURFACE); print(out)
