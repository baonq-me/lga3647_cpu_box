# Load-test plan for the upright layout

Carried out on 2026-11-27; results are in [as-printed-simulation.md](as-printed-simulation.md). The text below is the plan as written beforehand. It covers simulated structural tests of the box after the layout change of 2026-11-27 (CPUs upright on a short edge; closed box 68.8 × 129.8 × 83.1 mm, dividers 76.3 mm tall). All existing results in this repository are for the earlier layout.

Scope: the base only, and the printed model only. Every run uses the model of the part as the printer builds it (material from the sliced G-code, on a mesh of the STL). Runs with solid plastic and load tests of the lid were taken out of this plan on 2026-11-27. So the upright lid stays untested, there is no before/after reinforcement comparison for the upright shape, and the published solid-plastic numbers keep their "earlier layout" label.

## What is tested

| # | Test | Part | Support | Load | Why |
|---|---|---|---|---|---|
| LC1 | On a table | base | whole bottom | 12 CPUs (13.2 N) + self-weight | reference |
| LC2 | Bridged | base | 10 mm strips at both short ends | same | carried on two edges |
| LC3 | Held by one end | base | gripped over 25 mm of the plinth at one short end | same | carried one-handed |
| LC4 | Standing on its end | base | one short end | CPU weight on rails and dividers, sideways | box put down on its end |
| LC4b | Lying on its long side | base | one long side wall | CPU weight on the side wall and divider edges | new: the upright box is taller than it is wide and can end up on its side |
| LC7 | Divider levered | base | whole bottom | 10 N sideways on the top edge of the middle divider | a CPU levered during removal; the dividers are now 76 mm tall instead of 57 mm |
| LC8 | One rail segment | base | whole bottom | 10 N on one top rail segment | same, load on one side |

Geometry-only checks, no solver: single-CPU removal sweep (already rerun for the upright layout: a straight lift is clear in every slot tested), and the tilt angle at which the loaded and the empty box tip over on their narrow 68.8 mm footprint (`src/tip_over_angle.py`).

## Steps

1. **Freeze the shape.** Confirm the open choices listed at the end. A later change to the base makes the results stale.
2. **Slice and mesh.** Slice the base with the print settings to be used (done for 4 walls, 5 + 5 solid layers, 15% gyroid infill, 0.20 mm layers: 186.3 g). Mesh the STL with `src/fea_mesh_stl.py` at 1.5 / 0.6 mm (`SUBDIV=3.0` or `5.0`; the default fails on the upright base), plus a second, finer mesh for step 5. Meshing runs on the Mac, because gmsh does not load on the GPU server.
3. **Check the printed model.** Filament mass read from the G-code equal to the slicer's figure, model mass within 2% of it, unfilled-gap share below 0.1%, and one case solved by both the GPU and the CPU solver.
4. **Run the seven cases** with `GCODE=` set: bead directions in walls and skins, effective stiffness of the infill pattern, nothing in gaps. New cases LC4b, LC7 and LC8 need their loads and supports in `src/fea_solve.py`, `src/stress_images.py` and the results document together.
5. **Mesh sensitivity of the peaks.** The earlier layout showed corner peaks that changed by up to a factor of four between two meshes of the same shape while deflections agreed. The four highest-stressed cases (LC3, LC4, LC7, LC8) are also run on the finer mesh and reported with both values and the 99.9th-percentile stress.
6. **Interactive 3D page.** One HTML5 file, `docs/lga3647_cpu_box_interactive_3d.html`, with a 3D scene of the box in which a CPU can be put into a slot and taken out by hand. Built while the solves run; it needs no GPU server. See "Interactive 3D page" below.
7. **Write-up.** A results document for the printed upright base with stress pictures. `src/build_as_printed_doc.py` needs its lid and solid-comparison sections taken out before it can build it.

## Interactive 3D page

- **What it does:** orbit, pan and zoom the box; grab any of the 12 CPUs and pull it out of its slot (it follows the slot and tilts only as far as the slot allows); carry a loose CPU over a free slot and lower it in; lift the lid off and put it back; a cut-away switch shows dividers, rails and relief windows. A move that would collide lights up the parts involved, using the same clearances as the generator's checks.
- **How it is built:** a single file opened by double-click, with the 3D library and the models embedded (about 1 to 2 MB), no server or internet needed. Base, lid and CPU come from the generator's meshes.
- **Without JavaScript** the page shows a still render and a note; the 3D scene needs JavaScript and WebGL.
- **Checked before delivery:** desktop browser and phone width, with a put-in and a take-out carried out by script and the screenshots looked at.
- **Not a physics simulation:** movement is guided by the slot geometry; forces, friction and the load-test results are not shown in it.

## Pass criteria

- Every run: support reactions equal the applied load, true relative residual at or below 2e-8.
- Carrying cases (LC1 to LC4, LC4b): safety factor of at least 3 against 39 MPa along the beads and 16.4 MPa across layers and across beads, on both meshes of the printed model.
- LC7 and LC8: reported as force at which a limit is reached and as movement per newton. They are linear results for a thin plate that moves several millimetres, so they rank shapes; they are not failure loads.
- A case that fails leads to a shape change (candidates: divider thickness 1.6 → 2.0 mm, side walls higher than 60 mm) and a rerun of the base.

## Measured speed of the cards

Test of 2026-11-27 on the real workload: the printed model of the upright base (2,760,954 unknowns, 205 million matrix entries), 2000 solver iterations timed on each card. A full case on the RTX 4090 needed 50,450 iterations and 156 s of solving. Data: [`data/gpu_perf_upright_base.json`](data/gpu_perf_upright_base.json).

| Card | Time per solver iteration | Against the 4090 | Matrix assembly | Reading the G-code (CPU, once per machine) | GPU memory |
|---|---|---|---|---|---|
| RTX 4090 | 3.0 ms | 1.0× | 2.3 s | 51 s | 5.2 GiB |
| Tesla T4 | 15.2 ms | 5.0× | 10.4 s | 140 s | 5.6 GiB |
| RTX A3000 (one card) | 20.8 ms | 6.9× | 7.9 s | 51 s | 6.0 GiB |

The RTX 4090 must not be shared between cases: two at once take 7.1 ms per iteration each and three take 10.2 ms, against 3.0 ms alone, so side by side is slower than one after another.

## Which card runs what

All cards start together. Each gets its own job list for `src/run_printed_queue.sh` (the queue keeps one state folder per list), under pm2.

| Card | Cases, in order | CPU work | GPU work | Finishes after |
|---|---|---|---|---|
| RTX 4090 | LC4, LC3, LC7 on the finer mesh, then LC4, LC4b, LC3, LC8 | 4.8 min | 26.5 min | about 31 min |
| RTX A3000, first | LC2 | 1.1 min | 15.4 min | about 16 min |
| RTX A3000, second | LC7, LC1 | 1.4 min | 26.9 min | about 28 min |
| Tesla T4 | LC8 on the finer mesh | 5.2 min | 22.5 min | about 28 min |

About 31 minutes in all, against about 43 minutes on the RTX 4090 alone, one case at a time. The finer-mesh cases are fixed in advance (LC3, LC4, LC7, LC8, the highest-stressed ones in the earlier layout) so that nothing waits for a first result. The times use the measured speed per iteration; iteration counts are measured for LC3 and scaled from the earlier layout for the others, and the finer mesh is taken as 1.7 times larger, so they are estimates. The check on a second solver runs on the CPU-only machine at the same time (about 50 minutes) and does not hold up the results. Slicing, meshing and the write-up come on top.

### Phases of one case

| Phase | Runs on | RTX 4090 machine | RTX A3000 (same machine) | Tesla T4 machine |
|---|---|---|---|---|
| 1. Load the mesh | CPU | 8 s | 8 s | 26 s |
| 2. Read the G-code and label the material | CPU, once per machine and mesh, then reused | 51 s | 51 s | 140 s |
| 3. Assemble the stiffness matrix | GPU | 2.3 s | 7.9 s | 10.4 s |
| 4. Apply the supports, build the system | CPU | 5 s | 5 s | 13 s |
| 5. Copy the system to the card | CPU to GPU | 2 s | 2 s | 3 s |
| 6. Solve (33,000 to 70,000 iterations) | GPU | 3.0 ms each: 1.7 to 3.5 min | 20.8 ms each: 11 to 24 min | 15.2 ms each: 8 to 18 min |
| 7. Stresses, then write the results | GPU, then CPU | about 1 to 2 s | | |

The CPU phases are mostly single-threaded, so neither machine is CPU-limited: the cards set the pace. On the RTX 4090 the card is busy about 85% of the time; the rest is the CPU phases between cases. Two savings are possible and not counted above: copying the labelled-material file of phase 2 from the first machine to the Tesla T4 machine (about 4 minutes less there), and preparing the next case on the CPU while the card still solves the current one (about 2 minutes less on the RTX 4090).

## Not in this plan

- Runs with solid plastic, and with them the before/after reinforcement comparison for the upright shape.
- Load tests of the lid: stacking (LC5), lid resting on the dividers (LC5c), upside-down (LC6) and the side squeeze (LC9).
- Drop tests, and heat and creep estimates. The scripts exist (`src/drop_transient.py`, `src/heat_creep_estimates.py`); drops were never run at full size.
- The print-settings study (wall count, solid layers, infill, layer height).
- Any physical test.

## Open choices in the upright shape

| Choice | Now | Alternative |
|---|---|---|
| Side-wall height | 60 mm, leaving the top 16 mm of each CPU's side edges free to grip | higher walls stiffen the base and the dividers but leave less to grip |
| Plinth height | 22 mm | a taller plinth gives a base that is easier to hold and a shorter lid |
| Divider thickness | 1.6 mm | 2.0 mm, if LC7 and LC8 come out too weak; pitch grows from 10.0 to 10.4 mm |
| Print settings to test | 4 walls, 5 + 5 solid layers, 15% gyroid infill, 0.20 mm layers, Bambu Lab X2D | the result holds for these settings only |
| Levering force for LC7 and LC8 | 10 N | a CPU weighs 1.1 N |
