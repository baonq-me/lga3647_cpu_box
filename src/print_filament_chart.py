"""Filament per design (base + lid, Bambu Studio slicer output) from docs/data/thinner_walls_comparison.json (2026-11-28 designs)
docs/data/safety_factor_15_comparison.json (2026-11-29 designs) and docs/data/safety_factor_3_to_5_comparison.json (2026-12-01 designs, load-tested ones)
-> docs/images/print_filament.png.   usage: print_filament_chart.py
Stacked horizontal bars, one per design that was sliced for the load test; the current design in bold."""
import os, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = json.load(open(os.path.join(ROOT, "docs", "data", "thinner_walls_comparison.json")))["variants"]
for f in ("safety_factor_15_comparison.json", "safety_factor_3_to_5_comparison.json"):
    V.update({k: v for k, v in json.load(open(os.path.join(ROOT, "docs", "data", f)))["variants"].items() if k != "before"})
CURRENT = "d10"
BLUE, ORANGE, TEXT, TEXT2, GRID, SURFACE = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#ffffff"
DESIGNS = [("current", "All 3.0 mm walls (until 2026-11-28)"), ("final", "Side 1.8, end 3.0 (until 2026-11-29)"), ("B1", "B1: side 1.2, end 2.4"),
           ("B2", "B2: + dividers 1.2 (fails lever)"), ("B3", "B3: + lid walls 1.2 (fails lever)"), ("B2d14", "B2d14: B2, dividers 1.4 (until 2026-12-01)"), ("B3d14", "B3d14: B3, dividers 1.4 (not adopted)"),
           ("d13", "d13: floor 1.0, end 2.4, div. 1.3 (G-code pockets)"), ("d12", "d12: floor 1.0, end 2.25, div. 1.2 (G-code pockets)"), ("d11", "d11: floor 1.0, end 2.25, div. 1.1 (fails lever)"),
           ("d10", "Current d10: floor 1.0, end 2.25, div. 1.0")]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT})
fig, ax = plt.subplots(figsize=(10, 6.4), dpi=150); fig.patch.set_facecolor(SURFACE); ax.set_facecolor(SURFACE)
n = len(DESIGNS)
for i, (k, _) in enumerate(DESIGNS):
    y = n - 1 - i; f = V[k]["filament"]
    ax.barh(y, f["base_g"], height=0.6, color=BLUE, edgecolor=SURFACE, lw=2, zorder=3)
    ax.barh(y, f["lid_g"], left=f["base_g"], height=0.6, color=ORANGE, edgecolor=SURFACE, lw=2, zorder=3)
    ax.text(f["base_g"] / 2, y, f"{f['base_g']:.1f} g", ha="center", va="center", fontsize=9, color=SURFACE, zorder=4)
    ax.text(f["base_g"] + f["lid_g"] / 2, y, f"{f['lid_g']:.1f} g", ha="center", va="center", fontsize=9, color=SURFACE, zorder=4)
    tail = f"{f['total_g']:.0f} g" + (f"  (−{V['current']['filament']['total_g'] - f['total_g']:.0f} g)" if k != "current" else "")
    ax.text(f["total_g"] + 4, y, tail, va="center", fontsize=9.5, color=TEXT, zorder=4)
ax.set_xlim(0, 330); ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g} g"))
ax.set_yticks(range(n)); ax.set_yticklabels([nm for _, nm in DESIGNS][::-1])
for t, (k, _) in zip(ax.get_yticklabels(), DESIGNS[::-1]): t.set_fontweight("bold" if k == CURRENT else "normal")
ax.grid(axis="x", color=GRID, lw=0.8, zorder=0); ax.tick_params(length=0, colors=TEXT2); ax.tick_params(axis="y", colors=TEXT)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color(GRID); ax.set_ylim(-0.6, n - 0.4)
ax.legend(handles=[Patch(color=BLUE, label="Base"), Patch(color=ORANGE, label="Lid")], loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, handlelength=1.2)
fig.suptitle("PETG filament per design, Bambu Lab X2D (floor 2.0 mm from the second to B3d14, 1.0 mm from d13)", x=0.01, ha="left", y=0.99, fontsize=11.5, fontweight="bold")
fig.text(0.01, 0.01, "Savings against the all-3.0 mm box. Slicer: 4 walls, 5 + 5 solid layers, 15% gyroid, 0.20 mm layers. Data: docs/data/*_comparison.json", fontsize=8.5, color=TEXT2)
fig.tight_layout(rect=(0, 0.03, 1, 0.97))
out = os.path.join(ROOT, "docs", "images", "print_filament.png"); fig.savefig(out, facecolor=SURFACE); print(out)
