"""Plot the Intel PCM (pcm-memory) recording in docs/data -> docs/images/lab_machine_memory_bandwidth_intel_pcm.png"""
import csv, os, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")
rows = list(csv.reader(open(os.path.join(DOCS, "data", "lab_machine_memory_bandwidth_intel_pcm.csv")))); d = rows[2:]
def sec(t): h, m, s = t.split(":"); return int(h) * 3600 + int(m) * 60 + float(s)
t = np.array([sec(r[1]) for r in d]); f = lambda i: np.array([float(r[i]) if r[i].strip() else np.nan for r in d]) / 1000
s0, s1, tot = f(62), f(123), f(130); t0 = t[0]
P = [("Assembly, 40 processes\n(recording began mid-run)", "04:50:19", "04:54:05"), ("Batched variant, 40 processes", "04:56:20", "05:09:15"),
     ("4\nproc.", "05:18:05", "05:18:46"), ("20\nproc.", "05:19:28", "05:20:09"), ("40\nproc.", "05:20:51", "05:21:32")]
fig, ax = plt.subplots(figsize=(12, 5.2), dpi=130)
ax.plot((t - t0) / 60, tot, color="#1f4e8c", lw=1.2, label="System total"); ax.plot((t - t0) / 60, s0, color="#2e9e5b", lw=.9, label="Socket 0"); ax.plot((t - t0) / 60, s1, color="#d08a00", lw=.9, label="Socket 1")
print("phase, mean total GB/s, p95, socket0, socket1")
for name, a, b in P:
    m = (t >= sec(a)) & (t <= sec(b)); print(f"{name!r}: {np.nanmean(tot[m]):.1f}, {np.nanpercentile(tot[m], 95):.1f}, {np.nanmean(s0[m]):.1f}, {np.nanmean(s1[m]):.1f}")
    ax.axvspan((sec(a) - t0) / 60, (sec(b) - t0) / 60, color="#000", alpha=.06); ax.text((sec(a) + sec(b)) / 2 / 60 - t0 / 60, 82, name, ha="center", va="top", fontsize=8)
ax.axhline(2 * 2 * 21.3, color="#c0392b", ls="--", lw=1); ax.text(34, 86.5, "theoretical ceiling: 4 DIMMs x DDR4-2666 = 85 GB/s", color="#c0392b", fontsize=8, ha="right")
ax.set_ylim(0, 92); ax.set_xlabel("minutes since recording start (11:50 local)"); ax.set_ylabel("memory traffic, read + write (GB/s)")
ax.set_title("Lab machine (2x Xeon Gold 6230): memory bandwidth during stiffness-matrix assembly, Intel PCM, 1 s samples"); ax.legend(loc="center right", fontsize=8); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(DOCS, "images", "lab_machine_memory_bandwidth_intel_pcm.png"))
