# models

The current version of the box: CPUs upright on a short edge, floor 2.0 mm, side walls 1.8 mm, end walls 3.0 mm. Built by [`src/make_lga3647_box.py`](../src/make_lga3647_box.py); do not edit by hand.

| File | Content |
|---|---|
| `lga3647_cpu_box_base.stl` | base, 66.4 × 129.8 × 78.3 mm, 148.7 cm³, in print orientation (bottom on the bed) |
| `lga3647_cpu_box_lid.stl` | lid, 66.4 × 129.8 × 60.1 mm, 80.4 cm³, stored upside down (top face on the bed) |
| `lga3647_cpu_box.3mf` | Bambu Studio 2.9.1 project for the Bambu Lab X2D with the base only: Generic PETG, 4 walls, 5 + 5 solid layers, 15% gyroid infill, 0.20 mm layers (the settings of the load test); built by `src/bambu_make_x2d_project.py` |
| `lga3647_cpu_box_with_cpus_3d.glb` | 3D scene of the base, lid and 12 CPUs for viewers (built by `src/render_box.py`) |
| `lga3647_cpu_model.stl` | simplified solid model of one bare LGA-3647 CPU, for visualisation or as a printed fit-test dummy (`src/make_lga3647_cpu.py`) |
| `earlier_layout/` | the earlier version, CPUs on a long edge ([README](earlier_layout/README.md)) |

- Print: PETG, 0.4 mm nozzle, no supports. Slicer figures for the X2D: base 5 h 3 m, 167 g; lid 2 h 6 m, 86 g ([docs/printing.md](../docs/printing.md)).
