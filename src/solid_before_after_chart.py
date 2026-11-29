"""Solid-plastic safety factors before and after the reinforcement -> docs/images/solid_safety_factor_before_after.png.
usage: solid_before_after_chart.py
Left: the earlier layout (CPUs on a long edge), LC1-LC6, from docs/data/fea_results_before_after.json
('before' and 'final'), safety factor = min(39 / peak von Mises, 16.4 / tension across layers), away from the supports.
Right: the upright lid of 2026-11-28, LC5 and LC6, from docs/data/upright_lid_solid.json. Log scale.
Bars only, no value labels: the values are in the tables of docs/simulation.md."""
import os, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
from matplotlib.patches import Patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DD = os.path.join(ROOT, "docs", "data")
E = json.load(open(os.path.join(DD, "fea_results_before_after.json"))); U = json.load(open(os.path.join(DD, "upright_lid_solid.json")))
YIELD, BOND = 39.0, 16.4
BLUE, ORANGE, TEXT, TEXT2, GRID, SURFACE = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#ffffff"
EARLY = [("LC1_base_on_table", "LC1 base on a table"), ("LC2_base_carried_by_ends", "LC2 base bridged at both ends"), ("LC3_base_held_one_end", "LC3 base held by one end"),
         ("LC4_base_on_end_cpus_on_rails", "LC4 box standing on its end"), ("LC5_lid_stack_100N", "LC5 lid, 100 N on top"), ("LC6_lid_inverted_cpus", "LC6 lid, box upside-down")]
UPRIGHT = [("LC5_lid_stack_100N", "LC5 lid, 100 N on top"), ("LC6_lid_inverted_cpus", "LC6 lid, box upside-down")]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT})

def sf(r): return min(YIELD / r["vm_max_away_from_supports"], BOND / max(r["szz_tension_max_away"], 1e-12))
def style(ax):
    ax.set_facecolor(SURFACE); ax.grid(axis="x", color=GRID, lw=0.8, zorder=0); ax.tick_params(length=0, colors=TEXT2)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)

def panel(ax, rows, title, xmax, ticks):
    style(ax); n = len(rows); h = 0.36
    for i, (name, before, after) in enumerate(rows):
        y = n - 1 - i
        for val, col, off in ((before, BLUE, +1), (after, ORANGE, -1)):
            yy = y + off * (h / 2 + 0.015); ax.barh(yy, val - 1, left=1, height=h, color=col, edgecolor=SURFACE, lw=1, zorder=3)
    ax.set_xscale("log"); ax.set_xlim(1, xmax); ax.xaxis.set_major_locator(FixedLocator(ticks)); ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}×")); ax.set_yticks(range(n)); ax.set_yticklabels([r[0] for r in rows][::-1], color=TEXT); ax.set_ylim(-0.6, n - 0.4)
    ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold", pad=8)

fig = plt.figure(figsize=(11, 5.6), dpi=150); fig.patch.set_facecolor(SURFACE)
gs = fig.add_gridspec(2, 1, height_ratios=[6, 2.2], hspace=0.55)
panel(fig.add_subplot(gs[0]), [(n, sf(E["before"][c]), sf(E["final"][c])) for c, n in EARLY], "Earlier layout, CPUs on a long edge", 100000, [1, 10, 100, 1000, 10000, 100000])
panel(fig.add_subplot(gs[1]), [(n, U["cases"][c]["before"]["safety_factor"], U["cases"][c]["after"]["safety_factor"]) for c, n in UPRIGHT], "Upright lid of 2026-11-28", 100000, [1, 10, 100, 1000, 10000, 100000])
fig.legend(handles=[Patch(color=BLUE, label="before: no reinforcement, 3.0 mm lid top"), Patch(color=ORANGE, label="after: reinforced shape")],
           loc="upper left", bbox_to_anchor=(0.25, 0.925), ncol=2, frameon=False, fontsize=9, handlelength=1.2)
fig.text(0.01, 0.985, "Solid PETG, safety factor before and after the reinforcement (log scale, higher is stronger; values in the tables)", fontsize=11, fontweight="bold", va="top")
fig.subplots_adjust(left=0.25, right=0.94, top=0.82, bottom=0.07)
out = os.path.join(ROOT, "docs", "images", "solid_safety_factor_before_after.png"); fig.savefig(out, facecolor=SURFACE); print(out)
