"""Price/performance of the solver benchmark: lid-matrix assemblies per US dollar of GPU rental, from docs/data/solver_benchmark.json
-> docs/images/price_performance.png.   usage: price_performance_chart.py
Lid assemblies per $1 = 3600 / (middle of the measured lid time range in s × price in $/h).  Price: what the rented a cloud provider container
cost per hour ('paid'), or, for GPUs measured on own machines, the cheapest verified a cloud provider offer of the same GPU on 2026-11-28 ('list',
hatched).  Assembly step only: boot, setup and copy-back are not counted."""
import os, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "docs", "data", "solver_benchmark.json")))
BLUE, TEXT, TEXT2, GRID, SURFACE = "#257de0", "#191919", "#666666", "#e6e6e6", "#ffffff"
rows = [r for r in D["rows"] if r.get("usd_h")]
for r in rows: r["per_usd"] = 3600 / ((r["lid_s"][0] + r["lid_s"][1]) / 2 * r["usd_h"])
rows.sort(key=lambda r: r["per_usd"])
def name(r): return r["machine"].replace("1 × ", "")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.edgecolor": GRID, "text.color": TEXT})
n = len(rows); fig, ax = plt.subplots(figsize=(10.5, 0.36 * n + 1.9), dpi=150); fig.patch.set_facecolor(SURFACE); ax.set_facecolor(SURFACE)
top = max(r["per_usd"] for r in rows)
for i, r in enumerate(rows):
    listed = r.get("price_kind") == "list"
    ax.barh(i, r["per_usd"], height=0.62, color=SURFACE if listed else BLUE, edgecolor=BLUE, hatch="////" if listed else None, linewidth=1.0, zorder=3)
    lid = r["lid_s"]; t = f"{lid[0]:.1f} s" if lid[0] == lid[1] else f"{lid[0]:.1f}–{lid[1]:.1f} s"
    ax.text(r["per_usd"] + top * 0.01, i, f"{r['per_usd']:,.0f}   ${r['usd_h']:.3f}/h{' (list)' if listed else ''}, lid {t}", va="center", ha="left", fontsize=9.3, color=TEXT, zorder=5)
ax.set_yticks(range(n)); ax.set_yticklabels([name(r) for r in rows], color=TEXT)
ax.set_xlim(0, top * 1.42); ax.set_ylim(-0.6, n - 0.4)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.grid(axis="x", color=GRID, lw=0.8, zorder=0); ax.tick_params(axis="both", length=0, colors=TEXT2); ax.tick_params(axis="y", colors=TEXT)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.set_xlabel("Lid-matrix assemblies per $1 of GPU rental (longer is better)", color=TEXT2)
fig.suptitle("Price/performance: lid-matrix assemblies per dollar", x=0.01, ha="left", y=0.995, fontsize=12.5, fontweight="bold", color=TEXT)
fig.text(0.01, 0.005, "Price: a cloud provider container paid on 2026-11-28; hatched = own machine, cheapest verified a cloud provider offer of that GPU that day. Assembly only. Data: docs/data/solver_benchmark.json",
         fontsize=8.2, color=TEXT2, ha="left", va="bottom")
fig.tight_layout(rect=(0, 0.03, 1, 0.97))
out = os.path.join(ROOT, "docs", "images", "price_performance.png"); fig.savefig(out, facecolor=SURFACE); print(out)
