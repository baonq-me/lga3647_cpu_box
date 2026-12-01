"""Labelled dimension drawing of the upright box from the generator's constants -> docs/images/design_dimensions.png.
usage: design_dimensions_figure.py
Left: one divider seen along the stacking direction (side walls, window, rails, CPU outline).
Right: one slot pitch seen from above (gap, rail, divider) with a worst-case CPU in it."""
import os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle, Patch
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_lga3647_box as B

GREY, DARK, BLUE, ORANGE, GREEN, TEXT, TEXT2 = "#c9ccd1", "#4a4f57", "#257de0", "#f47230", "#2e8b57", "#191919", "#666666"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": TEXT})


def dim(ax, p0, p1, text, off=(0, 0), color=TEXT, fs=8.5, ha="center", va="center", rot=0):
    ax.annotate("", p0, p1, arrowprops=dict(arrowstyle="<->", color=color, lw=0.9, shrinkA=0, shrinkB=0))
    mx, my = (p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1]
    ax.text(mx, my, text, ha=ha, va=va, fontsize=fs, color=color, rotation=rot,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9))


fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 7.2), dpi=150, gridspec_kw=dict(width_ratios=[1.25, 1]))
fig.patch.set_facecolor("white")

# ---- left: divider face (x across the slot, z up, floor top at z = 0) ----
hx, u = B.IN_X / 2, B.PLATE_UP
prof = [(-hx, 0), (hx, 0), (hx, B.H_SIDE), (u + 2, B.H_SIDE), (u, B.H_SIDE + 2), (u, B.H_PLATE - 1.5), (u - 1.5, B.H_PLATE),
        (-u + 1.5, B.H_PLATE), (-u, B.H_PLATE - 1.5), (-u, B.H_SIDE + 2), (-u - 2, B.H_SIDE), (-hx, B.H_SIDE)]
a1.add_patch(MPoly(prof, closed=True, fc=GREY, ec=DARK, lw=1.0, zorder=1))
a1.add_patch(MPoly(B.WIN, closed=True, fc="white", ec=DARK, lw=1.0, zorder=2))
for s in (-1, 1):                                   # side walls and floor
    a1.add_patch(Rectangle((s * hx if s > 0 else -hx - B.WALL, -B.FLOOR), B.WALL, B.H_SIDE + B.FLOOR, fc=DARK, ec="none", zorder=1))
a1.add_patch(Rectangle((-hx - B.WALL, -B.FLOOR), B.IN_X + 2 * B.WALL, B.FLOOR, fc=DARK, ec="none", zorder=1))
a1.add_patch(Rectangle((-hx, 0), B.IN_X, B.RAIL_BOT_H, fc=BLUE, ec="none", zorder=3))               # bottom rail
for s in (-1, 1):                                   # top rail segments
    x0, x1 = sorted((s * B.SEG_X[0], s * B.SEG_X[1]))
    a1.add_patch(Rectangle((x0, B.SEG_Z0), x1 - x0, B.H_PLATE - B.SEG_Z0, fc=BLUE, ec="none", zorder=3))
cx, cz = B.CPU_X / 2, B.CPU_Z                       # worst-case CPU outline
a1.add_patch(Rectangle((-cx, 0), B.CPU_X, cz, fc="none", ec=GREEN, lw=1.2, ls="--", zorder=4))
a1.add_patch(Rectangle((-B.CAP_HALF_X, B.CAP_Z[0]), 2 * B.CAP_HALF_X, B.CAP_Z[1] - B.CAP_Z[0], fc=ORANGE, alpha=0.25, ec=ORANGE, lw=1.0, zorder=4))
a1.text(0, 38, "land-side\ncomponent zone\n20.5 × 30 mm", ha="center", va="center", fontsize=8, color="#a04a10", zorder=5)

dim(a1, (-hx - B.WALL - 6, 0), (-hx - B.WALL - 6, B.H_SIDE), f"side wall\n{B.H_SIDE:.1f}", off=(-1, 0), ha="right")
dim(a1, (hx + B.WALL + 6, 0), (hx + B.WALL + 6, B.H_PLATE), f"divider\n{B.H_PLATE:.1f}", off=(1, 0), ha="left")
dim(a1, (-u, B.H_PLATE + 4), (u, B.H_PLATE + 4), f"{2 * u:.0f} wide above the side walls")
dim(a1, (-hx, -B.FLOOR - 4), (hx, -B.FLOOR - 4), f"slot length {B.SLOT_L:.2f}")
w0 = B.WIN[0][0]; w1 = B.WIN[1][0]
dim(a1, (w0, B.WIN[0][1] - 2.5), (w1, B.WIN[0][1] - 2.5), f"window {w1 - w0:.1f}", fs=8)
a1.annotate(f"window from {B.WIN[0][1]:.0f}", (w1, B.WIN[0][1]), (38, 28), fontsize=8, color=TEXT2,
            bbox=dict(boxstyle="square,pad=0.2", fc="white", ec="none"), arrowprops=dict(arrowstyle="-", color=TEXT2, lw=0.6))
a1.annotate(f"45° roof {B.WIN[2][1]:.1f} → {B.WIN[3][1]:.2f}\n(no bridge)", (B.WIN[3][0] + 5.6, (B.WIN[2][1] + B.WIN[3][1]) / 2), (38, 50),
            fontsize=8, color=TEXT2, bbox=dict(boxstyle="square,pad=0.2", fc="white", ec="none"), arrowprops=dict(arrowstyle="-", color=TEXT2, lw=0.6))
a1.annotate(f"top rail segments\n{B.SEG_X[0]}–{B.SEG_X[1]} from centre", (B.SEG_X[1], B.SEG_Z0 + 0.5), (38, 70), fontsize=8, color=BLUE,
            bbox=dict(boxstyle="square,pad=0.2", fc="white", ec="none"), arrowprops=dict(arrowstyle="-", color=BLUE, lw=0.6))
a1.annotate(f"bottom rail {B.RAIL_BOT_H} high", (-15, B.RAIL_BOT_H), (-24, 6), fontsize=8, color=BLUE,
            bbox=dict(boxstyle="square,pad=0.2", fc="white", ec="none"), arrowprops=dict(arrowstyle="-", color=BLUE, lw=0.6))
a1.annotate("CPU 56.5 × 76.0\n(dashed)", (-cx, 66), (-52, 70), fontsize=8, color=GREEN, bbox=dict(boxstyle="square,pad=0.2", fc="white", ec="none"), arrowprops=dict(arrowstyle="-", color=GREEN, lw=0.6))
top_free = B.CPU_Z - B.H_SIDE
dim(a1, (-cx + 3, B.H_SIDE), (-cx + 3, B.CPU_Z), f"{top_free:.0f} free\nto grip", off=(4.5, 0), fs=8, ha="left", color=GREEN)
a1.set_xlim(-58, 72); a1.set_ylim(-10, 85); a1.set_aspect("equal"); a1.axis("off")
a1.set_title("Divider, seen along the stacking direction (mm above the floor)", fontsize=10.5, fontweight="bold", loc="left")

# ---- right: one pitch from above (y = stacking direction, horizontal; depth schematic) ----
t, g, r, p, lsc = B.CPU_T_MAX, B.GAP, B.RAIL, B.PLATE, B.LSC
H, RH = 20.0, 3.0                                   # drawn depth and drawn rail strip, schematic
y0 = g - t                                          # CPU pushed onto the rails: lands at y = gap
a2.add_patch(Rectangle((-p, 0), p, H, fc=GREY, ec=DARK, lw=1.0))            # divider, heat-spreader face at y = 0
a2.add_patch(Rectangle((g + r, 0), p, H, fc=GREY, ec=DARK, lw=1.0))         # next divider
for z in (0, H - RH):
    a2.add_patch(Rectangle((g, z), r, RH, fc=BLUE, ec="none", alpha=0.85))  # rails (only at the edges / segments)
a2.add_patch(Rectangle((y0, 0.6), t, H - 1.2, fc="none", ec=GREEN, lw=1.4, ls="--"))
a2.add_patch(Rectangle((g, 7), lsc, H - 14, fc=ORANGE, alpha=0.3, ec=ORANGE))
a2.text(y0 + t / 2, H / 2, f"CPU\n{t:.3f}\nmax", ha="center", va="center", fontsize=7.5, color=GREEN)
a2.text(-p / 2, H + 0.6, f"divider\n{p}", ha="center", va="bottom", fontsize=8)
a2.text(g + r + p / 2 + 0.45, H + 0.6, f"divider\n{p}", ha="center", va="bottom", fontsize=8)
a2.text(g + r / 2 - 0.3, H + 0.6, f"rail\n{r}", ha="center", va="bottom", fontsize=8, color=BLUE)
dim(a2, (0, -1.5), (g, -1.5), f"gap {g}")
dim(a2, (0, -4.6), (y0, -4.6), "", fs=8)
a2.text(y0 + 0.3, -4.6, f"{g - t:.2f} clearance", ha="left", va="center", fontsize=8)
dim(a2, (-p, -8), (g + r, -8), f"pitch {B.PITCH:.1f}", fs=9)
a2.annotate(f"components {lsc} high", (g + lsc, 12), (g + r + p + 0.4, 15.5), fontsize=8, color="#a04a10",
            bbox=dict(boxstyle="square,pad=0.2", fc="white", ec="none"), arrowprops=dict(arrowstyle="-", color="#a04a10", lw=0.6))
a2.annotate(f"{r - lsc:.2f} margin\nto the wall", (g + lsc + (r - lsc) / 2, 9), (g + r + p + 0.4, 6), fontsize=8, color=TEXT2,
            bbox=dict(boxstyle="square,pad=0.2", fc="white", ec="none"), arrowprops=dict(arrowstyle="-", color=TEXT2, lw=0.6))
a2.text(-p - 0.3, H / 2, "heat-spreader\nface", ha="right", va="center", fontsize=8, color=TEXT2)
a2.text(g + r / 2, -11.5, "rails touch the CPU only along the floor and at the top segments", ha="center", fontsize=8, color=BLUE)
a2.set_xlim(-5.6, 14.6); a2.set_ylim(-13, 26); a2.set_aspect("equal"); a2.axis("off")
a2.set_title("One slot pitch, seen from above (schematic depth)", fontsize=10.5, fontweight="bold", loc="left")

fig.text(0.01, 0.045, "All sizes in mm, taken from the constants in src/make_lga3647_box.py (CPU worst case from Intel TMSDG 616776).",
         fontsize=8, color=TEXT2)
fig.legend(handles=[Patch(fc=DARK, label="floor and side walls"), Patch(fc=GREY, ec=DARK, label="divider"), Patch(fc=BLUE, label="rails"),
                    Patch(fc=ORANGE, alpha=0.3, ec=ORANGE, label="CPU land-side components"), Patch(fc="none", ec=GREEN, ls="--", lw=1.2, label="CPU, worst-case outline")],
           loc="lower right", bbox_to_anchor=(0.995, 0.005), ncol=5, frameon=False, fontsize=8.5, handlelength=1.6)
fig.tight_layout(rect=(0, 0.06, 1, 1))
out = os.path.join(ROOT, "docs", "images", "design_dimensions.png")
fig.savefig(out, facecolor="white"); print(out)
