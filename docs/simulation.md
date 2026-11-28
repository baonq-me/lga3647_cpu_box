# Simulation

> **Layout changed on 2026-11-27.** The CPUs now stand upright on a short edge (56.5 mm across the slot, 76 mm tall); before, they stood on a long edge. Geometry, STLs, renders and print figures are for the upright layout. **This document describes the earlier layout** (closed size 88.3 × 129.8 × 63.6 mm, dividers 56.8 mm tall); nothing here has been rerun for the upright layout. Plan: [load-test plan](html/lga3647_cpu_box_upright_load_test_plan.html).

Static, linear-elastic finite-element analysis of the base and the lid in PETG.

## Upright lid (2026-11-28)

The lid of the upright box of 2026-11-28 (side walls 1.8 mm, end walls 3.0 mm, lid walls 2.4 mm; the lid is now 1.8 mm, not simulated again), solid PETG, meshed from the generator's constants at the lid mesh size (1.2 / 0.5 mm) and solved with the same method as below. "Before" leaves out the lid chamfer and gussets and has a 3.0 mm lid top; "after" is the lid in `models/`. Data: [`data/upright_lid_solid.json`](data/upright_lid_solid.json); logs: [`data/solver_logs/upright_lid/`](data/solver_logs/upright_lid/); pictures: [`images/stress_lid_upright/`](images/stress_lid_upright/).

| Case | Peak stress (MPa) | Across-layer tension (MPa) | Deflection (mm) | Safety factor |
|---|---|---|---|---|
| LC5 lid with 100 N on top, before → after | 2.913 → 1.952 | 1.846 → 1.278 | 0.341 → 0.219 | 8.9× → 12.8× |
| LC6 box upside-down, 12 CPUs on the lid, before → after | 0.370 → 0.261 | 0.436 → 0.315 | 0.044 → 0.031 | 37.7× → 52.1× |

The sections below are the earlier layout (CPUs on a long edge).

## Method

| | |
|---|---|
| Geometry | rebuilt in gmsh (OpenCASCADE) from the generator's parameters by [`src/fea_mesh.py`](../src/fea_mesh.py); corner radii, engraving, detent and rim lead-in are left out |
| Elements | 10-node (quadratic) tetrahedra |
| Mesh size | base 1.5 mm, lid 1.2 mm; 0.6 mm (base) and 0.5 mm (lid) in boxes around the stress concentrations |
| Size | base 520,697 elements / 2.65 million unknowns; lid 712,564 elements / 3.35 million unknowns (final shape) |
| Assembly | on the GPU, [`src/gpu_assembly.py`](../src/gpu_assembly.py), see [gpu-assembly.md](gpu-assembly.md) |
| Solver | Jacobi-preconditioned conjugate gradients on the GPU, relative residual below 1e-8, [`src/fea_solve.py`](../src/fea_solve.py) |
| Hardware | one NVIDIA RTX 4090 |
| Software | scikit-fem 12.0.2, CuPy 14.2.0, gmsh 4.15.2 |

Material (PETG, from Prusament and Ultimaker data sheets):

| | |
|---|---|
| Young's modulus | 1600 MPa |
| Poisson's ratio | 0.38 |
| Density | 1.27 g/cm³ |
| Yield strength | 39 MPa |
| Layer-bond strength (tension across layers) | 16.4 MPa |

## Load cases

| ID | Part | Support | Load |
|---|---|---|---|
| LC1 | base | whole bottom | 12 CPUs (13.2 N) on the slot floors + self-weight |
| LC2 | base | 10 mm strips at both short ends | same |
| LC3 | base | gripped over 25 mm of the plinth at one short end | same |
| LC4 | base | standing on one short end | CPU weight on the rails and dividers + self-weight, sideways |
| LC5 | lid | rim, on the plinth | 100 N spread over the lid top + self-weight |
| LC6 | lid | rim | box upside-down: 12 CPUs on the lid ceiling |

In LC5 and LC6 the dividers are not counted as support for the lid.

## Results

"Before" is the shape without the reinforcement features and with a 3.0 mm lid top; "after" is the shape in `models/`. Peak stress is the largest element-average von Mises stress away from the clamped supports. Across-layer tension is the largest σzz away from the supports. Safety factor = min(39 / peak stress, 16.4 / across-layer tension).

| Case | Peak stress (MPa) | | Across-layer tension (MPa) | | Deflection (mm) | | Safety factor | |
|---|---|---|---|---|---|---|---|---|
| | before | after | before | after | before | after | before | after |
| LC1 base on a table | 0.001 | 0.001 | 0.001 | 0.000 | 0.000 | 0.000 | 27,623× | 27,476× |
| LC2 base bridged at both ends | 0.079 | 0.084 | 0.045 | 0.044 | 0.003 | 0.003 | 366× | 372× |
| LC3 base held by one end | 0.560 | 0.543 | 0.492 | 0.493 | 0.026 | 0.025 | 33.3× | 33.3× |
| LC4 box standing on its end | 0.313 | 0.325 | 0.148 | 0.152 | 0.045 | 0.042 | 111× | 108× |
| LC5 lid, 100 N on top | 4.126 | 2.885 | 2.795 | 2.039 | 0.557 | 0.335 | 5.9× | 8.0× |
| LC6 lid, box upside-down | 0.522 | 0.395 | 0.649 | 0.472 | 0.071 | 0.047 | 25.3× | 34.7× |

Intermediate step for LC5, chamfer and gussets only with the 3.0 mm lid top (from an earlier run): peak 3.59 MPa, across-layer tension 2.61 MPa, sag 0.485 mm, safety factor 6.3×.

In every run the sum of the support reactions equals the applied load to 8 digits and the true residual of the solve is below 1.2e-8. Full numbers per run: [`data/fea_results_before_after.json`](data/fea_results_before_after.json). Solver logs: [`data/solver_logs/`](data/solver_logs/).

## Stress pictures, final shape

Colour scales are capped at the 99.9th percentile and differ per picture; deformation is exaggerated. Black arrows show the direction of the applied load; magenta cones mark where the part is held. Arrows show direction only, their length is not scaled to the force. LC4 and LC6 are drawn with the box top-up, so the arrows show gravity as it acts in those positions.

| | |
|---|---|
| ![LC1](images/stress/LC1_base_on_table.png) | ![LC2](images/stress/LC2_base_carried_by_ends.png) |
| ![LC3](images/stress/LC3_base_held_one_end.png) | ![LC4](images/stress/LC4_base_on_end_cpus_on_rails.png) |
| ![LC5](images/stress/LC5_lid_stack_100N.png) | ![LC6](images/stress/LC6_lid_inverted_cpus.png) |

LC5 on the original shape:

![LC5 before](images/stress/LC5_before.png)

## What the results led to

- The three highest-stress spots on the original shape were sharp inside corners: the lid ceiling corner, the plinth step, and the divider-to-side-wall joints. Each got a chamfer, gusset or fillet ([design.md](design.md)).
- The lid chamfer and gussets alone lowered the LC5 peak stress from 4.13 to 3.59 MPa. Thickening the lid top from 3.0 to 3.6 mm brought it to 2.88 MPa.
- The divider fillets made the box 6% stiffer in LC4 (0.045 → 0.042 mm); the peak stress there did not fall (0.313 → 0.325 MPa).
- The base cases changed by a few percent or less.

## Cross-checks

- Four runs of an earlier pass (LC3, LC4, and LC5 on two lid variants) were also solved on a CPU-only machine with a different solver (pyamg smoothed-aggregation multigrid + conjugate gradients) and gave the same results.
- Two full load cases were rerun with GPU assembly on unchanged meshes and reproduced stresses and deflections to six digits.
- Between two independently generated meshes of the same shape, deflections agree to four digits and corner peak stresses within about 5%.

## Limits

- Corner peak stresses depend on mesh size. The same mesh sizes were used before and after.
- Solid, isotropic material is assumed. A print is layered and has sparse infill inside thick sections.
- Material values are from data sheets, not from measured prints.
- Static loads only: no drops, heat or creep.

## Reproduce

```sh
PY=venv/bin/python GPU=0 src/run_all_cases.sh work
venv/bin/python src/stress_images.py work docs/images/stress
```

During assembly the CuPy memory pool peaked at 5.7–7.8 GiB per case. Without a GPU, `ASM=cpu venv/bin/python src/fea_solve.py CASE DIR` assembles with scikit-fem and solves with pyamg.
