"""Bar chart of the time to copy the assembled matrix back to host memory, per GPU, from the rows of
docs/data/solver_benchmark.json that carry copy_back_s -> docs/images/copy_back_time.png.   usage: copy_back_chart.py
Horizontal bars, lid and base side by side, logarithmic time axis; each bar ends at the middle of its measured range
and carries the range as a label (same style as solver_benchmark_chart.py)."""
import os, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "docs", "data", "solver_benchmark.json")))
ROWS = [r for r in D["rows"] if "copy_back_s" in r]
ROWS.sort(key=lambda r: -(r["copy_back_s"]["lid"][0] + r["copy_back_s"]["lid"][1]))   # slowest on top
BLUE, ORANGE, TEXT, TEXT2, GRID, SURFACE = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#ffffff"

def label(rg):
    return f"{rg[0]:.1f} s" if rg[0] == rg[1] else f"{rg[0]:.1f}–{rg[1]:.1f} s"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.edgecolor": GRID, "text.color": TEXT})
n = len(ROWS)
fig, ax = plt.subplots(figsize=(10.5, 0.42 * n + 2.1), dpi=150); fig.patch.set_facecolor(SURFACE); ax.set_facecolor(SURFACE)
h, gap, X0 = 0.36, 0.03, 0.05
for i, r in enumerate(ROWS):
    y = n - 1 - i
    for key, col, off in (("lid", BLUE, +1), ("base", ORANGE, -1)):
        rg = r["copy_back_s"][key]; yy = y + off * (h / 2 + gap / 2); mid = (rg[0] + rg[1]) / 2
        ax.barh(yy, mid - X0, left=X0, height=h, color=col, edgecolor=SURFACE, linewidth=1.0, zorder=3)
        if rg[0] != rg[1]: ax.plot([rg[0], rg[1]], [yy, yy], color=TEXT, lw=1.2, zorder=4, solid_capstyle="butt")
        ax.text(rg[1] * 1.08, yy, label(rg), va="center", ha="left", fontsize=9.5, color=TEXT, zorder=5)
ax.set_xscale("log"); ax.set_xlim(X0, 80)
ax.xaxis.set_major_locator(FixedLocator([0.1, 0.2, 0.5, 1, 2, 5, 10, 20])); ax.xaxis.set_minor_locator(NullLocator())
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g} s"))
ax.set_yticks(range(n)); ax.set_yticklabels([r["machine"] for r in ROWS][::-1], color=TEXT)
ax.grid(axis="x", color=GRID, lw=0.8, zorder=0); ax.tick_params(axis="both", length=0, colors=TEXT2); ax.tick_params(axis="y", colors=TEXT)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.set_ylim(-0.6, n - 0.4)
ax.legend(handles=[Patch(color=BLUE, label="Lid matrix"), Patch(color=ORANGE, label="Base matrix"), Line2D([], [], color="#191919", lw=1.4, label="range of the runs")],
          loc="lower left", bbox_to_anchor=(0.0, 0.995), ncol=3, frameon=False, fontsize=10, handlelength=1.2)
fig.suptitle("Copying the assembled matrix back to host memory (log scale, shorter is faster)", x=0.01, ha="left", y=0.995, fontsize=12.5, fontweight="bold", color=TEXT)
fig.text(0.01, 0.005, "GPUs added on 2026-11-28, three runs per mesh. Bars end at the middle of the range; black lines show the range. Data: docs/data/solver_benchmark.json",
         fontsize=8.5, color=TEXT2, ha="left", va="bottom")
fig.tight_layout(rect=(0, 0.03, 1, 0.975))
out = os.path.join(ROOT, "docs", "images", "copy_back_time.png"); fig.savefig(out, facecolor=SURFACE); print(out)
