# Printing in PETG

All numbers are slicer output. Nothing has been printed.

## Orientation

- Base: upright, flat bottom on the bed.
- Lid: upside-down, top face on the bed (the STL is exported in this orientation).
- No supports. The fillets, chamfers and gussets are 45° and add no overhangs. The roof of each divider window is a 45° peak ending in a point, with no bridge; the slicer reports no overhang walls in the base. The only overhang steeper than 45° is the 0.6 mm-deep engraved lettering.

## Creality Ender-3 V3 SE (Creality Print)

These figures are for the earlier layout (CPUs on their long edge, base 59.8 mm tall); the upright parts have not been sliced with Creality Print.

0.4 mm nozzle, 0.20 mm layers, 4 walls, 15% infill, nozzle 240 °C first layer / 235 °C, bed 70 °C, supports off.

| Part | Time | Filament | Layers |
|---|---|---|---|
| Base | 10 h 51 m | 174.3 g | 299 |
| Lid | 3 h 34 m | 74.9 g | 208 |
| Both | 14 h 25 m | 249 g | |

Compared with the unreinforced shape: +28 minutes and +3 g.

## Bambu Lab X2D (Bambu Studio 2.9.1)

Two X2D projects exist; only the first is in `models/`.

**Project in the repository.** [`models/lga3647_cpu_box.3mf`](../models/lga3647_cpu_box.3mf) was saved from Bambu Studio 2.9.1 and holds the base of the earlier layout only, on one plate; the lid is not in it and the upright base has not been put into it. It uses the stock presets without changes: Bambu Lab X2D 0.4 nozzle with High Flow nozzles, 0.20mm Standard @BBL X2D, Generic PETG @BBL X2D 0.4 nozzle, Textured PEI Plate, 2 walls, 5 top / 3 bottom layers, 15% grid infill, automatic brim, prime tower on. No slicing result is recorded for it here.

**Project built by script.** [`src/bambu_make_x2d_project.py`](../src/bambu_make_x2d_project.py) builds a base-only project with Bambu Studio's command line, standard nozzles and the settings in the table below. That project was sliced with the same command line (`--slice`) as a check; it is not stored in the repository and was not opened in the Bambu Studio window.

| Setting | Value | Stock preset value |
|---|---|---|
| Printer preset | Bambu Lab X2D 0.4 nozzle, standard nozzles | |
| Process preset | 0.20mm Standard @BBL X2D | |
| Filament preset | Generic PETG @BBL X2D 0.4 nozzle | |
| Plate | Textured PEI Plate | |
| Nozzle temperature | 255 °C | same |
| Bed temperature | 70 °C | same |
| Maximum volumetric speed | 12 mm³/s | same |
| Wall loops | 4 | 2 |
| Top / bottom shell layers | 5 / 5 | 5 / 3 |
| Sparse infill | 15% gyroid | 15% grid |
| Supports | off | off |
| Brim | off | preset default |
| Prime tower | off | on |

Slicing results for the upright layout with these settings, sliced by [`src/slice_print_variants.py`](../src/slice_print_variants.py): base 5 h 31 m 39 s, 186.3 g, 60.97 m of filament, 397 layers; lid 2 h 11 m 15 s, 89.7 g, 29.36 m, 305 layers; no errors.

The Bambu Studio command line does not resolve preset inheritance, so [`src/bambu_flatten_presets.py`](../src/bambu_flatten_presets.py) merges each system preset with its parents before it is loaded.

## Material note

Plain PETG is an electrical insulator. It is not an ESD-safe material.
