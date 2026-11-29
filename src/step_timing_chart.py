"""Timeline of one as-printed load case on the RTX 4090, step by step, with the default cuDSS solver, from docs/data/step_timing_lc2_fine_rtx4090_cudss.json
-> docs/images/step_timing_rtx4090.png.   usage: step_timing_chart.py
Top: one row per step at its start time, coloured by where it runs (CPU, GPU, copy to the GPU), duration written at the end.
Bottom: GPU utilization during the run (nvidia-smi every 0.5 s), same time axis."""
import os, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = "step_timing_lc2_fine_rtx4090_cudss.json"
D = json.load(open(os.path.join(ROOT, "docs", "data", DATA)))
BLUE, ORANGE, GREY, TEXT, TEXT2, GRID, SURFACE = "#257de0", "#f47230", "#8a8f98", "#191919", "#666666", "#e6e6e6", "#ffffff"
COL = {"GPU": BLUE, "CPU": ORANGE, "copy": GREY}
steps = D["steps"]; total = D["total_s"]; n = len(steps)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.edgecolor": GRID, "text.color": TEXT})
fig, (ax, au) = plt.subplots(2, 1, figsize=(11, 7.4), dpi=150, sharex=True, gridspec_kw=dict(height_ratios=[4.2, 1], hspace=0.08))
fig.patch.set_facecolor(SURFACE)
for a in (ax, au):
    a.set_facecolor(SURFACE); a.grid(axis="x", color=GRID, lw=0.8, zorder=0); a.tick_params(length=0, colors=TEXT2)
    for s in ("top", "right", "left"): a.spines[s].set_visible(False)
for i, s in enumerate(steps):
    y = n - 1 - i; w = max(s["end"] - s["start"], 0.6)            # tiny steps stay visible
    ax.barh(y, w, left=s["start"], height=0.62, color=COL[s["device"]], edgecolor=SURFACE, linewidth=1.0, zorder=3)
    share = 100 * s["seconds"] / total
    txt = f"{s['seconds']:.1f} s" + (f"  ({share:.0f}%)" if share >= 2 else "")
    if s["seconds"] > 0.5 * total:                                 # the long solve: label inside the bar
        ax.text(s["start"] + 6, y, txt, va="center", ha="left", fontsize=9.5, color="white", fontweight="bold", zorder=5)
    elif s["start"] > 0.8 * total:                                 # short steps at the very end: label to the left
        ax.text(s["start"] - 3, y, txt, va="center", ha="right", fontsize=9.5, color=TEXT, zorder=5)
    else:
        ax.text(s["start"] + w + 3, y, txt, va="center", ha="left", fontsize=9.5, color=TEXT, zorder=5)
ax.set_yticks(range(n)); ax.set_yticklabels([s["step"] for s in steps][::-1], color=TEXT)
ax.set_ylim(-0.6, n - 0.4); ax.set_xlim(0, total * 1.02)
ax.legend(handles=[Patch(color=ORANGE, label="CPU"), Patch(color=BLUE, label="GPU"), Patch(color=GREY, label="copy to the GPU")],
          loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=3, frameon=False, fontsize=10, handlelength=1.2)
t = [p[0] for p in D["gpu_trace"]]; u = [p[1] for p in D["gpu_trace"]]
au.fill_between(t, u, color=BLUE, alpha=0.18, lw=0, zorder=2); au.plot(t, u, color=BLUE, lw=1.4, zorder=3)
au.set_ylim(0, 105); au.set_yticks([0, 50, 100]); au.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
au.set_ylabel("GPU use", color=TEXT2); au.set_xlabel("seconds from the start of the script", color=TEXT2)
au.xaxis.set_major_locator(plt.MultipleLocator(50))
wall = D["wall_clock"].split(":"); mins, secs = int(wall[0]), round(float(wall[1]))
fig.suptitle(f"One load case end to end on one RTX 4090: {mins} min {secs} s", x=0.01, ha="left", y=0.995, fontsize=12.5, fontweight="bold", color=TEXT)
cw = D["compared_with"]["wall_clock"].split(":"); cmp_txt = f"{int(cw[0])} min {round(float(cw[1]))} s"
fig.text(0.01, 0.962, f"LC2 (base bridged at both short ends), as printed, fine mesh: {D['tets']:,} elements, {D['free_dofs'] / 1e6:.2f} million unknowns; cuDSS direct solve (the default).\n"
         f"Steps {total:.1f} s + Python start-up and exit {D['python_startup_and_exit_s']:.1f} s; material labelled from the G-code (no cache). With conjugate gradients: {cmp_txt}.", fontsize=9.3, color=TEXT2, ha="left", va="top", linespacing=1.4)
fig.text(0.01, 0.005, f"Data: docs/data/{DATA} (raw log in docs/data/solver_logs/step_timing/)", fontsize=8.5, color=TEXT2, ha="left", va="bottom")
fig.subplots_adjust(left=0.30, right=0.985, top=0.865, bottom=0.08)
out = os.path.join(ROOT, "docs", "images", "step_timing_rtx4090.png"); fig.savefig(out, facecolor=SURFACE); print(out)
