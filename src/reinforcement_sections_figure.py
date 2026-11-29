"""Before/after cross-sections of the three reinforced spots -> docs/images/reinforcement_before_after_sections.png"""
import sys, os, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import make_lga3647_box as B
def parts():
    return B.make_base(False), B.make_lid(False)
after = parts()
keep = {k: getattr(B, k) for k in ("LID_CHAMFER", "BASE_TOP_CHAMFER", "LID_GUSSET", "SHOULDER_FILLET", "ROOT_FILLET", "LEAD_IN")}
B.LID_CHAMFER = B.BASE_TOP_CHAMFER = B.LID_GUSSET = B.SHOULDER_FILLET = B.ROOT_FILLET = 0; B.LEAD_IN = 0.8
zt = B.Z_TOTAL; B.Z_TOTAL = B.Z_CEIL + 3.0          # original lid top thickness
before = parts(); B.Z_TOTAL = zt
for k, v in keep.items(): setattr(B, k, v)
from shapely.geometry import Polygon
from functools import reduce
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Patch
def geom(polys):
    ps = [Polygon(np.asarray(p)).buffer(0) for p in polys if len(p) >= 3]
    return reduce(lambda a, b: a.symmetric_difference(b), ps)
def sec_xz(m, y): return geom(m.transform([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, y]]).slice(0.0).to_polygons())
def sec_xy(m, z): return geom(m.slice(z).to_polygons())
def draw(ax, g, flipz, **kw):
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.is_empty or p.geom_type != "Polygon": continue
        v, c = [], []
        for r in [p.exterior] + list(p.interiors):
            xy = np.asarray(r.coords); v += list(xy); c += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(v, c), **kw))
ymid = B.Y0 + B.GAP / 2                       # through the first slot (no divider)
fig, axs = plt.subplots(1, 3, figsize=(14, 4.8), dpi=140)
ox, hx = B.OUT_X / 2, B.IN_X / 2
views = [("Lid ceiling corner (section across the box)", "xz", (ox - 11.1, ox + 0.9), (B.Z_TOTAL - 10.6, B.Z_TOTAL + 0.9)), ("Plinth step (same section)", "xz", (ox - 8.1, ox + 1.4), (B.SHOULDER - 4, B.SHOULDER + 5)),
         ("Divider-to-side-wall joint (plan view, 30 mm above the floor)", "xy", (hx - 7.4, hx + 3.6), (B.Y0 + B.GAP - 3, B.Y0 + B.GAP + 8))]
for ax, (title, kind, xl, yl) in zip(axs, views):
    for (mb, ma), col in ((( before[0], after[0]), "#f2a23a"), ((before[1], after[1]), "#4a90d9")):
        f = (lambda m: sec_xz(m, ymid)) if kind == "xz" else (lambda m: sec_xy(m, B.ZF + 30))
        gb, ga = f(mb), f(ma)
        draw(ax, gb.intersection(ga), 0, color="#2b3440", lw=0); draw(ax, ga.difference(gb).buffer(-1e-4), 0, color=col, lw=0)
        draw(ax, gb.difference(ga).buffer(-1e-4), 0, facecolor="#ffffff", edgecolor="#c0392b", hatch="////", lw=0.4)
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_aspect("equal"); ax.set_title(title, fontsize=10); ax.set_xlabel("x (mm)"); ax.set_ylabel("z (mm)" if kind == "xz" else "y (mm)"); ax.grid(alpha=.25)
fig.suptitle("Reinforcement: the three reinforced spots before and after", fontsize=11)
fig.legend(handles=[Patch(color="#2b3440", label="original shape (kept)"), Patch(color="#f2a23a", label="material added, base"), Patch(color="#4a90d9", label="material added, lid"),
                    Patch(facecolor="#ffffff", edgecolor="#c0392b", hatch="////", label="material removed")], loc="upper center", bbox_to_anchor=(0.5, 0.95), ncol=4, frameon=False, fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(os.path.join(HERE, "..", "docs", "images", "reinforcement_before_after_sections.png"), bbox_inches="tight", pad_inches=0.15)
