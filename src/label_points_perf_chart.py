"""CPU counters of the G-code labelling step on AWS Graviton4, per phase, from the raw perf output
docs/data/solver_logs/label_points/perf_graviton4.txt -> docs/data/label_points_perf_graviton4.json + docs/images/label_points_perf_graviton4.png.
usage: label_points_perf_chart.py
The raw file holds 3 modes (setup, draw, full; see label_points_perf.py) x 6 event pairs, each pair counted with the cycle counter
(the core has 2 general counters, so every event is counted 100% of the time).  Phase counters: draw layers = draw - setup,
look up points = full - draw, labelling step = full - setup.  Ratios use the cycles of the run that counted the event."""
import os, json, statistics as st
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "docs", "data", "solver_logs", "label_points", "perf_graviton4.txt")
PAIRS = [("inst_retired", "br_mis_pred_retired"), ("stall_frontend", "stall_backend"), ("l1d_cache", "l1d_cache_refill"),
         ("l2d_cache", "l2d_cache_refill"), ("ll_cache_rd", "ll_cache_miss_rd"), ("br_retired", "dtlb_walk")]
runs, cur, script = {}, None, {}
for line in open(RAW):
    line = line.strip()
    if line.startswith("## "): mode, i = line[3:].split(); cur = (mode, int(i)); runs[cur] = {}; continue
    if not line or line.startswith("#") or cur is None: continue
    if line.startswith("{"): script[cur] = json.loads(line); continue
    f = line.split(",")
    if len(f) >= 5: runs[cur][f[2]] = (float(f[0]), float(f[4]))          # value, percent of time counted
assert all(p == 100.0 for r in runs.values() for _, p in r.values()), "an event was multiplexed"
def val(mode, i, e): return runs[(mode, i)][e][0] if mode else 0.0
PHASES = {"setup": ("setup", None), "draw layers": ("draw", "setup"), "look up points": ("full", "draw"), "labelling step": ("full", "setup")}
out = {}
for name, (a, b) in PHASES.items():
    d = lambda i, e: val(a, i, e) - val(b, i, e)
    ev = {e: (d(i, e), d(i, "cpu-cycles")) for i, pr in enumerate(PAIRS) for e in pr}
    inst, cyc0 = ev["inst_retired"]
    secs = st.median(d(i, "task-clock") for i in range(len(PAIRS))) / 1000
    def rate(e): v, c = ev[e]; return v / c
    out[name] = dict(seconds=round(secs, 2), cycles=round(cyc0), instructions=round(inst), ipc=round(inst / cyc0, 2), ghz=round(cyc0 / secs / 1e9, 2),
                     frontend_stall_pct=round(100 * rate("stall_frontend"), 1), backend_stall_pct=round(100 * rate("stall_backend"), 1),
                     branch_mispredict_pct=round(100 * ev["br_mis_pred_retired"][0] / ev["br_retired"][0], 2), branch_mpki=round(1000 * ev["br_mis_pred_retired"][0] / inst, 2),
                     l1d_miss_pct=round(100 * ev["l1d_cache_refill"][0] / ev["l1d_cache"][0], 2), l1d_mpki=round(1000 * ev["l1d_cache_refill"][0] / inst, 2),
                     l2_miss_pct=round(100 * ev["l2d_cache_refill"][0] / ev["l2d_cache"][0], 2), l2_mpki=round(1000 * ev["l2d_cache_refill"][0] / inst, 2),
                     dtlb_walks_pki=round(1000 * ev["dtlb_walk"][0] / inst, 3),
                     page_faults=round(st.median(d(i, "page-faults") for i in range(len(PAIRS)))))
D = dict(what="CPU counters of the G-code labelling step (as-printed base, fine mesh, 30.3 million points, 392 layers) on AWS Graviton4 (Neoverse-V2), "
              "one core (taskset -c 1), perf stat, 2026-11-29. Phases by subtraction of three runs (setup / setup + draw layers / setup + full labelling); "
              "every event counted 100% of the time. Last-level cache, L3 and bus events read 0 on this instance (not exposed), so L2 is the deepest level counted.",
         source="docs/data/solver_logs/label_points/perf_graviton4.txt", script="src/label_points_perf.py, src/label_points_perf.sh",
         phase_seconds_by_script=dict(draw=[script[("draw", i)]["phase_s"] for i in range(6)], full=[script[("full", i)]["phase_s"] for i in range(6)]),
         phases=out)
json.dump(D, open(os.path.join(ROOT, "docs", "data", "label_points_perf_graviton4.json"), "w"), indent=1)

BLUE, ORANGE, TEXT, TEXT2, GRID, SURFACE = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6", "#ffffff"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.edgecolor": GRID, "text.color": TEXT})
P = [("Instructions\nper cycle", "ipc", "{:.2f}"), ("Back-end stall,\n% of cycles", "backend_stall_pct", "{:.0f}%"),
     ("L1 data misses per\n1000 instructions", "l1d_mpki", "{:.1f}"), ("L2 misses per\n1000 instructions", "l2_mpki", "{:.1f}")]
ph = [("draw layers", BLUE), ("look up points", ORANGE)]
fig, axs = plt.subplots(1, 4, figsize=(11, 3.5), dpi=150); fig.patch.set_facecolor(SURFACE)
for ax, (title, key, fmt) in zip(axs, P):
    ax.set_facecolor(SURFACE); v = [out[n][key] for n, _ in ph]
    ax.bar([0, 1], v, width=0.62, color=[c for _, c in ph], edgecolor=SURFACE, linewidth=2, zorder=3)
    for x, y in zip([0, 1], v): ax.text(x, y * 1.02, fmt.format(y), ha="center", va="bottom", fontsize=10, color=TEXT, zorder=5)
    ax.set_title(title, fontsize=10, color=TEXT, loc="left"); ax.set_xticks([0, 1]); ax.set_xticklabels(["draw\nlayers", "look up\npoints"], color=TEXT, fontsize=9.5)
    ax.set_ylim(0, max(v) * 1.22); ax.grid(axis="y", color=GRID, lw=0.8, zorder=0); ax.tick_params(length=0, colors=TEXT2)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
dr, lu = out["draw layers"], out["look up points"]
fig.suptitle("G-code labelling on one AWS Graviton4 core: CPU counters per phase", x=0.01, ha="left", y=0.985, fontsize=12.5, fontweight="bold", color=TEXT)
fig.text(0.01, 0.885, f"draw layers {dr['seconds']:.1f} s, {dr['instructions'] / 1e9:.0f} billion instructions;  look up points {lu['seconds']:.1f} s, "
         f"{lu['instructions'] / 1e9:.0f} billion instructions;  {dr['ghz']:.2f} GHz", fontsize=9.3, color=TEXT2, ha="left")
fig.text(0.01, 0.01, "perf stat, every event counted 100% of the time; phases by subtraction of three runs. Data: docs/data/label_points_perf_graviton4.json",
         fontsize=8.3, color=TEXT2, ha="left", va="bottom")
fig.legend(handles=[Patch(color=c, label=n) for n, c in ph], loc="upper right", bbox_to_anchor=(0.99, 0.905), ncol=2, frameon=False, fontsize=9.5, handlelength=1.2)
fig.subplots_adjust(left=0.04, right=0.99, top=0.68, bottom=0.2, wspace=0.35)
img = os.path.join(ROOT, "docs", "images", "label_points_perf_graviton4.png"); fig.savefig(img, facecolor=SURFACE); print(img)
print(json.dumps(out, indent=1))
