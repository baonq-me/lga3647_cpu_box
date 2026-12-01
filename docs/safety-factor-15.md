# Thinner again: safety factor about 15×

![Load tests of B2d14 and of every variant](images/load_tests_sf15.png)

| | |
|---|---|
| Comparison of | 2026-11-29 |
| Goal | Less filament: the printed base may drop from a carrying safety factor of 51.6x to about 15x. |
| Method | Four variants were built, sliced and load-tested as printed on two meshes |
| Outcome | the lightest one that passes every rule became the box in `models/` |

![Filament per design](images/print_filament.png)

## Variants and verdict

| Variant | Side / end walls | Dividers | Lid walls | Base / lid STL | Closed box | Filament (slicer) | Lowest carrying | Lever divider (LC7) | Lever rail (LC8) | Passes |
|---|---|---|---|---|---|---|---|---|---|---|
| Before (until 2026-11-29) | 1.8 / 3.0 mm | 1.6 mm | 2.4 mm | 148.7 / 80.4 cm³ | 66.4 × 129.8 × 82.1 mm | 167.2 + 86.4 = 253.6 g | 51.6× | 10.8 N | 8.4 N | yes |
| B1 | 1.2 / 2.4 mm | 1.6 mm | 1.8 mm | 128.3 / 64.9 cm³ | 64.0 × 127.4 × 82.1 mm | 149.3 + 67.8 = 217.2 g | 48.3× | 14.2 N | 11.7 N | yes |
| B2 | 1.2 / 2.4 mm | 1.2 mm | 1.8 mm | 112.8 / 63.0 cm³ | 64.0 × 123.0 × 82.1 mm | 130.1 + 66.0 = 196.1 g | 43.7× | 6.8 N | 4.8 N | no |
| B3 | 1.2 / 2.4 mm | 1.2 mm | 1.2 mm | 107.9 / 49.6 cm³ | 62.8 × 121.8 × 82.1 mm | 125.8 + 49.9 = 175.7 g | 22.7× | 6.6 N | 4.7 N | no |
| **B2d14 (the box 2026-11-29 to 2026-12-01)** | 1.2 / 2.4 mm | 1.4 mm | 1.8 mm | 120.6 / 64.0 cm³ | 64.0 × 125.2 × 82.1 mm | 139.5 + 66.9 = 206.4 g | 21.2× | 9.2 N | 7.5 N | yes |
| B3d14 (tested afterwards, not adopted) | 1.2 / 2.4 mm | 1.4 mm | 1.2 mm | 115.6 / 50.5 cm³ | 62.8 × 124.0 × 82.1 mm | 134.9 + 50.7 = 185.7 g | 42.1× | 7.7 N | 7.2 N | yes |

Floor 2.0 mm and lid top 3.6 mm in all.

**Verdict**

- B1 passes (lowest carrying 48.3x, levering 14.2 / 11.7 N)
- B2 and B3 fail only the 5 N rail-levering rule (4.8 and 4.7 N)
- B2 with 1.4 mm dividers (B2d14) passes (lowest carrying 21.2x, levering 9.2 / 7.5 N) and is lighter than B1, so it is the new box.
- Tested afterwards on request: B3 with 1.4 mm dividers and a 1.0 mm lid lead-in (B3d14) also passes (lowest carrying 42.1x, levering 7.7 / 7.2 N) at 185.7 g; it is not adopted until one lid is test-printed (1.2 mm lid walls, 0.2 mm rim, no rim at the corners).

| Pass rule | Condition |
|---|---|
| Carrying | lowest of LC3, LC4, LC4b, 'agreed' value, both meshes, >= 15x |
| Levering | LC7 and LC8 limit force, 'agreed', both meshes, >= 5 N (one CPU weighs 1.1 N) |
| Print | no hole in the G-code that the STL does not have (src/gcode_holes.py), no slicer errors, no supports |
| Winner | the variant with the least filament that passes everything |
| Lid | the lid is not load-tested (owner's rule); lid changes rest on the generator's geometry checks |

| Extra variant | How it came about | Status |
|---|---|---|
| B2d14 | not one of the three planned variants: the plan named it as the fallback if B2 failed only on levering, which is what happened | the box from 2026-11-29 to 2026-12-01 ([safety-factor-3-to-5.md](safety-factor-3-to-5.md)) |
| B3d14 (B3 with 1.4 mm dividers, lid lead-in 1.0 mm) | tested afterwards on request: it passes and is lighter | waits for a test print of the lid: its 1.2 mm lid walls leave a 0.2 mm rim and no rim at the four corners |

Report: [`html/lga3647_cpu_box_lighter_option_and_queue_fix_report.html`](html/lga3647_cpu_box_lighter_option_and_queue_fix_report.html).

## Carrying cases, safety factor 1–2 mm from the peak (lower of both meshes)

| Case | Before (until 2026-11-29) | B1 | B2 | B3 | B2d14 (the box 2026-11-29 to 2026-12-01) | B3d14 (tested afterwards, not adopted) |
|---|---|---|---|---|---|---|
| LC1 on a table | 41,000× | not run | not run | not run | 43,333× | 164,000× |
| LC2 bridged at both ends | 915× | not run | not run | not run | 492× | 563× |
| LC3 held by one end | 51.6× | 48.3× | 44.4× | 41.2× | 45.1× | 42.1× |
| LC4 standing on its end | 69.9× | 105× | 43.7× | 22.7× | 21.2× | 67.7× |
| LC4b lying on its long side | 153× | 130× | 123× | 142× | 152× | 145× |

- LC1 and LC2 were run for the winner only (as for the earlier box, they are far from any limit).
- The value at the peak itself (a sharp corner where a divider meets the top of the side wall) changes with the mesh and does not decide; it is in the data file for every run.

**Safety factor**

- Against 39 MPa von Mises along the beads and 16.4 MPa tension across layers and across beads, in solid plastic, elements touching a support left out.
- 'corner' uses the largest value anywhere (at a sharp corner, mesh-dependent)
- 'agreed' uses the largest value 1-2 mm from the place of the finer mesh's peak, where the two meshes usually agree (src/compare_printed_variants.py).
- LC7 and LC8 are given as the force at which a limit is reached (10 N x factor; linear).

## Stress pictures of B2d14 (standard mesh)

| Standing on its end (LC4) | Divider levered, 10 N (LC7) |
|---|---|
| ![LC4](images/stress_printed_sf15/LC4_base_on_end_cpus_on_rails.png) | ![LC7](images/stress_printed_sf15/LC7_base_divider_lever_10N.png) |

| One rail segment, 10 N (LC8) | Held by one end (LC3) |
|---|---|
| ![LC8](images/stress_printed_sf15/LC8_base_rail_segment_10N.png) | ![LC3](images/stress_printed_sf15/LC3_base_held_one_end.png) |

All seven cases: [`images/stress_printed_sf15/`](images/stress_printed_sf15/).

## Print check (G-code against the STL)

| Variant | Missing area, summed over all layers | Largest in one layer |
|---|---|---|
| B1 | 378.9 mm² | 1.98 mm² |
| B2 | 3652.4 mm² | 124.07 mm² |
| B3 | 1591.2 mm² | 53.88 mm² |
| B2d14 | 24.4 mm² | 7.04 mm² |
| B3d14 | 1080.9 mm² | 91.27 mm² |

**Base**

- B2 and B3: unfilled pockets about 1 mm wide inside the plinth's end-wall section (z 4.6-19.8 mm, in bands): the 4.5 mm section leaves a narrow middle strip that the slicer fills with 15% gyroid, which misses it in some layers.
- Closed on all sides, not a window through the wall; the as-printed model labels them as gaps.
- Thicker end walls (2.5, 2.6 mm) made them larger.
- B1 and B2d14: none (largest single layer 2.0 and 7.0 mm2).
- B3d14: the same plinth pockets as B3 plus a closed strip about 1 mm wide along the +y end in the top floor layers (z 1.6-2.0 mm, up to 91 mm2 per layer); its lid: 7.5 mm2 summed, no hole.

**Lid**

- B2d14 lid G-code against its STL (src/gcode_holes.py): 18.0 mm2 missing summed over 300 layers, largest gap 1.2 mm2; no hole.
- The lid is not load-tested; its 1.8 mm walls rest on this check and the generator's geometry checks.
- B3's lid (LID_WALL 1.2 = LEAD_IN 1.2) has a zero-thickness rim edge at the bottom of the lead-in chamfer; it passed the generator's checks only because coincident vertices were not merged. Not relevant to the winner (lid walls 1.8 mm).

## Tip-over of B2d14

| Load | Mass | Over a long edge | Over a short edge |
|---|---|---|---|
| closed, 12 CPUs | 1550 g | 38.7° | 57.4° |
| closed, empty | 206 g | 39.0° | 57.7° |
| base only, 12 CPUs | 1484 g | 39.4° | 58.1° |
| base only, empty | 140 g | 48.6° | 65.7° |
| base only, one CPU in an end slot | 252 g | 43.7° | 48.7° |

## How it was run

```mermaid
flowchart LR
  A["Variant constants<br/>src/make_lga3647_box.py"] --> B["STL"]
  B --> C["G-code<br/>Bambu Studio"]
  C --> D["Print check<br/>src/gcode_holes.py"]
  B --> E["STL mesh, two sizes<br/>src/fea_mesh_stl.py"]
  C --> F["As-printed solve<br/>src/fea_solve.py with GCODE="]
  E --> F
  F --> G["Safety factors<br/>src/compare_printed_variants.py"]
  D --> H["Verdict"]
  G --> H
```

| | |
|---|---|
| Model | As printed: material from each variant's own G-code on a mesh of its own STL (src/fea_solve.py with GCODE=). Model mass within 0.18% of the slicer's for every run; true residual 0.57-2.0e-8. |
| Meshes | Standard 1.5 / 0.6 mm and finer 1.2 / 0.45 mm, STL meshed by src/fea_mesh_stl.py (SUBDIV 2.0-3.5). |
| Print settings | Bambu Lab X2D, Generic PETG, 4 walls, 5 + 5 solid layers, 15% gyroid infill, 0.20 mm layers (filament and print time from Bambu Studio). |
| Machines | Own GPUs only: one RTX 4090 and one RTX PRO 6000 Blackwell (96 GB, two runs at a time), 2026-11-29 00:00-01:40; 30 comparison runs + 10 for B2d14 + LC1/LC2 of the winner; B3d14 (12 runs) 02:07-02:30 with the fixed job queue. |
| Check run | Before its results counted, the RTX PRO 6000 solved LC3 of the box of 2026-11-28 (standard mesh): peak stresses, deflection and model mass identical to the RTX 4090's published result to the printed digits; true residual 1.9e-8. |

Data: [`data/safety_factor_15_comparison.json`](data/safety_factor_15_comparison.json) · solver logs: [`data/solver_logs/safety_factor_15/`](data/solver_logs/safety_factor_15/) · plan: [`html/lga3647_cpu_box_safety_factor_15_plan.html`](html/lga3647_cpu_box_safety_factor_15_plan.html) · this page is written by `src/build_safety_factor_15_doc.py`.
