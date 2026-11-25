"""Stress pictures from the solver's field files.  usage: stress_images.py RESULTS_DIR OUT_DIR
RESULTS_DIR holds final/field_*.npz and baseline/field_*.npz written by fea_solve.py.
Black arrows show the direction of the applied load, magenta cones mark where the part is held."""
import sys, os, numpy as np, pyvista as pv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import make_lga3647_box as B
LOAD_COL, HOLD_COL = "#111111", "#d81b8c"          # neither colour occurs in the stress colour map
def arrows(pl, tips, direction, length=24.0):
    """Arrows of the given length whose tips end at the points 'tips'."""
    d = np.asarray(direction, float); d /= np.linalg.norm(d)
    for t in tips:
        pl.add_mesh(pv.Arrow(start=np.asarray(t, float) - d * length, direction=d, scale=length, tip_length=0.32, tip_radius=0.13, shaft_radius=0.05), color=LOAD_COL, lighting=False)
def holds(pl, tips, direction, h=7.0):
    """Cones whose tips touch the held surface at 'tips', pointing along 'direction' into the part."""
    d = np.asarray(direction, float); d /= np.linalg.norm(d)
    for t in tips:
        pl.add_mesh(pv.Cone(center=np.asarray(t, float) - d * h / 2, direction=d, height=h, radius=2.8, resolution=24), color=HOLD_COL, lighting=False)
OX, OY, ZT, S = B.OUT_X / 2, B.OUT_Y / 2, B.Z_TOP_BASE, B.SHOULDER
SLOTS = [B.Y0 + B.PITCH * k + B.GAP / 2 for k in range(B.N)]             # y of each slot centre
def decorate(pl, case):
    """Load arrows and support markers of one load case (same loads and supports as fea_solve.py)."""
    down = [(0, y, ZT + 2) for y in SLOTS]                                # one arrow per CPU slot
    if case == "LC1_base_on_table":
        arrows(pl, down, (0, 0, -1))
        holds(pl, [(OX, y, 0) for y in np.linspace(-OY + 8, OY - 8, 6)] + [(x, -OY, 0) for x in (-30, 0, 30)], (0, 0, 1))
        return "arrows: weight of 12 CPUs + self-weight; cones: whole bottom supported"
    if case == "LC2_base_carried_by_ends":
        arrows(pl, down, (0, 0, -1), 27)
        holds(pl, [(x, s * (OY - 5), 0) for s in (-1, 1) for x in (-32, 0, 32)], (0, 0, 1))
        return "arrows: weight of 12 CPUs + self-weight; cones: supported on 10 mm strips at both short ends"
    if case == "LC3_base_held_one_end":
        arrows(pl, down, (0, 0, -1))
        for s in (-1, 1): holds(pl, [(s * OX, y, S / 2) for y in (-OY + 6, -OY + 19)], (-s, 0, 0))
        holds(pl, [(OX - 3, y, 0) for y in (-OY + 6, -OY + 19)] + [(x, -OY + 3, 0) for x in (-30, 0, 30)], (0, 0, 1))
        return "arrows: weight of 12 CPUs + self-weight; cones: gripped over 25 mm of the plinth at one short end"
    if case == "LC4_base_on_end_cpus_on_rails":
        arrows(pl, [(x, y, ZT + 10) for x in (-25, 0, 25) for y in (-25, 15, 55)], (0, 1, 0), 30)
        holds(pl, [(x, OY, z) for x in (-30, 0, 30) for z in (8, 50)], (0, -1, 0))
        return "arrows: gravity with the box standing on one short end (CPU weight on rails and dividers); cones: that end supported (far side, mostly hidden)"
    rim = [(s * OX, y, S) for s in (-1, 1) for y in (-50, -17, 17, 50)] + [(x, s * OY, S) for s in (-1, 1) for x in (-25, 25)]
    if case == "LC5_lid_stack_100N":
        arrows(pl, [(x, y, B.Z_TOTAL + 2) for x in (-28, 0, 28) for y in (-50, -25, 0, 25, 50)], (0, 0, -1))
        holds(pl, rim, (0, 0, 1))
        return "arrows: 100 N spread over the lid top; cones: lid rim resting on the plinth"
    if case == "LC6_lid_inverted_cpus":
        arrows(pl, [(x, y, B.Z_CEIL - 2) for x in (-20, 20) for y in (-45, -15, 15, 45)], (0, 0, 1), 26)
        holds(pl, rim, (0, 0, 1))
        return "arrows: weight of 12 CPUs on the inside of the lid (box upside-down, lid drawn top-up); cones: lid held at its rim"
def render(npz, out, title, cam, clim_pct=99.9, show_scale=True, case=None):
    d = np.load(npz); p = d["p"].T.astype(float); t = d["t"].T; u = d["u"].T.astype(float); vme = d["vme"]
    cells = np.c_[np.full(len(t), 4), t].ravel()
    g = pv.UnstructuredGrid(cells, np.full(len(t), pv.CellType.TETRA), p)
    g.cell_data["von Mises stress (MPa)"] = vme
    umax = np.linalg.norm(u, axis=1).max(); scale = 3.0 / umax if umax > 0 else 1
    g.points = p + u * scale
    s = g.extract_surface()
    pl = pv.Plotter(off_screen=True, window_size=(1300, 820))
    hi = float(np.percentile(vme, clim_pct))
    pl.add_mesh(s, scalars="von Mises stress (MPa)", cmap="turbo", clim=(0, hi), show_edges=False,
                scalar_bar_args=dict(title="", vertical=False, position_x=0.2, position_y=0.05, width=0.6, height=0.055, label_font_size=18, color="black", fmt="%.3g", n_labels=5))
    note = decorate(pl, case) if case else None
    pl.add_text(f"{title}: von Mises stress in MPa (colour scale capped at the 99.9th percentile)\ndeformation exaggerated x{scale:,.0f} (real max {umax:.4f} mm)" + (f"\n{note}" if note else ""), font_size=11, color="black", position="upper_left")
    pl.set_background("white"); pl.camera_position = cam; pl.camera.zoom(1.45)
    pl.screenshot(out); pl.close()
CAMS = {"LC1_base_on_table": [(300, -330, 230), (0, 0, 28), (0, 0, 1)], "LC2_base_carried_by_ends": [(330, -300, -160), (0, 0, 28), (0, 0, 1)],
        "LC3_base_held_one_end": [(420, -160, 170), (0, 0, 28), (0, 0, 1)], "LC4_base_on_end_cpus_on_rails": [(300, -330, 230), (0, 0, 28), (0, 0, 1)],
        "LC5_lid_stack_100N": [(300, -330, 260), (0, 0, 45), (0, 0, 1)], "LC6_lid_inverted_cpus": [(300, -330, -150), (0, 0, 45), (0, 0, 1)]}
NAMES = {"LC1_base_on_table": "Base on a table", "LC2_base_carried_by_ends": "Base bridged at both ends", "LC3_base_held_one_end": "Base held by one end",
         "LC4_base_on_end_cpus_on_rails": "Box standing on its end", "LC5_lid_stack_100N": "Lid, 100 N stacked on top", "LC6_lid_inverted_cpus": "Lid, box upside-down"}
if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    for c, cam in CAMS.items():
        render(f"{src}/final/field_{c}.npz", f"{out}/{c}.png", NAMES[c], cam, case=c)
    render(f"{src}/baseline/field_LC5_lid_stack_100N.npz", f"{out}/LC5_before.png", "Lid, 100 N stacked, original shape", CAMS["LC5_lid_stack_100N"], case="LC5_lid_stack_100N")
