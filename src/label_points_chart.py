"""Bar chart of the 'Label points from the G-code' step on one CPU core per machine, from docs/data/label_points_benchmark.json
-> docs/images/label_points_benchmark.png.   usage: label_points_chart.py
One bar per machine (median of the rounds used), split into drawing the layers and looking the points up; label = median and range."""
import os, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "docs", "data", "label_points_benchmark.json")))
BLUE, ORANGE, TEXT, TEXT2, GRID, SURFACE = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#ffffff"
rows = sorted(D["rows"], key=lambda r: -r["label_points_s"]["median"])          # fastest at the top
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.edgecolor": GRID, "text.color": TEXT})
fig, ax = plt.subplots(figsize=(10.5, 1.0 * len(D["rows"]) + 1.0), dpi=150); fig.patch.set_facecolor(SURFACE); ax.set_facecolor(SURFACE)
top = max(r["label_points_s"]["range"][1] for r in rows)
for i, r in enumerate(rows):
    d, l = r["draw_layers_s"]["median"], r["look_up_points_s"]["median"]; tot = r["label_points_s"]
    ax.barh(i, d, height=0.56, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=3)
    ax.barh(i, l, left=d, height=0.56, color=ORANGE, edgecolor=SURFACE, linewidth=2, zorder=3)
    lo, hi = tot["range"]
    ax.text(d + l + top * 0.012, i, f"{tot['median']:.1f} s  (range {lo:.1f}–{hi:.1f} s, {r['rounds_used']} rounds)", va="center", ha="left", fontsize=9.5, color=TEXT, zorder=5)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r["machine"].replace(" (", "\n(").replace(", one", "\none").replace("V2, 4", "V2,\n4") for r in rows], color=TEXT)
ax.set_xlim(0, top * 1.55); ax.set_ylim(-0.6, len(rows) - 0.4)
ax.grid(axis="x", color=GRID, lw=0.8, zorder=0); ax.tick_params(length=0, colors=TEXT2); ax.tick_params(axis="y", colors=TEXT)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f} s"))
ax.legend(handles=[Patch(color=BLUE, label="draw the 392 layers (PIL + SciPy)"), Patch(color=ORANGE, label="look up the 30.3 million points")],
          loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2, frameon=False, fontsize=10, handlelength=1.2)
fig.suptitle("Label points from the G-code: one CPU core per machine (shorter is faster)", x=0.01, ha="left", y=0.99, fontsize=12.5, fontweight="bold", color=TEXT)
fig.text(0.01, 0.01, "Bars: median of the rounds used; same script, Python 3.12 and packages everywhere; same labels on every machine. Data: docs/data/label_points_benchmark.json",
         fontsize=8.3, color=TEXT2, ha="left", va="bottom")
H = fig.get_figheight(); fig.subplots_adjust(left=0.25, right=0.99, top=1 - 0.8 / H, bottom=0.6 / H)   # fixed margins in inches
out = os.path.join(ROOT, "docs", "images", "label_points_benchmark.png"); fig.savefig(out, facecolor=SURFACE); print(out)
