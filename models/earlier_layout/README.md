# models/earlier_layout

The earlier version of the box: CPUs standing on a long edge, 3.0 mm floor and walls, with the reinforcement of [docs/design.md](../../docs/design.md). Files as of commit `81d0be7`; not built by the current generator.

| File | Content |
|---|---|
| `lga3647_cpu_box_base.stl` | base, 88.3 × 129.8 × 59.8 mm, 172.3 cm³, in print orientation |
| `lga3647_cpu_box_lid.stl` | lid, 88.3 × 129.8 × 41.6 mm, 78.0 cm³, stored upside down |
| `lga3647_cpu_box.3mf` | Bambu Studio 2.9.1 project for the X2D with the base only, stock settings (2 walls, 5 top / 3 bottom layers, 15% grid infill) |

- Simulated in solid plastic only ([docs/simulation.md](../../docs/simulation.md)). `git checkout 81d0be7 -- src/make_lga3647_box.py` restores the generator that builds these files.
