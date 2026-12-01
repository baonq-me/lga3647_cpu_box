# Design

![All views of the upright box](images/renders/lga3647_cpu_box_all_angles.png)

| | |
|---|---|
| Source | [`src/make_lga3647_box.py`](../src/make_lga3647_box.py) |
| Units | millimetres |
| Axes | x = CPU short edge · y = stacking direction · z = up = CPU long edge |
| CPU orientation | upright, standing on a short edge |

![Dimensions of a divider and of one slot pitch](images/design_dimensions.png)

Drawn by [`src/design_dimensions_figure.py`](../src/design_dimensions_figure.py) from the generator's constants.

## Versions

| Upright (current) | Earlier layout |
|---|---|
| <img src="images/renders/lga3647_cpu_box_01_front_right.png" width="380" alt="Upright box"> | <img src="images/renders/earlier_layout/lga3647_cpu_box_01_front_right.png" width="380" alt="Earlier layout"> |

Both versions hold 12 CPUs with the same slot cross-section and lid fit.

| | Upright (current) | Earlier layout |
|---|---|---|
| Files | `models/lga3647_cpu_box_base.stl`, `models/lga3647_cpu_box_lid.stl`, `models/lga3647_cpu_box.3mf` | `models/earlier_layout/` |
| CPU stands on | a short edge | a long edge |
| Pitch | 9.4 mm | 10.0 mm |
| Closed size | 64.0 × 120.5 × 81.1 mm (narrower, taller) | 88.3 × 129.8 × 63.6 mm |
| Floor and walls | see the wall history below | 3.0 mm, with the reinforcement described below |
| Side walls | 60 mm high: the top 16 mm of each CPU's side edges stay free to grip | |
| Simulation | base load-tested as printed ([safety-factor-3-to-5.md](safety-factor-3-to-5.md); earlier versions: [safety-factor-15.md](safety-factor-15.md), [as-printed-simulation.md](as-printed-simulation.md), [thinner-walls report](html/lga3647_cpu_box_thinner_walls_report.html)) | solid plastic only ([simulation.md](simulation.md)) |
| X2D project | | base with Bambu Studio's stock settings (2 walls, 15% grid infill) |
| Generator | what `src/make_lga3647_box.py` builds | files of commit `7bfef2d`; `git checkout 7bfef2d -- src/make_lga3647_box.py` restores the generator that builds them |

### Wall history of the upright box

```mermaid
flowchart LR
    A["Upright<br/>all walls 3.0 mm"] -->|2026-11-28| B["Floor 2.0<br/>side walls 1.8<br/>end walls 3.0<br/>dividers 1.6<br/>lid walls 2.4"]
    B -->|2026-11-29| C["Floor 2.0<br/>side walls 1.2<br/>end walls 2.4<br/>dividers 1.4<br/>lid walls 1.8"]
    C -->|2026-12-01| D["Current<br/>floor 1.0<br/>side walls 1.2<br/>end walls 2.25<br/>dividers 1.0<br/>lid walls 1.8"]
```

| Part (mm) | All 3.0 mm (until 2026-11-28) | 2026-11-28 | 2026-11-29 | Since 2026-12-01 |
|---|---|---|---|---|
| Floor | 3.0 | 2.0 | 2.0 | 1.0 |
| Side walls | 3.0 | 1.8 | 1.2 | 1.2 |
| End walls | 3.0 | 3.0 | 2.4 | 2.25 |
| Dividers | not listed | 1.6 (pitch 10.0) | 1.4 (pitch 9.8) | 1.0 (pitch 9.4) |
| Lid walls | not listed | 2.4 | 1.8 | 1.8 |
| Source | | | [safety-factor-15.md](safety-factor-15.md) | [safety-factor-3-to-5.md](safety-factor-3-to-5.md) |

Why the end walls are thicker than the side walls:

| End wall | Behind the 1.4 mm relief recess of the last slot | Result |
|---|---|---|
| 2.4 mm | 1.0 mm (two printed lines) | printed |
| 2.25 mm | 0.85 mm (two printed lines, the generator's minimum) | printed (G-code check of 2026-12-01) |
| 1.8 mm | 0.4 mm | the slicer printed a hole there |

## CPU

| Dimension (Intel TMSDG 616776, Appendix B, worst case) | Value |
|---|---|
| Substrate | 76.0 × 56.5 mm, +0.07 |
| Thickness, lands to top of heat spreader | 5.525 ± 0.269 mm |
| Land-side components | up to 1.219 mm high |
| Land-side component zone in the box | inside \|x\| < 10.25 mm, 23–53 mm above the lower edge (a 30 × 20.5 mm zone centred on the package) |
| Mass used for loads | 112 g |

Simplified solid model: [`models/lga3647_cpu_model.stl`](../models/lga3647_cpu_model.stl), written by [`src/make_lga3647_cpu.py`](../src/make_lga3647_cpu.py).

| Modelled | Simplified or left out |
|---|---|
| 76.0 × 56.5 mm substrate | heat-spreader outline (simplified) |
| 5.525 mm, lands to top of heat spreader | edge notches (simplified) |
| land-side components 1.219 mm high | component layout (simplified) |
| 6.744 mm in total | contact lands (not modelled) |
| exported lying flat, heat spreader up | |

## Box

![Close-up of the slots](images/renders/lga3647_cpu_box_07_closeup_slots.png)

| Parameter | Value |
|---|---|
| Slots | 12 |
| Pitch | 9.4 mm = 6.4 gap + 2.0 rail + 1.0 divider (1.4 mm dividers, 9.8 mm pitch until 2026-12-01; 1.6 mm, 10.0 mm until 2026-11-29) |
| Slot length | 57.37 mm (0.8 mm longer than the CPU's short edge) |
| Clearance on CPU thickness | 0.61 mm at maximum thickness |
| Floor, walls | floor 1.0 mm, side walls 1.2 mm, end walls 2.25 mm (2.0 / 1.2 / 2.4 mm until 2026-12-01, 2.0 / 1.8 / 3.0 mm until 2026-11-29, all 3.0 mm until 2026-11-28) |
| Side walls | 60.0 mm above the floor, so the top 16 mm of each CPU's side edges stay exposed for gripping |
| Dividers and end walls | 76.3 mm above the floor (0.23 mm above the tallest CPU); above the side walls the dividers are 42 mm wide |
| Plinth (lid seat) | 22.0 mm high |
| Lid | walls 1.8 mm (2.4 mm until 2026-11-29), top 3.6 mm, 0.3 mm clearance to the base, 0.2 mm gap to the divider tops |
| Closed size | 64.0 × 120.5 × 81.1 mm, 0.63 L |

## How a CPU is held

![Cutaway of the closed box](images/renders/lga3647_cpu_box_08_closed_cutaway.png)

| Feature | What it is | Reason |
|---|---|---|
| Upright stance | CPU stands on a short edge; heat-spreader side rests on the flat face of a divider | |
| Bottom rail | 1.5 mm high, along the floor, land side | land side touches only rails |
| Top rail segments | two short segments near the top, 12.5–19.5 mm from the centre on each side | contact lands and land-side components do not touch the wall |
| Divider window / end-wall pocket | over the land-side component area; 22.5 mm wide, starts 21 mm above the slot floor | components stay clear when a CPU is tilted during removal |
| Window roof | rises at 45° from 58.5 mm to a point at 69.75 mm | the printer has no bridge to span |
| Window shoulder | at 58 mm | the lowest that passes check 7 |
| Telescoping lid | slides over the upper body, sits on the plinth | |
| Detent | ridges on the base side walls, grooves in the lid | |
| Lettering | lid top: `LGA3647 x12`; base: none | |

## Checks run by the generator

Every run prints 15 checks and exits non-zero if one fails.

| | |
|---|---|
| Method | exact booleans (manifold3d) |
| Counts as no overlap | overlap volume under 1e-6 mm³ |

| # | Check | Pair |
|---|---|---|
| 1 | all 12 slots, pressed against either face, whole insertion path in 1 mm steps | CPU ↔ base |
| 2 | seated and lifted to the lid ceiling | CPU ↔ base + closed lid |
| 3 | closed: only the detent ridges interfere | lid ↔ base |
| 4 | without the detent ridges: no overlap (covers fillets, chamfers, gussets) | lid ↔ base |
| 5 | CPU pushed to either end of its slot | CPU ↔ lid + base |
| 6 | clear of the wall when seated (0.78 mm margin) | components ↔ wall |
| 7 | CPU lifted and tilted fully toward the land side | components ↔ base |
| 8 | through the window, same tilt | components ↔ neighbouring CPU |
| 9 | slot clearance on thickness (0.61 mm) | CPU ↔ slot |
| 10 | component keep-in clear of the top rail segments (2.2 mm) | components ↔ rails |
| 11 | thinnest wall printable: side wall, end wall behind the relief recess, floor (at least 0.85 mm) | base ↔ slicer |
| 12–15 | each STL watertight, a single body, fits a 220 mm bed | base, lid |

## Reinforcement constants

![Before and after cross-sections](images/reinforcement_before_after_sections.png)

Set from the simulation results ([simulation.md](simulation.md)). A value of 0 switches the feature off.

| Constant | Value | Feature |
|---|---|---|
| `LID_TOP` | 3.6 | lid top thickness (was 3.0) |
| `LID_CHAMFER` | 1.5 | 45° chamfer between lid ceiling and lid walls, all round |
| `LID_GUSSET` | = `WALL` (1.2) | 45° gusset along the two long ceiling corners; as deep as the wall is thick so the CPUs stay clear |
| `BASE_TOP_CHAMFER` | 1.6 | matching chamfer on the top outer edge of the base end walls |
| `SHOULDER_FILLET` | 1.0 | 45° fillet where the upper walls rise from the plinth |
| `LEAD_IN` | 1.2 | lid rim lead-in chamfer, clears the shoulder fillet |
| `ROOT_FILLET` | 1.2 | fillet joining each divider to the side walls, land side only, 0.8 mm clear of the land plane |

| `LID_GUSSET` | Until | Note |
|---|---|---|
| 3.0 | 2026-11-28 | |
| 1.8 | 2026-11-29 | |
| 1.2 | current | lies inside the 1.5 mm `LID_CHAMFER`, adds nothing |

| Effect of the reinforcement (earlier layout) | |
|---|---|
| Outer footprint | unchanged |
| Slots | unchanged |
| Height | +0.6 mm |

## Renders

| | |
|---|---|
| All views | [`images/renders/`](images/renders/) |
| Made by | [`src/render_box.py`](../src/render_box.py) |
| Same scene in 3D | [`models/lga3647_cpu_box_with_cpus_3d.glb`](../models/lga3647_cpu_box_with_cpus_3d.glb) |
