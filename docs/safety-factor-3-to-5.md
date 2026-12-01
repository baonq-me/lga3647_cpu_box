# Lighter again: safety factor 3–5× asked, levering decides

![Load tests of the current box and of every variant](images/load_tests.png)

| | |
|---|---|
| Comparison of | 2026-12-01 |
| Goal | Less filament and printing time: the printed base may drop from a lowest carrying safety factor of 21.2x to about 3x, at most 5x. |
| Plan | [`html/lga3647_cpu_box_safety_factor_3_to_5_plan.html`](html/lga3647_cpu_box_safety_factor_3_to_5_plan.html), option B |
| Method | seven variants built and sliced, the G-code checked against the STL, four load-tested as printed |
| Outcome | d10 became the box in `models/`: 175.40 g instead of 206.45 g (−31.05 g, −15.0%) |

![Filament per design](images/print_filament.png)

## Variants and verdict

| Variant | Round | End walls | Dividers | Base / lid STL | Closed box | Filament base + lid | Base print time | Lowest carrying | Lever LC7 / LC8 | G-code check | Passes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Before (until 2026-12-01) | – | 2.4 mm | 1.4 mm | 120.6 / 64.0 cm³ | 64.0 × 125.2 × 82.1 mm | 139.5 + 66.9 = 206.4 g | 4h 32m 51s | 21.2× | 9.2 / 7.5 N | 24.4 mm² missing | yes |
| **d10 (the box now)** | 1 | 2.25 mm | 1.0 mm | 96.7 / 61.3 cm³ | 64.0 × 120.5 × 81.1 mm | 111.2 + 64.2 = 175.4 g | 3h 57m 13s | 23.8× | 3.4 / 3.2 N | 1.1 mm² missing | yes |
| d11 | 1 | 2.25 mm | 1.1 mm | 100.5 / 61.8 cm³ | 64.0 × 121.6 × 81.1 mm | 115.9 + 64.6 = 180.6 g | 3h 59m 58s | 37.0× | 3.1 / 2.4 N | 5.3 mm² missing | no |
| d12 | 1 | 2.25 mm | 1.2 mm | 104.3 / 62.2 cm³ | 64.0 × 122.7 × 81.1 mm | 120.0 + 65.1 = 185.1 g | 4h 6m 16s | 31.2× | 6.8 / 5.1 N | 3459.7 mm² missing, pockets | no |
| r2e24 | 2 | 2.4 mm | 1.2 mm | 105.8 / 62.4 cm³ | 64.0 × 123.0 × 81.1 mm | 121.6 + 65.2 = 186.8 g | 4h 6m 56s | not run | not run | 3775.8 mm² missing, pockets | no |
| r2e23 | 2 | 2.3 mm | 1.2 mm | 104.8 / 62.3 cm³ | 64.0 × 122.8 × 81.1 mm | 121.2 + 65.1 = 186.3 g | 4h 7m 19s | not run | not run | 3453.1 mm² missing, pockets | no |
| d13 | 3 | 2.4 mm | 1.3 mm | 109.6 / 62.8 cm³ | 64.0 × 124.1 × 81.1 mm | 126.3 + 65.7 = 192.0 g | 4h 13m 42s | 16.0× | 6.9 / 5.5 N | 759.4 mm² missing, pockets | no |
| r3e26 | 3 | 2.6 mm | 1.2 mm | 107.6 / 62.5 cm³ | 64.0 × 123.4 × 81.1 mm | 123.3 + 65.3 = 188.7 g | 4h 11m 13s | not run | not run | 4471.4 mm² missing, pockets | no |

Floor 1.0 mm (before: 2.0 mm), side walls 1.2 mm, lid walls 1.8 mm and lid top 3.6 mm in all variants. Lowest carrying and levering: 1–2 mm from the peak, lower of the meshes run.

**Verdict**

- d10 (dividers 1.0 mm) passes: lowest carrying 23.8x, levering 3.4 / 3.2 N, 175.40 g instead of 206.45 g
- d11 fails levering (3.1 / 2.4 N)
- d12 and d13 pass levering (6.8 / 5.1 N and 6.9 / 5.5 N) but their G-code has closed pockets in the plinth end walls; end walls of 2.3, 2.4 and 2.6 mm on the d12 box keep them.

| Pass rule | Condition |
|---|---|
| Carrying | lowest of LC3, LC4, LC4b, 'agreed' value, every mesh run: 3-5x aimed for; if no printable variant gets below 5x, the lightest one that passes wins |
| Levering | LC7 and LC8 limit force, 'agreed', every mesh run, >= 3.2 N (owner, 2026-12-01: about 2.9x one CPU of 1.1 N; the plan had 3.3 N) |
| Print | every wall >= 0.85 mm; no hole or closed pocket in the G-code that the STL does not have (src/gcode_holes.py), no slicer errors, no supports |
| Geometry | all 15 generator checks pass, unchanged |
| Winner | the variant with the least filament that passes everything |
| Lid | the lid is not load-tested (owner's rule); lid constants unchanged |

## Why 3–5× was not reached

- Carrying stays at 16-37x in every load-tested variant (dividers 1.0-1.3 mm), while levering reaches its rule first: d10 is at 3.2 N, d11 below it (2.4 N). Taking material from elsewhere is blocked by the generator's checks: side walls below 1.2 mm fail the CPU-vs-lid check, floors of 1.2-1.6 mm leave a non-watertight base; the floor is already 1.0 mm.

| | d10 (the box now) | Rule |
|---|---|---|
| Lowest carrying safety factor | 23.8× | 3–5× aimed for |
| Levering limit LC7 / LC8 | 3.4 / 3.2 N | ≥ 3.2 N |
| Movement of the levered divider top | 2.229 mm per N (LC7), 1.954 mm per N (LC8) | – |

## Deviations from the plan

- Floor 1.0 mm instead of the plan's 1.2 mm: with FLOOR 1.2, 1.4 or 1.6 the base STL is not watertight (zero-volume slivers where the side-wall tops meet the dividers); 1.0 passes all 15 checks.
- Side walls stay 1.2 mm instead of the plan's 0.85 mm: 0.85, 0.9 and 1.0 mm fail the check 'CPU pushed to either slot end vs lid + base' (the CPU's top corner touches the lid's ceiling chamfer in the end slots).
- Only d10 was run on the finer mesh; the other variants on the standard mesh (owner: standard mesh on the RTX 4090).
- Two extra rounds: round 2 (end walls 2.4 / 2.3 mm on d12) and round 3 (d13, end walls 2.6 mm on d12) looked for a printable 1.2 mm divider.
- Levering rule 3.2 N instead of the plan's 3.3 N (owner's choice after the results).
- The 3-5x band was not reached: levering limits first; d10's lowest carrying safety factor is 23.8x.

## Generator checks on the way (all 15 must pass)

| Change | Passed | Failed | Failing check |
|---|---|---|---|
| plan's option B: FLOOR 1.2, WALL 0.85, END_WALL 2.25 (dividers 1.0 / 1.1 / 1.2) | 13 | 2 | base not watertight; CPU vs lid 0.242 mm3 overlap |
| FLOOR 1.2 only (rest as on 2026-11-29) | 14 | 1 | base not watertight (zero-volume slivers at z = 61.2 mm) |
| WALL 0.85 only | 14 | 1 | CPU pushed to an end of slot 1 or 12 and lifted touches the lid ceiling chamfer: 0.242 mm3 |
| END_WALL 2.25 only | 15 | 0 | – |
| FLOOR 1.0, END_WALL 2.25 | 15 | 0 | – |
| FLOOR 1.4, END_WALL 2.25 | 14 | 1 | base not watertight |
| FLOOR 1.6, END_WALL 2.25 | 14 | 1 | base not watertight |
| WALL 0.9, END_WALL 2.25 | 14 | 1 | CPU vs lid: 0.166 mm3 |
| WALL 1.0, END_WALL 2.25 | 14 | 1 | CPU vs lid: 0.056 mm3 |

## Carrying cases, safety factor 1–2 mm from the peak (lower of the meshes run)

| Case | Before (until 2026-12-01) | d10 (the box now) | d11 | d12 | d13 |
|---|---|---|---|---|---|
| LC1 on a table | 43,333× | 78,000× | not run | not run | not run |
| LC2 bridged at both ends | 492× | 816× | not run | not run | not run |
| LC3 held by one end | 45.1× | 45.5× | 49.6× | 57.3× | 55.2× |
| LC4 standing on its end | 21.2× | 23.8× | 37.0× | 31.2× | 16.0× |
| LC4b lying on its long side | 152× | 119× | 145× | 152× | 134× |

- Meshes: Standard 1.5 / 0.6 mm for every load-tested variant; finer 1.2 / 0.45 mm for d10 only (owner: standard mesh on the RTX 4090). STL meshed by src/fea_mesh_stl.py (SUBDIV 2.0-4.0).
- LC1 and LC2 were run for the winner only (as for the earlier boxes, they are far from any limit).
- The value at the peak itself (a sharp corner where a divider meets the top of the side wall) changes with the mesh and does not decide; it is in the data file for every run.

## Stress pictures of the box now (standard mesh)

| Standing on its end (LC4) | Divider levered, 10 N (LC7) |
|---|---|
| ![LC4](images/stress_printed_sf3to5/LC4_base_on_end_cpus_on_rails.png) | ![LC7](images/stress_printed_sf3to5/LC7_base_divider_lever_10N.png) |

| One rail segment, 10 N (LC8) | Held by one end (LC3) |
|---|---|
| ![LC8](images/stress_printed_sf3to5/LC8_base_rail_segment_10N.png) | ![LC3](images/stress_printed_sf3to5/LC3_base_held_one_end.png) |

All seven cases: [`images/stress_printed_sf3to5/`](images/stress_printed_sf3to5/).

## Print check (G-code against the STL)

| Variant | Missing area, all layers | Largest in one layer | Layers with a gap over 2 mm² | End-wall strip: layers without infill (z 3–22 mm) | Verdict |
|---|---|---|---|---|---|
| d10 | 1.1 mm² | 0.54 mm² | 0 | 4 of 96 | no hole |
| d11 | 5.3 mm² | 1.62 mm² | 0 | 4 of 96 | no hole |
| d12 | 3459.7 mm² | 112.7 mm² | 32 | 34 of 96 | closed pockets |
| r2e24 | 3775.8 mm² | 124.07 mm² | 32 | 34 of 96 | closed pockets |
| r2e23 | 3453.1 mm² | 112.76 mm² | 32 | 34 of 96 | closed pockets |
| d13 | 759.4 mm² | 129.21 mm² | 22 | 9 of 96 | closed pockets |
| r3e26 | 4471.4 mm² | 147.06 mm² | 32 | 34 of 96 | closed pockets |

**Base**

- d12, r2e24, r2e23, r3e26 and d13: closed pockets about 1 mm wide inside the plinth's end-wall sections, in bands of layers (in d12: z 2.0-19.8 mm), the same kind as B2 and B3 of the safety-factor-15 study: the slicer prints four wall loops from the outside and one on the slot side, and the strip between them gets 15% gyroid that misses it in some layers.
- Closed on all sides, not a window through the wall.
- End walls of 2.3, 2.4 and 2.6 mm on the d12 box do not remove them (34 of 96 layers without infill in the strip, as d12); d10 and d11 have 4 of 96, like the box of 2026-11-29, and no pocket larger than 5.3 mm2 summed over all layers.
- Pass: no layer with a single gap over 2 mm2 (src/gcode_holes.py writes a picture for each such layer).
- Strip count: extrusion read from the G-code inside the strip from 1.45 mm behind the outer end face to 0.4 mm past the end wall's thickness, layers z 3-22 mm.

**Lid**

- d10 lid G-code against its STL (src/gcode_holes.py): 18.9 mm2 missing summed over 295 layers; 15.69 mm2 of it in one layer (z 2.8 mm, inside the 3.6 mm lid top, covered by the solid layers above), as specks along the walls, the largest 2.43 mm2; no window or pocket. Lid constants unchanged (the box of 2026-11-29: 18.0 mm2 summed, largest 1.2 mm2).

## Tip-over of the box now

| Load | Mass | Over a long edge | Over a short edge |
|---|---|---|---|
| closed, 12 CPUs | 1519 g | 39.2° | 56.9° |
| closed, empty | 175 g | 38.1° | 55.9° |
| base only, 12 CPUs | 1455 g | 39.9° | 57.6° |
| base only, empty | 111 g | 48.6° | 64.9° |
| base only, one CPU in an end slot | 223 g | 43.5° | 45.1° |

- Footprint 64.0 x 120.5 mm (the plinth). Uniform-solid centroids of base and lid; printed parts have sparse infill in the floor and lid top, which shifts these by a few millimetres at most.

## How it was run

```mermaid
flowchart LR
  A["Variant constants<br/>src/make_lga3647_box.py"] --> B["15 checks + STL"]
  B --> C["G-code<br/>Bambu Studio"]
  C --> D["Print check<br/>src/gcode_holes.py"]
  B --> E["STL mesh<br/>src/fea_mesh_stl.py"]
  C --> F["As-printed solve, cuDSS<br/>src/fea_solve.py with GCODE="]
  E --> F
  F --> G["Safety factors<br/>src/compare_printed_variants.py"]
  D --> H["Verdict"]
  G --> H
```

| | |
|---|---|
| Model | As printed: material from each variant's own G-code on a mesh of its own STL (src/fea_solve.py with GCODE=). Model mass within 0.54% of the slicer's for every run; true residual 6.7e-13 to 1.6e-08 (the largest: d12, LC7). |
| Meshes | Standard 1.5 / 0.6 mm for every load-tested variant; finer 1.2 / 0.45 mm for d10 only (owner: standard mesh on the RTX 4090). STL meshed by src/fea_mesh_stl.py (SUBDIV 2.0-4.0). |
| Print settings | Bambu Lab X2D, Generic PETG, 4 walls, 5 + 5 solid layers, 15% gyroid infill, 0.20 mm layers (filament and print time from Bambu Studio). Print time: base_print_time / lid_print_time = model time, *_total_time = Bambu Studio total time. |
| Machines | Own GPU only: one RTX 4090, cuDSS direct solve (the default), 2026-12-01. One job per variant and mesh (5 cases sharing one factorization): standard mesh 2 min 18 s (d10), 2 min 19 s (d11), 2 min 20 s (d12), 2 min 21 s (d13); d10 finer mesh 13 min 42 s; d10 LC1 + LC2 one extra standard job. Building, slicing, G-code checks and meshing on the Mac. |

Data: [`data/safety_factor_3_to_5_comparison.json`](data/safety_factor_3_to_5_comparison.json) · solver logs: [`data/solver_logs/safety_factor_3_to_5/`](data/solver_logs/safety_factor_3_to_5/) · previous study: [`safety-factor-15.md`](safety-factor-15.md) · this page is written by `src/build_safety_factor_3_to_5_doc.py`.
