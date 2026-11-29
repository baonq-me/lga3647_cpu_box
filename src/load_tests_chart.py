"""Charts of the as-printed load tests of the base, from docs/data/safety_factor_15_comparison.json -> docs/images/load_tests.png.
usage: load_tests_chart.py
Three panels, each with its own axis: (1) carrying cases of the current box, safety factor 1-2 mm from the peak (both meshes)
and at the peak, log scale, with the 15x pass rule; (2) levering cases of the current box, force at which a strength limit is
reached, with the 5 N pass rule and the weight of one CPU; (3) every design of the 2026-11-29 comparison, lowest carrying safety factor,
lowest levering limit and filament."""
import os, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
from matplotlib.patches import Patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "docs", "data", "safety_factor_15_comparison.json"))); V = D["variants"]; F = V["B2d14"]
BLUE, ORANGE, TEXT, TEXT2, GRID, SURFACE, MARK = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#ffffff", "#dc3c3d"
TARGET, CPU_N, LEVER_RULE = 15.0, 1.1, 5.0
CARRY = [("LC1_base_on_table", "LC1 on a table"), ("LC2_base_carried_by_ends", "LC2 bridged at both ends"), ("LC3_base_held_one_end", "LC3 held by one end"),
         ("LC4_base_on_end_cpus_on_rails", "LC4 standing on its end"), ("LC4b_base_on_long_side", "LC4b lying on its long side")]
LEVER = [("LC7_base_divider_lever_10N", "LC7 divider levered"), ("LC8_base_rail_segment_10N", "LC8 one rail segment")]
DESIGNS = [("before", "Before: 1.8 / 3.0 / 1.6 / 2.4 mm"), ("B1", "B1: 1.2 / 2.4 / 1.6 / 1.8"), ("B2", "B2: 1.2 / 2.4 / 1.2 / 1.8"), ("B3", "B3: 1.2 / 2.4 / 1.2 / 1.2"), ("B2d14", "Current: 1.2 / 2.4 / 1.4 / 1.8"), ("B3d14", "B3d14: 1.2 / 2.4 / 1.4 / 1.2 (not adopted)")]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT})

def style(ax):
    ax.set_facecolor(SURFACE); ax.grid(axis="x", color=GRID, lw=0.8, zorder=0); ax.tick_params(length=0, colors=TEXT2); ax.tick_params(axis="y", colors=TEXT)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)

def fmt(x): return f"{x:,.0f}×" if x >= 100 else (f"{x:.1f}×" if x >= 10 else f"{x:.2f}×")

fig = plt.figure(figsize=(11, 9.6), dpi=150); fig.patch.set_facecolor(SURFACE)
gs = fig.add_gridspec(3, 1, height_ratios=[5, 2.4, 5], hspace=0.55)

# 1: carrying cases, current box
ax = fig.add_subplot(gs[0]); style(ax); n = len(CARRY); h = 0.36
for i, (c, name) in enumerate(CARRY):
    y = n - 1 - i; r = F["cases"][c]; peak = min(m["sf_corner"] for m in r["meshes"].values())
    for val, col, off, lab in ((r["sf_agreed_min"], BLUE, +1, "agreed"), (peak, ORANGE, -1, "peak")):
        yy = y + off * (h / 2 + 0.015)
        ax.barh(yy, val - 1, left=1, height=h, color=col, edgecolor=SURFACE, lw=1, zorder=3)
        ax.text(val * 1.08, yy, fmt(val), va="center", fontsize=9, color=TEXT, zorder=4)
ax.axvline(TARGET, color=MARK, lw=1.4, ls=(0, (4, 3)), zorder=2); ax.text(TARGET * 1.04, n - 0.45, f"pass ≥ {TARGET:.0f}×", color=MARK, fontsize=9, va="bottom")
ax.set_xscale("log"); ax.set_xlim(1, 200000); ax.xaxis.set_major_locator(FixedLocator([1, 10, 30, 100, 1000, 10000, 100000])); ax.xaxis.set_minor_locator(NullLocator())
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}×")); ax.set_yticks(range(n)); ax.set_yticklabels([nm for _, nm in CARRY][::-1]); ax.set_ylim(-0.6, n - 0.2)
ax.set_title("Carrying 12 CPUs: safety factor of the current box (log scale, higher is stronger)", loc="left", fontsize=11, fontweight="bold", color=TEXT, pad=22)
ax.legend(handles=[Patch(color=BLUE, label="1–2 mm from the peak, lower of both meshes"), Patch(color=ORANGE, label="at the peak (sharp corner, mesh-dependent)")],
          loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=9, handlelength=1.2, borderaxespad=0.2)

# 2: levering cases, current box
ax = fig.add_subplot(gs[1]); style(ax); n = len(LEVER)
for i, (c, name) in enumerate(LEVER):
    y = n - 1 - i; r = F["cases"][c]
    for val, col, off in ((r["limit_force_N_agreed"], BLUE, +1), (r["limit_force_N_corner"], ORANGE, -1)):
        yy = y + off * (h / 2 + 0.015); ax.barh(yy, val, height=h, color=col, edgecolor=SURFACE, lw=1, zorder=3)
        ax.text(val + 0.15, yy, f"{val:.1f} N", va="center", fontsize=9, color=TEXT, zorder=4)
ax.axvline(LEVER_RULE, color=MARK, lw=1.4, ls=(0, (4, 3)), zorder=2); ax.text(LEVER_RULE + 0.12, n - 0.45, "pass ≥ 5 N", color=MARK, fontsize=9, va="bottom")
ax.axvline(CPU_N, color=TEXT2, lw=1.2, ls=(0, (2, 2)), zorder=2); ax.text(CPU_N + 0.12, n - 0.45, "one CPU, 1.1 N", color=TEXT2, fontsize=9, va="bottom")
ax.set_xlim(0, 13); ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g} N")); ax.set_yticks(range(n)); ax.set_yticklabels([nm for _, nm in LEVER][::-1]); ax.set_ylim(-0.6, n - 0.2)
ax.set_title("Levering a CPU against a divider: force at which a strength limit is reached (same colours)", loc="left", fontsize=11, fontweight="bold", color=TEXT, pad=8)

# 3: all designs tested
ax = fig.add_subplot(gs[2]); style(ax); n = len(DESIGNS); h2 = 0.6
for i, (k, name) in enumerate(DESIGNS):
    y = n - 1 - i; v = V[k]; sf = v["summary"]["carrying_sf_agreed_min"]; lev = min(v["summary"]["lever_LC7_limit_N"]["agreed"], v["summary"]["lever_LC8_limit_N"]["agreed"])
    ax.barh(y, sf, height=h2, color=BLUE if v["passes"] else "#9dc8f7", edgecolor=SURFACE, lw=1, zorder=3)
    ax.text(sf + 0.8, y, f"{sf:.1f}×   ·   lever {lev:.1f} N   ·   {v['filament']['total_g']:.0f} g" + ("" if v["passes"] else "   ·   fails: lever < 5 N"), va="center", fontsize=9, color=TEXT, zorder=4)
ax.axvline(TARGET, color=MARK, lw=1.4, ls=(0, (4, 3)), zorder=2); ax.text(TARGET + 0.6, n - 0.45, f"pass ≥ {TARGET:.0f}×", color=MARK, fontsize=9, va="bottom")
ax.set_xlim(0, 85); ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×")); ax.set_yticks(range(n)); ax.set_yticklabels([nm for _, nm in DESIGNS][::-1]); ax.set_ylim(-0.6, n - 0.3)
for t, (k, _) in zip(ax.get_yticklabels(), DESIGNS[::-1]): t.set_fontweight("bold" if k == "B2d14" else "normal")
ax.legend(handles=[Patch(color=BLUE, label="passes both rules"), Patch(color="#9dc8f7", label="fails a rule")], loc="lower right", frameon=False, fontsize=9.5, handlelength=1.2)
ax.set_title("2026-11-29 designs: lowest carrying factor, lower lever limit (side / end / dividers / lid, mm)", loc="left", fontsize=11, fontweight="bold", color=TEXT, pad=8)
fig.text(0.01, 0.005, "As printed: material from the sliced G-code (X2D, 4 walls, 5 + 5 solid layers, 15% gyroid). Data: docs/data/safety_factor_15_comparison.json",
         fontsize=8.5, color=TEXT2, ha="left", va="bottom")
fig.subplots_adjust(left=0.27, right=0.97, top=0.93, bottom=0.06)
out = os.path.join(ROOT, "docs", "images", "load_tests.png"); fig.savefig(out, facecolor=SURFACE); print(out)
