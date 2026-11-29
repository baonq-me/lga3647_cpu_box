"""Bar chart of the solver benchmark (stiffness-matrix assembly time per machine) from docs/data/solver_benchmark.json
-> docs/images/solver_benchmark.png.   usage: solver_benchmark_chart.py
Horizontal bars, lid and base side by side, logarithmic time axis (the times span more than two decades); each bar
ends at the middle of its measured range and carries the range as a label."""
import os, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "docs", "data", "solver_benchmark.json")))
ROWS = D["rows"]
BLUE, ORANGE, TEXT, TEXT2, GRID, SURFACE = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#ffffff"   # validated pair (categorical slots 1, 2)
SHORT = {"cpu": "CPU, scikit-fem", "apple_gpu": "Apple GPU, MLX", "nvidia_gpu": "NVIDIA GPU, CuPy"}

def name(r):
    m = r["machine"].replace("1 × ", "").replace(" (12 GB laptop GPU)", "").replace(" (10-core GPU, MLX, float32)", "")
    m = m.replace(" (2 × Xeon Gold 6230)", ": 2 × Xeon Gold 6230").replace(" (Threadripper PRO 5965WX)", ": Threadripper PRO 5965WX").replace(" (Arm Neoverse-N1, 64-core machine)", ": Arm Neoverse-N1")
    return m

def label(rg):   # same style as the README table: whole seconds from 10 s up, else one decimal; both ends of a range alike
    whole = all(v >= 10 and v == int(v) for v in rg); f = (lambda v: f"{v:.0f}") if whole else (lambda v: f"{v:.1f}")
    return f"{f(rg[0])} s" if rg[0] == rg[1] else f"{f(rg[0])}–{f(rg[1])} s"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.edgecolor": GRID, "text.color": TEXT})
fig, ax = plt.subplots(figsize=(10.5, max(5.9, 0.42 * len(ROWS) + 2.1)), dpi=150); fig.patch.set_facecolor(SURFACE); ax.set_facecolor(SURFACE)
n = len(ROWS); h = 0.36; gap = 0.03; X0 = 0.5   # axis start: the fastest card is below 1 s
for i, r in enumerate(ROWS):
    y = n - 1 - i
    for k, (key, col, off) in enumerate((("lid_s", BLUE, +1), ("base_s", ORANGE, -1))):
        rg = r[key]; yy = y + off * (h / 2 + gap / 2)
        if rg is None:                                   # not measured (e.g. did not fit in GPU memory): label, no bar
            ax.text(X0 * 1.06, yy, r.get(key.replace("_s", "_note"), "not measured"), va="center", ha="left", fontsize=9.5, color=TEXT2, style="italic", zorder=5)
            continue
        mid = (rg[0] + rg[1]) / 2
        ax.barh(yy, mid - X0, left=X0, height=h, color=col, edgecolor=SURFACE, linewidth=1.0, zorder=3)
        if rg[0] != rg[1]: ax.plot([rg[0], rg[1]], [yy, yy], color=TEXT, lw=1.2, zorder=4, solid_capstyle="butt")
        ax.text(rg[1] * 1.06, yy, label(rg), va="center", ha="left", fontsize=9.5, color=TEXT, zorder=5)
ax.set_xscale("log"); ax.set_xlim(X0, 2500)
ax.xaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500])); ax.xaxis.set_minor_locator(NullLocator())
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g} s"))
ax.set_yticks(range(n)); ax.set_yticklabels([name(r) for r in ROWS][::-1], color=TEXT)
for t, r in zip(ax.get_yticklabels(), ROWS[::-1]): t.set_fontweight("bold" if r["kind"] != "cpu" else "normal")
ax.grid(axis="x", color=GRID, lw=0.8, zorder=0); ax.tick_params(axis="both", length=0, colors=TEXT2); ax.tick_params(axis="y", colors=TEXT)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.set_ylim(-0.6, n - 0.4)
# separators between the CPU, Apple GPU and NVIDIA GPU groups
kinds = [r["kind"] for r in ROWS]
for i in range(1, n):
    if kinds[i] != kinds[i - 1]: ax.axhline(n - 1 - i + 0.5, color=GRID, lw=1.0, zorder=1)
starts = {}
for i, k in enumerate(kinds): starts.setdefault(k, []).append(n - 1 - i)
for k, ys in starts.items(): ax.text(2400, max(ys) + 0.38, SHORT[k], ha="right", va="top", fontsize=9, color=TEXT2, style="italic")
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
ax.legend(handles=[Patch(color=BLUE, label="Lid, 3.4 million unknowns"), Patch(color=ORANGE, label="Base, 2.7 million unknowns"), Line2D([], [], color="#191919", lw=1.4, label="measured range")],
          loc="lower left", bbox_to_anchor=(0.0, 0.995), ncol=3, frameon=False, fontsize=10, handlelength=1.2)
fig.suptitle("Stiffness-matrix assembly time (log scale, shorter is faster)", x=0.01, ha="left", y=0.995, fontsize=12.5, fontweight="bold", color=TEXT)
fig.text(0.01, 0.005, "Same two meshes on every machine. Bars end at the middle of the measured range; black lines show the range. Data: docs/data/solver_benchmark.json",
         fontsize=8.5, color=TEXT2, ha="left", va="bottom")
fig.tight_layout(rect=(0, 0.03, 1, 0.965))
out = os.path.join(ROOT, "docs", "images", "solver_benchmark.png"); fig.savefig(out, facecolor=SURFACE); print(out)
