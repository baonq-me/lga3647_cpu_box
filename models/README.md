# models

The current version of the box: CPUs upright on a short edge, floor 1.0 mm, side walls 1.2 mm, end walls 2.25 mm, dividers 1.0 mm, lid walls 1.8 mm. Built by [`src/make_lga3647_box.py`](../src/make_lga3647_box.py); do not edit by hand.

| File | Content |
|---|---|
| `lga3647_cpu_box_base.stl` | base, 64.0 × 120.5 × 77.3 mm, 96.7 cm³, in print orientation (bottom on the bed) |
| `lga3647_cpu_box_lid.stl` | lid, 64.0 × 120.5 × 59.1 mm, 61.3 cm³, stored upside down (top face on the bed) |
| `lga3647_cpu_box.3mf` | Bambu Studio 2.9.2 project for the Bambu Lab X2D with the base only: Generic PETG, 4 walls, 5 + 5 solid layers, 15% gyroid infill, 0.20 mm layers (the settings of the load test); built by `src/bambu_make_x2d_project.py` |
| `lga3647_cpu_box_with_cpus_3d.glb` | 3D scene of the base, lid and 12 CPUs for viewers (built by `src/render_box.py`) |
| `lga3647_cpu_model.stl` | simplified solid model of one bare LGA-3647 CPU, for visualisation or as a printed fit-test dummy (`src/make_lga3647_cpu.py`) |
| `earlier_layout/` | the earlier version, CPUs on a long edge ([README](earlier_layout/README.md)) |

- Print: PETG, 0.4 mm nozzle, no supports. Slicer figures for the X2D: base 4 h 2 m, 111 g; lid 1 h 48 m, 64 g ([docs/printing.md](../docs/printing.md)).
