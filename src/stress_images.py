"""Stress pictures from the solver's field files.  usage: stress_images.py RESULTS_DIR OUT_DIR
RESULTS_DIR holds final/field_*.npz and baseline/field_*.npz written by fea_solve.py."""
import sys, numpy as np, pyvista as pv
def render(npz, out, title, cam, clim_pct=99.9, show_scale=True):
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
    pl.add_text(f"{title}: von Mises stress in MPa (colour scale capped at the 99.9th percentile)\ndeformation exaggerated x{scale:,.0f} (real max {umax:.4f} mm)", font_size=11, color="black", position="upper_left")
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
        render(f"{src}/final/field_{c}.npz", f"{out}/{c}.png", NAMES[c], cam)
    render(f"{src}/baseline/field_LC5_lid_stack_100N.npz", f"{out}/LC5_before.png", "Lid, 100 N stacked, original shape", CAMS["LC5_lid_stack_100N"])
