# Design

Source: [`src/make_lga3647_box.py`](../src/make_lga3647_box.py). Units are millimetres. Axes: x = CPU short edge, y = stacking direction, z = up = CPU long edge. The CPUs stand upright on a short edge.

## Versions

Two versions are in the repository; both hold 12 CPUs with the same slot cross-section and lid fit (pitch 9.8 mm upright, 10.0 mm in the earlier layout).

- **Upright (current)**, `models/lga3647_cpu_box_base.stl`, `models/lga3647_cpu_box_lid.stl`, `models/lga3647_cpu_box.3mf`: CPUs stand on a short edge, so the box is narrower (64.0 mm) and taller (82.1 mm). Side walls are 60 mm high so the top 16 mm of each CPU's side edges stay free to grip. Since 2026-11-29: floor 2.0 mm, side walls 1.2 mm, end walls 2.4 mm, dividers 1.4 mm, lid walls 1.8 mm ([safety-factor-15.md](safety-factor-15.md)); 2026-11-28: side walls 1.8 mm, end walls 3.0 mm, dividers 1.6 mm, lid walls 2.4 mm; all walls 3.0 mm before. The end walls are thicker than the side walls because the last slot's 1.4 mm relief recess goes into one of them: 2.4 mm leaves 1.0 mm behind it (two printed lines); at 1.8 mm it left 0.4 mm and the slicer printed a hole there. This is what `src/make_lga3647_box.py` builds. The base was load-tested as printed ([safety-factor-15.md](safety-factor-15.md); earlier versions: [as-printed-simulation.md](as-printed-simulation.md), thinner-walls report).
- **Earlier layout**, `models/earlier_layout/`: CPUs stand on a long edge (88.3 × 129.8 × 63.6 mm closed), 3.0 mm floor and walls, with the reinforcement described below. Simulated in solid plastic only ([simulation.md](simulation.md)); the X2D project holds the base with Bambu Studio's stock settings (2 walls, 15% grid infill). The files are those of commit `7bfef2d`; `git checkout 7bfef2d -- src/make_lga3647_box.py` restores the generator that builds them.

## CPU

Dimensions from Intel's package mechanical drawing (TMSDG 616776, Appendix B), worst case:

| | |
|---|---|
| Substrate | 76.0 × 56.5 mm, +0.07 |
| Thickness, lands to top of heat spreader | 5.525 ± 0.269 mm |
| Land-side components | up to 1.219 mm high; in the box, inside \|x\| < 10.25 mm and 23–53 mm above the lower edge (a 30 × 20.5 mm zone centred on the package) |
| Mass used for loads | 112 g |

A simplified solid model of one CPU is in [`models/lga3647_cpu_model.stl`](../models/lga3647_cpu_model.stl), written by [`src/make_lga3647_cpu.py`](../src/make_lga3647_cpu.py): 76.0 × 56.5 mm, 5.525 mm from the lands to the top of the heat spreader, land-side components 1.219 mm high, 6.744 mm in total. The heat-spreader outline, the edge notches and the component layout are simplified, and the contact lands are not modelled. It is exported lying flat, heat spreader up.

## Box

| Parameter | Value |
|---|---|
| Slots | 12 |
| Pitch | 9.8 mm = 6.4 gap + 2.0 rail + 1.4 divider (1.6 mm dividers, 10.0 mm pitch until 2026-11-29) |
| Slot length | 57.37 mm (0.8 mm longer than the CPU's short edge) |
| Clearance on CPU thickness | 0.61 mm at maximum thickness |
| Floor, walls | floor 2.0 mm, side walls 1.2 mm, end walls 2.4 mm (1.8 / 3.0 mm until 2026-11-29, all 3.0 mm until 2026-11-28) |
| Side walls | 60.0 mm above the floor, so the top 16 mm of each CPU's side edges stay exposed for gripping |
| Dividers and end walls | 76.3 mm above the floor (0.23 mm above the tallest CPU); above the side walls the dividers are 42 mm wide |
| Plinth (lid seat) | 22.0 mm high |
| Lid | walls 1.8 mm (2.4 mm until 2026-11-29), top 3.6 mm, 0.3 mm clearance to the base, 0.2 mm gap to the divider tops |
| Closed size | 64.0 × 125.2 × 82.1 mm, 0.66 L |

![Close-up of the slots](images/renders/lga3647_cpu_box_07_closeup_slots.png)

## How a CPU is held

- The CPU stands upright on a short edge. The heat-spreader side rests against the flat face of a divider.
- The land side touches only rails: a 1.5 mm-high rail along the floor and two short segments near the top, at 12.5–19.5 mm from the centre on each side. The contact lands and the land-side components do not touch the wall.
- Each divider has a window, and the end wall a pocket, over the land-side component area, so the components stay clear when a CPU is tilted during removal. The window is 22.5 mm wide and starts 21 mm above the slot floor; its roof rises at 45° from 58.5 mm to a point at 69.75 mm, so the printer has no bridge to span. A shoulder at 58 mm is the lowest that passes check 7.
- The lid is telescoping: it slides over the upper body and sits on the plinth. Ridges on the base side walls and grooves in the lid form a detent.
- The lid top is marked `LGA3647 x12`. The base carries no lettering.

![Cutaway of the closed box](images/renders/lga3647_cpu_box_08_closed_cutaway.png)

## Checks run by the generator

Every run prints 14 checks and exits non-zero if one fails. Solids are intersected with exact booleans (manifold3d); an overlap volume under 1e-6 mm³ counts as none.

1. CPU against the base in all 12 slots, pressed against either face of the slot, over the whole insertion path in 1 mm steps.
2. CPU against base and closed lid, seated and lifted to the lid ceiling.
3. Lid against base when closed: only the detent ridges interfere.
4. Lid against base without the detent ridges: no overlap (covers the fillets, chamfers and gussets).
5. CPU pushed to either end of its slot against lid and base.
6. Land-side components clear the wall when seated (0.78 mm margin).
7. Land-side components against the base with the CPU lifted and tilted fully toward the land side.
8. Land-side components against the neighbouring CPU through the window, same tilt.
9. Slot clearance on thickness (0.61 mm).
10. Component keep-in clear of the top rail segments (2.2 mm).
11–14. Each STL is watertight, a single body, and fits a 220 mm bed.

## Reinforcement constants

Set from the simulation results ([simulation.md](simulation.md)); a value of 0 switches the feature off.

| Constant | Value | Feature |
|---|---|---|
| `LID_TOP` | 3.6 | lid top thickness (was 3.0) |
| `LID_CHAMFER` | 1.5 | 45° chamfer between lid ceiling and lid walls, all round |
| `LID_GUSSET` | = `WALL` (1.2) | 45° gusset along the two long ceiling corners, as deep as the wall is thick so the CPUs stay clear; 3.0 until 2026-11-28, 1.8 until 2026-11-29; at 1.2 it lies inside the 1.5 mm `LID_CHAMFER` and adds nothing |
| `BASE_TOP_CHAMFER` | 1.6 | matching chamfer on the top outer edge of the base end walls |
| `SHOULDER_FILLET` | 1.0 | 45° fillet where the upper walls rise from the plinth |
| `LEAD_IN` | 1.2 | lid rim lead-in chamfer, clears the shoulder fillet |
| `ROOT_FILLET` | 1.2 | fillet joining each divider to the side walls, land side only, 0.8 mm clear of the land plane |

![Before and after cross-sections](images/reinforcement_before_after_sections.png)

With the reinforcement the outer footprint and the slots stayed the same and the box became 0.6 mm taller (earlier layout).

## Renders

All views are in [`images/renders/`](images/renders/), produced by [`src/render_box.py`](../src/render_box.py). [`models/lga3647_cpu_box_with_cpus_3d.glb`](../models/lga3647_cpu_box_with_cpus_3d.glb) is the same scene as a 3D file.
