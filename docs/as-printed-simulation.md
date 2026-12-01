# Load test of the printed base, upright layout

| Date | Base | Load test as printed | Record |
|---|---|---|---|
| **2026-11-27** | **3.0 mm floor and walls** | **this document** | the data files read below |
| 2026-11-28 | floor 2.0 mm, side walls 1.8 mm | in the same way | [thinner-walls report](html/lga3647_cpu_box_thinner_walls_report.html), [`data/thinner_walls_comparison.json`](data/thinner_walls_comparison.json) |
| 2026-11-29 | side walls 1.2 mm, end walls 2.4 mm, dividers 1.4 mm, lid walls 1.8 mm | in the same way | [safety-factor-15.md](safety-factor-15.md) |
| since 2026-12-01 | floor 1.0 mm, end walls 2.25 mm, dividers 1.0 mm | in the same way | [safety-factor-3-to-5.md](safety-factor-3-to-5.md) |

| | |
|---|---|
| Test | simulated structural test of the base of the box with the CPUs standing upright |
| Size | closed box 68.8 × 129.8 × 83.1 mm, dividers 76.3 mm tall |
| Model | the part as the printer builds it: walls, solid skins and sparse infill are read from the sliced G-code, on a mesh of the STL |
| Not run | the lid was not tested; no run uses solid plastic |
| Plan | [load-test plan](html/lga3647_cpu_box_upright_load_test_plan.html) |

## Load cases

| ID | Support | Load |
|---|---|---|
| LC1 | whole bottom | 12 CPUs (13.2 N) on the slot floors + self-weight |
| LC2 | 10 mm strips of the bottom at both short ends | same |
| LC3 | gripped over 25 mm of the plinth at one short end (bottom and both side faces) | same |
| LC4 | one short end face, base standing on it | CPU weight on the rails and dividers + self-weight, sideways along the row |
| LC4b | the plinth's side face, base lying on one long side (the upper wall is set back and does not touch) | CPU weight on that lower side wall + self-weight, sideways across the row |
| LC7 | whole bottom | 10 N along the row, spread over 20 mm of the top edge of the middle divider |
| LC8 | whole bottom | 10 N along the row on the face of one top rail segment of the middle divider |

## Result

| Case | Peak stress (MPa) | 99.9th-percentile stress (MPa) | Tension across layers (MPa) | Tension across beads (MPa) | Deflection (mm) | Safety factor | Decided by |
|---|---|---|---|---|---|---|---|
| LC1 on a table | 0.003 | 0.002 | 0.001 | 0.001 | 0.000 | 12,921× | yield along the beads |
| LC2 bridged at both ends | 0.087 | 0.049 | 0.037 | 0.038 | 0.002 | 434× | bond across beads |
| LC3 held by one end | 0.742 | 0.363 | 0.299 | 0.296 | 0.029 | 52.6× | yield along the beads |
| LC4 standing on its end | 0.707 | 0.346 | 0.337 | 0.456 | 0.078 | 36.0× | bond across beads |
| LC4b lying on its long side | 0.283 | 0.138 | 0.126 | 0.056 | 0.007 | 130× | bond across layers |
| LC7 divider levered, 10 N | 42.780 | 13.372 | 20.936 | 8.844 | 5.536 | 0.78× | bond across layers |
| LC8 one rail segment, 10 N | 57.276 | 12.651 | 25.452 | 11.249 | 4.977 | 0.64× | bond across layers |

| Term | Meaning |
|---|---|
| Peak stress | the largest element-average von Mises stress in solid plastic away from the supports |
| Safety factor | the lowest of 39 MPa / peak stress, 16.4 MPa / tension across layers and 16.4 MPa / tension across beads |
| Loads | LC1 to LC4b carry 12 CPUs (13.2 N) and the base's own weight; LC7 and LC8 are 10 N from levering a CPU against the middle divider |

**Carrying cases (LC1 to LC4b)**

- Lowest safety factor: 36.0× on the standard mesh; 9.84× (LC4 standing on its end) when the finer mesh is included.
- The plan's criterion of at least 3 is met.
- The lower figure comes from a sharp inside corner and still depends on the mesh (see below).
- 1 to 2 mm away from that corner both meshes agree and the stress is several times lower.
- LC1, LC2 were run on the standard mesh only.

**Levering a CPU against the middle divider**

| Quantity | LC7 divider levered | LC8 one rail segment |
|---|---|---|
| Movement per newton | 0.55 mm | 0.50 mm |
| Stress 1 to 2 mm from the two corners that carry the load, at 10 N, standard / finer mesh (yield 39) | 36 / 36 MPa | 48 / 48 MPa |
| Tension across layers there, standard / finer mesh (bond 16.4) | 13.9 / 16.2 MPa | 17.1 / 17.6 MPa |
| A limit is reached, on those values | about 10 N | about 8 N |
| A limit is reached, taking the value right at the corner (still rises with a finer mesh) | about 7 N | about 6 N |

- A CPU weighs 1.1 N.
- Levering results are linear, small-deflection values for a thin plate; they rank shapes and are not failure loads.
- The model leaves out the neighbouring CPU, which stops a divider after the 0.61 mm thickness clearance is used up.

| | |
|---|---|
| ![LC3](images/stress_printed/LC3_base_held_one_end.png) | ![LC4b](images/stress_printed/LC4b_base_on_long_side.png) |
| ![LC7](images/stress_printed/LC7_base_divider_lever_10N.png) | ![LC8](images/stress_printed/LC8_base_rail_segment_10N.png) |

Colour scales are capped at the 99.9th percentile and differ per picture. Black arrows show the load direction, magenta cones where the part is held.

## Finer mesh

![Standard against finer mesh](images/as_printed_mesh_comparison.png)

Chart: [`src/as_printed_mesh_chart.py`](../src/as_printed_mesh_chart.py).

The same cases on a second STL mesh with 1,044,663 elements (standard: 546,094). Corner peaks depend on the mesh, deflections much less.

| Case | Peak stress, standard / finer (MPa) | Tension across layers, standard / finer (MPa) | Deflection, standard / finer (mm) | Safety factor, standard / finer |
|---|---|---|---|---|
| LC3 held by one end | 0.742 / 0.921 | 0.299 / 0.337 | 0.0286 / 0.0290 | 52.6× / 42.3× |
| LC4 standing on its end | 0.707 / 1.579 | 0.337 / 1.190 | 0.0784 / 0.0785 | 36.0× / 9.84× |
| LC4b lying on its long side | 0.283 / 0.307 | 0.126 / 0.142 | 0.0073 / 0.0074 | 130× / 115× |
| LC7 divider levered, 10 N | 42.780 / 77.447 | 20.936 / 23.330 | 5.5365 / 5.5487 | 0.78× / 0.50× |
| LC8 one rail segment, 10 N | 57.276 / 102.898 | 25.452 / 24.838 | 4.9771 / 4.9916 | 0.64× / 0.38× |

Peaks that keep growing with a finer mesh sit at sharp inside corners, where a linear model has no finite answer; the 99.9th-percentile stress and the deflection are the stable numbers there:

- LC4 standing on its end: peak 0.7 → 1.6 MPa at x, y, z = [28.7, -21.5, 62.9] (where a divider meets the top of the side wall); 99.9th percentile 0.35 → 0.35 MPa; deflection 0.078 → 0.079 mm.
- LC7 divider levered, 10 N: peak 42.8 → 77.4 MPa at x, y, z = [28.7, 0.7, 62.9] (where a divider meets the top of the side wall); 99.9th percentile 13.37 → 13.64 MPa; deflection 5.536 → 5.549 mm.
- LC8 one rail segment, 10 N: peak 57.3 → 102.9 MPa at x, y, z = [28.7, 0.7, 62.9] (where a divider meets the top of the side wall); 99.9th percentile 12.65 → 12.61 MPa; deflection 4.977 → 4.992 mm.

Largest values in solid plastic near the deciding corners, standard / finer mesh (MPa):

| Case | Stress within 1 mm of the corner | Stress 1 to 2 mm away | Layer tension within 1 mm | Layer tension 1 to 2 mm away |
|---|---|---|---|---|
| LC4 standing on its end | 0.63 / 1.58 | 0.43 / 0.50 | 0.28 / 1.19 | 0.04 / 0.10 |
| LC4b lying on its long side | 0.28 / 0.31 | 0.32 / 0.43 | 0.13 / 0.14 | 0.10 / 0.11 |
| LC7 divider levered, 10 N | 42.78 / 77.45 | 36.28 / 36.47 | 20.94 / 23.33 | 13.86 / 16.16 |
| LC8 one rail segment, 10 N | 57.28 / 102.90 | 47.89 / 47.76 | 25.45 / 24.84 | 17.11 / 17.63 |

Away from the corner the two meshes agree; at the corner they do not.

Lowest safety factor of a carrying case over both meshes: 9.84× (LC4 standing on its end).

## The printed model

```mermaid
flowchart LR
  A["Base STL"] --> B["Slice<br/>Bambu Studio"]
  B --> C["Read the toolpaths<br/>solid, infill zone or gap"]
  A --> D["Mesh the STL"]
  C --> E["Material per point"]
  D --> E
  E --> F["Assemble and solve<br/>on the GPU"]
  F --> G["Stresses and<br/>safety factors"]
```

| Print setting | Value |
|---|---|
| Printer | Bambu Lab X2D, 0.4 mm nozzle |
| Filament | Generic PETG |
| Walls | 4 |
| Solid layers | 5 top and 5 bottom |
| Infill | 15% gyroid |
| Layers | 0.2 mm |

The results hold for these settings only.

| Step | What is done | Script |
|---|---|---|
| Slice | The base STL is sliced with Bambu Studio's command line. | `src/slice_print_variants.py` |
| Read the toolpaths | Every layer is drawn on a 0.1 mm grid from the extrusion moves and line widths and compared with the STL cross-section. Each point becomes solid (walls and skins, with the bead direction), infill zone, or unfilled gap. | `src/gcode_regions.py` |
| Mesh | The STL itself is meshed, 1.5 mm elements with 0.6 mm at the stress concentrations; the finer mesh uses 1.2 and 0.45 mm. | `src/fea_mesh_stl.py` |
| Material | Bead stiffness 1600 MPa along the bead, 1420 MPa across it and 1420 MPa across layers, turned to the local bead directions; the infill pattern's effective stiffness in infill zones; 1% of solid in gaps. | `src/printed_material.py` |
| Assemble and solve | Stiffness matrix with per-point material and conjugate gradients on the GPU; stresses from the same per-point stiffness. | `src/gpu_assembly.py`, `src/fea_solve.py` |

| Material value | Basis |
|---|---|
| Across-layer stiffness: 0.89 of the along-bead value | the mean upright-to-flat ratio of the Prusament, Bambu PETG HF and Ultimaker PETG data sheets |
| Across-bead stiffness: set equal to the across-layer value | published values range from 0.5 to 0.94 |
| Strength along the beads | 39 MPa yield |
| Strength across layers | 16.4 MPa |
| Strength across beads within a layer | the same 16.4 MPa |

### Checks

| Check | Result |
|---|---|
| Model mass against the slicer's filament mass | 187.2 g against 186.26 g (+0.5%) |
| Share of the part labelled as unfilled gap | 0.02% |
| Points of the mesh outside the sliced part | 0.22% |
| Support reactions against applied load, all 13 runs | largest difference 5.0e-08 N |
| True relative residual of the solve, all 13 runs | largest 1.7e-08 |
| Second solver (LC1 on a table): GPU conjugate gradients against multigrid on a CPU-only machine with NumPy assembly | relative difference: peak stress 0.0e+00, tension across layers 0.0e+00, deflection 3.7e-08 |
| Per-point GPU assembly against scikit-fem (earlier test, lid from the STL, 42,796 elements) | constant direction-dependent stiffness: relative difference 1.3e-15; varying in space: 9.5e-04 (different integration rule there) |

## Single-CPU removal (geometry)

![Removal sweep](images/removal_sweep.png)

| Item | Result |
|---|---|
| Straight lift | free of contact in every slot tested (first, middle, last; both orientations) |
| Free tilt, seated | 0.25° |
| Free tilt, half-way out | 1.00° |
| Grip | 16.07 mm of each CPU's side edges stand above the 60 mm side walls |
| Interactive 3D model | a CPU can be taken out and put back: [`html/lga3647_cpu_box_interactive_3d.html`](html/lga3647_cpu_box_interactive_3d.html) (download and open in a browser) |

## Tipping over (geometry)

| State | Mass | Centre of gravity above the table | Tips over a long edge at | Tips over a short edge at |
|---|---|---|---|---|
| closed, 12 CPUs | 1620 g | 40.8 mm | 40° | 58° |
| closed, empty | 276 g | 39.4 mm | 41° | 59° |
| base only, 12 CPUs | 1530 g | 39.5 mm | 41° | 59° |
| base only, empty | 186 g | 28.4 mm | 50° | 66° |
| base only, one CPU in an end slot | 298 g | 33.1 mm | 46° | 53° |

- Tilt at which the centre of gravity passes over the edge of the 68.8 × 129.8 mm footprint.
- Footprint 68.8 x 129.8 mm (the plinth).
- Uniform-solid centroids of base and lid; printed parts have sparse infill in the floor and lid top, which shifts these by a few millimetres at most.

## Solver time

| Card | Time per solver iteration | Cases run on it | Time of those cases |
|---|---|---|---|
| RTX 4090 | 3.0 ms | LC3, LC4, LC4b, LC8, LC3 finer, LC4 finer, LC4b finer, LC7 finer | 36.0 min |
| RTX A3000 | 20.8 ms | LC1, LC2, LC7 | 69.1 min |
| Tesla T4 | 15.2 ms | LC8 finer | 25.7 min |

| Queue | Started | Finished |
|---|---|---|
| RTX 4090 (7 cases) | 13:50 | 14:21 |
| RTX A3000, first (1 case) | 13:50 | 14:13 |
| RTX A3000, second (2 cases) | 13:50 | 14:40 |
| Tesla T4 (1 case, finer mesh) | 13:50 | 14:19 |
| CPU-only machine (second-solver check) | 13:50 | 14:31 |

- Wall-clock times of the queues, from their logs.
- The plan estimated about 31 minutes; the RTX 4090 and the Tesla T4 kept to it, the second RTX A3000 needed 50 minutes for its two cases.
- Per-iteration times are from the performance test before the run ([`data/gpu_perf_upright_base.json`](data/gpu_perf_upright_base.json)).
- Case times are from the result files and include reading the G-code where a case was the first on its machine.

## Not covered

| Not covered | Detail |
|---|---|
| The lid | stacking, lid resting on the dividers, upside-down and side squeeze were taken out of the plan |
| Solid plastic | solid-plastic runs and the before/after reinforcement comparison for the upright layout |
| Other conditions | other print settings, drops, heat and creep |
| Bond quality | between beads and layers it comes from data sheets; the across-bead stiffness is an assumption |
| Print defects | not modelled |
| Corner peaks | depend on the mesh; both meshes are given where a case was run twice; LC1 and LC2 were run on the standard mesh only |

## Reproduce

```sh
venv/bin/python src/slice_print_variants.py WORK/gcode baseline          # macOS, Bambu Studio installed
(cd WORK && SUBDIV=2.5 venv/bin/python src/fea_mesh_stl.py base stl 1.5 0.6 && SUBDIV=2.5 venv/bin/python src/fea_mesh_stl.py base stl_fine 1.2 0.45)
PY=venv/bin/python GPUS="0" src/run_printed_queue.sh WORK jobs.txt        # lines: LABEL VARIANT CASE [NAME=value ...] [MESH=folder]
venv/bin/python src/collect_printed_results.py WORK/runs docs/data/as_printed_results.json
venv/bin/python src/stress_images.py printed WORK/runs/baseline docs/images/stress_printed
venv/bin/python src/as_printed_mesh_chart.py
venv/bin/python src/build_as_printed_doc.py
```
