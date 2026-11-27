"""Figures of the as-printed study, from docs/data/as_printed_results.json, print_settings_slicer.json and
heat_creep_estimates.json.   usage: printed_study_figures.py      -> docs/images/print_settings_study.png, lid_sag_contact_creep.png"""
import os, json, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "docs", "data")
res = json.load(open(f"{D}/as_printed_results.json")); sl = json.load(open(f"{D}/print_settings_slicer.json"))
ORDER = ["walls2", "walls3", "baseline", "skins3", "skins7", "infill10", "infill25", "infill40", "layer016", "layer028", "project_file"]
LABEL = dict(baseline="baseline\n4 walls\n5+5 skins\n15% gyroid\n0.20 mm", walls2="2\nwalls", walls3="3\nwalls", skins3="3+3\nskins", skins7="7+7\nskins", infill10="10%\ninfill", infill25="25%\ninfill",
             infill40="40%\ninfill", layer016="0.16 mm\nlayers", layer028="0.28 mm\nlayers", project_file="project\nfile\n2 walls\n5+3 skins\n15% grid")
have = [v for v in ORDER if v in res and "LC5_lid_stack_100N" in res[v]]
INK, MUTED, BASE, BAR = "#1f2328", "#6e7781", "#b35900", "#4c78a8"
fig, ax = plt.subplots(2, 2, figsize=(13.5, 8.2)); x = np.arange(len(have)); col = [BASE if v == "baseline" else BAR for v in have]
panels = [(ax[0, 0], [res[v]["LC5_lid_stack_100N"]["disp_max"] for v in have], "Lid sag under 100 N (mm), rim support only", "%.3f"),
          (ax[0, 1], [res[v]["LC5_lid_stack_100N"]["vm_corner_max"] for v in have], "Lid stress at the wall-to-top corner under 100 N (MPa)", "%.2f"),
          (ax[1, 0], [sl[v]["filament_g"] for v in have], "Filament for lid + base (g)", "%.0f"),
          (ax[1, 1], [sl[v]["model_time_s"] / 3600 for v in have], "Print time for lid + base (h)", "%.2f")]
for a, val, title, fmt in panels:
    b = a.bar(x, val, color=col, width=0.72); a.set_title(title, fontsize=11, color=INK, loc="left")
    a.bar_label(b, fmt=fmt, fontsize=8, color=INK, padding=2); a.set_xticks(x); a.set_xticklabels([LABEL[v] for v in have], fontsize=7.5, color=INK)
    a.set_ylim(0, max(val) * 1.14); a.spines[["top", "right"]].set_visible(False); a.tick_params(axis="y", labelsize=8, colors=MUTED); a.grid(axis="y", color="#d0d7de", lw=0.6); a.set_axisbelow(True)
fig.suptitle("Print settings, one changed at a time around the baseline (orange). As-printed simulation; time and filament from the slicer.", fontsize=11, color=INK, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.96)); fig.savefig(os.path.join(ROOT, "docs", "images", "print_settings_study.png"), dpi=130); plt.close(fig)

hc = json.load(open(f"{D}/heat_creep_estimates.json")); c = hc["creep_lid_100N"]
keys = [k for k in c if "22 h" not in k]; fig, a = plt.subplots(figsize=(9.5, 4.6)); xx = np.arange(len(keys)); w = 0.38
free = [c[k]["sag_rim_only_mm"] for k in keys]; con = [c[k].get("sag_with_dividers_mm", np.nan) for k in keys]
b1 = a.bar(xx - w / 2, free, w, color=BAR, label="lid carried by its rim only"); b2 = a.bar(xx + w / 2, con, w, color=BASE, label="ceiling comes to rest on the dividers")
a.bar_label(b1, fmt="%.2f", fontsize=8, padding=2); a.bar_label(b2, fmt="%.2f", fontsize=8, padding=2)
a.axhline(hc["ceiling_gap_mm"], color=MUTED, lw=0.9, ls="--", label=f"gap between lid and dividers, {hc['ceiling_gap_mm']} mm")
a.set_xticks(xx); a.set_xticklabels([k.replace(" C,", " °C,") + ("" if c[k]["within_measured_range"] else "\n(extrapolated)") for k in keys], fontsize=8.5)
a.set_ylabel("lid sag (mm)", fontsize=9); a.set_title("Lid under a 100 N stack over time (creep data: Romeijn et al. 2022; upper estimates)", fontsize=10.5, loc="left")
a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", color="#d0d7de", lw=0.6); a.set_axisbelow(True); a.legend(fontsize=8.5, frameon=False, loc="upper left")
fig.tight_layout(); fig.savefig(os.path.join(ROOT, "docs", "images", "lid_sag_contact_creep.png"), dpi=130)
