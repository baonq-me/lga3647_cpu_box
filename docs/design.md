# Design

Source: [`src/make_lga3647_box.py`](../src/make_lga3647_box.py). Units are millimetres. Axes: x = CPU long edge, y = stacking direction, z = up.

## CPU

Dimensions from Intel's package mechanical drawing (TMSDG 616776, Appendix B), worst case:

| | |
|---|---|
| Substrate | 76.0 × 56.5 mm, +0.07 |
| Thickness, lands to top of heat spreader | 5.525 ± 0.269 mm |
| Land-side components | up to 1.219 mm high, inside \|x\| < 15 mm and 18–38.5 mm above the lower edge |
| Mass used for loads | 112 g |

A simplified solid model of one CPU is in [`models/lga3647_cpu_model.stl`](../models/lga3647_cpu_model.stl), written by [`src/make_lga3647_cpu.py`](../src/make_lga3647_cpu.py): 76.0 × 56.5 mm, 5.525 mm from the lands to the top of the heat spreader, land-side components 1.219 mm high, 6.744 mm in total. The heat-spreader outline, the edge notches and the component layout are simplified, and the contact lands are not modelled. It is exported lying flat, heat spreader up.

## Box

| Parameter | Value |
|---|---|
| Slots | 12 |
| Pitch | 10.0 mm = 6.4 gap + 2.0 rail + 1.6 divider |
| Slot length | 76.87 mm (0.8 mm longer than the CPU) |
| Clearance on CPU thickness | 0.61 mm at maximum thickness |
| Floor, walls | 3.0 mm |
| Side walls | 44.0 mm above the floor, so the CPU ends stay exposed for gripping |
| Dividers and end walls | 56.8 mm above the floor |
| Plinth (lid seat) | 22.0 mm high |
| Lid | walls 2.4 mm, top 3.6 mm, 0.3 mm clearance to the base, 0.2 mm gap to the divider tops |
| Closed size | 88.3 × 129.8 × 63.6 mm, 0.73 L |

![Close-up of the slots](images/renders/lga3647_cpu_box_07_closeup_slots.png)

## How a CPU is held

- The CPU stands on its long edge. The heat-spreader side rests against the flat face of a divider.
- The land side touches only rails: a 1.5 mm-high rail along the floor and two short segments near the top, at 21–29 mm from the centre on each side. The contact lands and the land-side components do not touch the wall.
- Each divider has a window, and the end wall a pocket, over the land-side component area, so the components stay clear when a CPU is tilted during removal.
- The lid is telescoping: it slides over the upper body and sits on the plinth. Ridges on the base side walls and grooves in the lid form a detent.
- The base is marked on the plinth with the direction the heat spreaders face; the lid top is marked `LGA3647 x12`.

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
10. Component keep-in clear of the top rail segments (6.0 mm).
11–14. Each STL is watertight, a single body, and fits a 220 mm bed.

## Reinforcement constants

Set from the simulation results ([simulation.md](simulation.md)); a value of 0 switches the feature off.

| Constant | Value | Feature |
|---|---|---|
| `LID_TOP` | 3.6 | lid top thickness (was 3.0) |
| `LID_CHAMFER` | 1.5 | 45° chamfer between lid ceiling and lid walls, all round |
| `LID_GUSSET` | 3.0 | deeper 45° gusset along the two long ceiling corners |
| `BASE_TOP_CHAMFER` | 1.6 | matching chamfer on the top outer edge of the base end walls |
| `SHOULDER_FILLET` | 1.0 | 45° fillet where the upper walls rise from the plinth |
| `LEAD_IN` | 1.2 | lid rim lead-in chamfer, clears the shoulder fillet |
| `ROOT_FILLET` | 1.2 | fillet joining each divider to the side walls, land side only, 0.8 mm clear of the land plane |

![Before and after cross-sections](images/reinforcement_before_after_sections.png)

## Renders

All views are in [`images/renders/`](images/renders/), produced by [`src/render_box.py`](../src/render_box.py). [`models/lga3647_cpu_box_with_cpus_3d.glb`](../models/lga3647_cpu_box_with_cpus_3d.glb) is the same scene as a 3D file.
