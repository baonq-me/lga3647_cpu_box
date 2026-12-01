# Printing in PETG

![Filament per design, base and lid](images/print_filament.png)

| | |
|---|---|
| Source of every number | slicer output |
| Chart | drawn by `src/print_filament_chart.py` from [`data/thinner_walls_comparison.json`](data/thinner_walls_comparison.json) and [`data/safety_factor_15_comparison.json`](data/safety_factor_15_comparison.json) |
| Material | plain PETG: an electrical insulator, not an ESD-safe material ([note](#material-note)) |

## Orientation

| Part | On the bed | Supports |
|---|---|---|
| Base | upright, flat bottom on the bed | none |
| Lid | upside-down, top face on the bed (the STL is exported in this orientation) | none |

| Feature | Overhang |
|---|---|
| Fillets, chamfers, gussets | 45°, no overhang added |
| Divider window roof | 45° peak ending in a point, no bridge |
| Base walls | the slicer reports no overhang walls |
| Engraved lettering, 0.6 mm deep | the only overhang steeper than 45° |

## Creality Ender-3 V3 SE (Creality Print)

| Part | Time | Filament | Layers |
|---|---|---|---|
| Base | 10 h 51 m | 174.3 g | 299 |
| Lid | 3 h 34 m | 74.9 g | 208 |
| Both | 14 h 25 m | 249 g | |
| Against the unreinforced shape | +28 minutes | +3 g | |

> These figures are for the **earlier layout** (CPUs on their long edge, base 59.8 mm tall). The upright parts have not been sliced with Creality Print.

| Setting | Value |
|---|---|
| Nozzle | 0.4 mm |
| Layers | 0.20 mm |
| Walls | 4 |
| Infill | 15% |
| Nozzle temperature | 240 °C first layer / 235 °C |
| Bed | 70 °C |
| Supports | off |

## Bambu Lab X2D (Bambu Studio 2.9.2)

```mermaid
flowchart LR
    P["bambu_flatten_presets.py<br/>merge each system preset<br/>with its parents"] --> M["bambu_make_x2d_project.py<br/>base-only project,<br/>Bambu Studio command line"]
    M --> S["--slice<br/>as a check"]
    S --> F["models/lga3647_cpu_box.3mf<br/>(in the repository)"]
```

| | |
|---|---|
| Project | one X2D project, built by script and stored in `models/` |
| Preset step | the Bambu Studio command line does not resolve preset inheritance, so [`src/bambu_flatten_presets.py`](../src/bambu_flatten_presets.py) merges each system preset with its parents before it is loaded |

### Project in the repository

| | |
|---|---|
| File | [`models/lga3647_cpu_box.3mf`](../models/lga3647_cpu_box.3mf) |
| Holds | the current upright base on one plate: floor 1.0 mm, side walls 1.2 mm, end walls 2.25 mm, dividers 1.0 mm |
| Not in it | the lid |
| Built | 2026-12-01 by [`src/bambu_make_x2d_project.py`](../src/bambu_make_x2d_project.py) with Bambu Studio 2.9.2's command line (standard nozzles), then sliced with the same command line (`--slice`) as a check: 111.24 g, 3 h 57 m 13 s model time, 387 layers, the same as the load-test slice |
| Settings | Bambu Lab X2D 0.4 nozzle, Generic PETG @BBL X2D 0.4 nozzle, 4 walls, 5 + 5 solid layers, 15% gyroid infill, 0.20 mm layers: the settings of the load test |
| Opened | not yet opened in the Bambu Studio window (the base of 2026-11-29 was re-saved from it) |
| Before | the file held the base of the earlier layout with the stock presets (2 walls, 15% grid infill) |

### Settings

| Setting | Value | Stock preset value |
|---|---|---|
| Printer preset | Bambu Lab X2D 0.4 nozzle, standard nozzles | |
| Process preset | 0.20mm Standard @BBL X2D | |
| Filament preset | Generic PETG @BBL X2D 0.4 nozzle | |
| Plate | Textured PEI Plate | |
| Nozzle temperature | 255 °C | same |
| Bed temperature | 70 °C | same |
| Maximum volumetric speed | 12 mm³/s | same |
| Wall loops | **4** | 2 |
| Top / bottom shell layers | **5 / 5** | 5 / 3 |
| Sparse infill | **15% gyroid** | 15% grid |
| Supports | off | off |
| Brim | **off** | preset default |
| Prime tower | **off** | on |

### Slicing results, upright layout

Sliced by [`src/slice_print_variants.py`](../src/slice_print_variants.py) with the settings above.

| Design | Base time | Base | Base layers | Lid time | Lid | Lid layers |
|---|---|---|---|---|---|---|
| **Since 2026-12-01**: floor 1.0, side walls 1.2, end walls 2.25, dividers 1.0, lid walls 1.8 mm | 4 h 2 m 22 s | 111.2 g, 36.42 m | 387 | 1 h 48 m 19 s | 64.2 g, 21.00 m | 295 |
| 2026-11-29: side walls 1.2, end walls 2.4, dividers 1.4, lid walls 1.8 mm | 4 h 37 m 59 s | 139.5 g, 45.67 m | 392 | 1 h 51 m 11 s | 66.9 g, 21.91 m | 300 |
| 2026-11-28: side walls 1.8, end walls 3.0 mm | 5 h 2 m 35 s | 167.2 g | 392 | 2 h 6 m 17 s | 86.4 g | 300 |
| 3.0 mm floor and walls (until 2026-11-28) | 5 h 31 m 39 s | 186.3 g | 397 | 2 h 11 m 15 s | 89.7 g | 305 |

Slicer errors for the current design: none.

## Material note

| Property | Plain PETG |
|---|---|
| Electrical | insulator |
| ESD-safe | no |
