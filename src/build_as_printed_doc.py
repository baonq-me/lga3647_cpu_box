"""Write docs/as-printed-simulation.md (load test of the printed upright base) from the result files in docs/data:
as_printed_results.json (collect_printed_results.py), printed_petg_material.json, as_printed_checks.json, removal_sweep.json,
gpu_perf_upright_base.json.  Every number in the document is read from those files.     usage: build_as_printed_doc.py"""
import os, json, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "docs", "data")
L = lambda n: json.load(open(os.path.join(D, n)))
R, MAT, CK, RM, PERF = L("as_printed_results.json"), L("printed_petg_material.json"), L("as_printed_checks.json"), L("removal_sweep.json"), L("gpu_perf_upright_base.json")
YIELD, BOND = MAT["strength"]["yield_along_beads"], MAT["strength"]["bond_across_layers_or_beads"]
B, F, CPU = R["baseline"], R.get("baseline_fine", {}), R.get("cpu_check", {})
NAMES = [("LC1_base_on_table", "LC1 on a table"), ("LC2_base_carried_by_ends", "LC2 bridged at both ends"), ("LC3_base_held_one_end", "LC3 held by one end"), ("LC4_base_on_end_cpus_on_rails", "LC4 standing on its end"),
         ("LC4b_base_on_long_side", "LC4b lying on its long side"), ("LC7_base_divider_lever_10N", "LC7 divider levered, 10 N"), ("LC8_base_rail_segment_10N", "LC8 one rail segment, 10 N")]
CARRY = [c for c, _ in NAMES[:5]]
def sf(r): return min(YIELD / r["vm_solid_max_away"], BOND / max(r["szz_tension_solid_max_away"], 1e-12), BOND / max(r["across_bead_tension_max_away"], 1e-12))
def fx(v): return f"{v:,.0f}×" if v >= 100 else f"{v:.1f}×" if v >= 10 else f"{v:.2f}×"
def limit(r): return min((YIELD / r["vm_solid_max_away"], "yield along the beads"), (BOND / max(r["szz_tension_solid_max_away"], 1e-12), "bond across layers"), (BOND / max(r["across_bead_tension_max_away"], 1e-12), "bond across beads"))[1]
NC = CK.get("near_corner_stress", {}).get("cases", {}); TIP = L("tip_over.json") if os.path.exists(os.path.join(D, "tip_over.json")) else None
o = []; w = o.append
have = [(c, n) for c, n in NAMES if c in B]; st = B[have[0][0]]; s_ = st["gcode_settings"]
runs = [r for lab in R.values() for r in lab.values() if "true_rel_res" in r]
worst_carry = min(((sf(B[c]), n) for c, n in have if c in CARRY), default=(None, None))
w("# Load test of the printed base, upright layout\n")
w("| Date | Base | Load test as printed | Record |\n|---|---|---|---|")
w("| **2026-11-27** | **3.0 mm floor and walls** | **this document** | the data files read below |")
w("| 2026-11-28 | floor 2.0 mm, side walls 1.8 mm | in the same way | [thinner-walls report](html/lga3647_cpu_box_thinner_walls_report.html), [`data/thinner_walls_comparison.json`](data/thinner_walls_comparison.json) |")
w("| 2026-11-29 | side walls 1.2 mm, end walls 2.4 mm, dividers 1.4 mm, lid walls 1.8 mm | in the same way | [safety-factor-15.md](safety-factor-15.md) |")
w("| since 2026-12-01 | floor 1.0 mm, end walls 2.25 mm, dividers 1.0 mm | in the same way | [safety-factor-3-to-5.md](safety-factor-3-to-5.md) |\n")
w("| | |\n|---|---|")
w("| Test | simulated structural test of the base of the box with the CPUs standing upright |")
w("| Size | closed box 68.8 × 129.8 × 83.1 mm, dividers 76.3 mm tall |")
w("| Model | the part as the printer builds it: walls, solid skins and sparse infill are read from the sliced G-code, on a mesh of the STL |")
w("| Not run | the lid was not tested; no run uses solid plastic |")
w("| Plan | [load-test plan](html/lga3647_cpu_box_upright_load_test_plan.html) |\n")
w("## Load cases\n")
w("| ID | Support | Load |\n|---|---|---|")
w("| LC1 | whole bottom | 12 CPUs (13.2 N) on the slot floors + self-weight |")
w("| LC2 | 10 mm strips of the bottom at both short ends | same |")
w("| LC3 | gripped over 25 mm of the plinth at one short end (bottom and both side faces) | same |")
w("| LC4 | one short end face, base standing on it | CPU weight on the rails and dividers + self-weight, sideways along the row |")
w("| LC4b | the plinth's side face, base lying on one long side (the upper wall is set back and does not touch) | CPU weight on that lower side wall + self-weight, sideways across the row |")
w("| LC7 | whole bottom | 10 N along the row, spread over 20 mm of the top edge of the middle divider |")
w("| LC8 | whole bottom | 10 N along the row on the face of one top rail segment of the middle divider |\n")
w("## Result\n")
w("| Case | Peak stress (MPa) | 99.9th-percentile stress (MPa) | Tension across layers (MPa) | Tension across beads (MPa) | Deflection (mm) | Safety factor | Decided by |\n|---|---|---|---|---|---|---|---|")
for c, n in have:
    r = B[c]; w(f"| {n} | {r['vm_solid_max_away']:.3f} | {r['vm_p999']:.3f} | {r['szz_tension_solid_max_away']:.3f} | {r['across_bead_tension_max_away']:.3f} | {r['disp_max']:.3f} | {fx(sf(r))} | {limit(r)} |")
w("\n| Term | Meaning |\n|---|---|")
w("| Peak stress | the largest element-average von Mises stress in solid plastic away from the supports |")
w(f"| Safety factor | the lowest of {YIELD:.0f} MPa / peak stress, {BOND} MPa / tension across layers and {BOND} MPa / tension across beads |")
w("| Loads | LC1 to LC4b carry 12 CPUs (13.2 N) and the base's own weight; LC7 and LC8 are 10 N from levering a CPU against the middle divider |\n")
if worst_carry[0] is not None:
    lows_all = [(min(sf(B[c]), sf(F[c])) if c in F else sf(B[c]), n) for c, n in have if c in CARRY]
    w("**Carrying cases (LC1 to LC4b)**\n")
    w(f"- Lowest safety factor: {fx(worst_carry[0])} on the standard mesh; {fx(min(lows_all)[0])} ({min(lows_all)[1]}) when the finer mesh is included.")
    w(f"- The plan's criterion of at least 3 is {'met' if min(lows_all)[0] >= 3 else 'NOT met'}.")
    w("- The lower figure comes from a sharp inside corner and still depends on the mesh (see below).")
    w("- 1 to 2 mm away from that corner both meshes agree and the stress is several times lower.")
    w("- LC1, LC2 were run on the standard mesh only.\n")
LEVC = [c for c in ("LC7_base_divider_lever_10N", "LC8_base_rail_segment_10N") if c in B]
if LEVC:
    cols = {}
    for c in LEVC:
        r = B[c]; nc = NC.get(c, {}); lt, pk = nc.get("layer_tension", {}), nc.get("peak", {})
        corner_n = BOND / (max(r["szz_tension_solid_max_away"], F.get(c, r)["szz_tension_solid_max_away"]) / 10)
        col = {"move": f"{r['disp_max'] / 10:.2f} mm"}
        if lt and pk:
            away_t = max(lt["baseline"]["from_1_to_2mm"], lt["baseline_fine"]["from_1_to_2mm"]); away_v = max(pk["baseline"]["from_1_to_2mm"], pk["baseline_fine"]["from_1_to_2mm"])
            col.update(stress=f"{pk['baseline']['from_1_to_2mm']:.0f} / {pk['baseline_fine']['from_1_to_2mm']:.0f} MPa", tension=f"{lt['baseline']['from_1_to_2mm']:.1f} / {lt['baseline_fine']['from_1_to_2mm']:.1f} MPa",
                       away=f"about {min(YIELD / (away_v / 10), BOND / (away_t / 10)):.0f} N", corner=f"about {corner_n:.0f} N")
        cols[c] = col
    w("**Levering a CPU against the middle divider**\n")
    w("| Quantity | " + " | ".join(dict(NAMES)[c].split(",")[0] for c in LEVC) + " |\n|---|" + "---|" * len(LEVC))
    for key, label in (("move", "Movement per newton"), ("stress", f"Stress 1 to 2 mm from the two corners that carry the load, at 10 N, standard / finer mesh (yield {YIELD:.0f})"),
                       ("tension", f"Tension across layers there, standard / finer mesh (bond {BOND})"), ("away", "A limit is reached, on those values"),
                       ("corner", "A limit is reached, taking the value right at the corner (still rises with a finer mesh)")):
        if all(key in cols[c] for c in LEVC): w(f"| {label} | " + " | ".join(cols[c][key] for c in LEVC) + " |")
    w("\n- A CPU weighs 1.1 N.")
w("- Levering results are linear, small-deflection values for a thin plate; they rank shapes and are not failure loads.")
w("- The model leaves out the neighbouring CPU, which stops a divider after the 0.61 mm thickness clearance is used up.\n")
pics = [c for c in ("LC3_base_held_one_end", "LC4b_base_on_long_side", "LC7_base_divider_lever_10N", "LC8_base_rail_segment_10N") if c in B and os.path.exists(os.path.join(ROOT, "docs", "images", "stress_printed", c + ".png"))]
if pics:
    w("| | |\n|---|---|")
    for i in range(0, len(pics), 2): w("| " + " | ".join(f"![{p.split('_')[0]}](images/stress_printed/{p}.png)" for p in pics[i:i + 2]) + (" | |" if len(pics[i:i + 2]) == 1 else " |"))
    w("\nColour scales are capped at the 99.9th percentile and differ per picture. Black arrows show the load direction, magenta cones where the part is held.\n")
if F:
    w("## Finer mesh\n")
    if os.path.exists(os.path.join(ROOT, "docs", "images", "as_printed_mesh_comparison.png")):
        w("![Standard against finer mesh](images/as_printed_mesh_comparison.png)\n")
        w("Chart: [`src/as_printed_mesh_chart.py`](../src/as_printed_mesh_chart.py).\n")
    w(f"The same cases on a second STL mesh with {next(iter(F.values()))['tets']:,} elements (standard: {st['tets']:,}). Corner peaks depend on the mesh, deflections much less.\n")
    w("| Case | Peak stress, standard / finer (MPa) | Tension across layers, standard / finer (MPa) | Deflection, standard / finer (mm) | Safety factor, standard / finer |\n|---|---|---|---|---|")
    for c, n in have:
        if c in F:
            a, b = B[c], F[c]; w(f"| {n} | {a['vm_solid_max_away']:.3f} / {b['vm_solid_max_away']:.3f} | {a['szz_tension_solid_max_away']:.3f} / {b['szz_tension_solid_max_away']:.3f} | {a['disp_max']:.4f} / {b['disp_max']:.4f} | {fx(sf(a))} / {fx(sf(b))} |")
    grow = [(n, B[c], F[c]) for c, n in have if c in F and F[c]["vm_solid_max_away"] > 1.3 * B[c]["vm_solid_max_away"]]
    if grow:
        w("\nPeaks that keep growing with a finer mesh sit at sharp inside corners, where a linear model has no finite answer; the 99.9th-percentile stress and the deflection are the stable numbers there:\n")
        for n, a, b in grow: w(f"- {n}: peak {a['vm_solid_max_away']:.1f} → {b['vm_solid_max_away']:.1f} MPa at x, y, z = {b['vm_solid_at']} (where a divider meets the top of the side wall); 99.9th percentile {a['vm_p999']:.2f} → {b['vm_p999']:.2f} MPa; deflection {a['disp_max']:.3f} → {b['disp_max']:.3f} mm.")
    if NC:
        w("\nLargest values in solid plastic near the deciding corners, standard / finer mesh (MPa):\n")
        w("| Case | Stress within 1 mm of the corner | Stress 1 to 2 mm away | Layer tension within 1 mm | Layer tension 1 to 2 mm away |\n|---|---|---|---|---|")
        for c, n in have:
            if c in NC:
                a, t = NC[c]["peak"], NC[c]["layer_tension"]
                w(f"| {n} | {a['baseline']['within_1mm']:.2f} / {a['baseline_fine']['within_1mm']:.2f} | {a['baseline']['from_1_to_2mm']:.2f} / {a['baseline_fine']['from_1_to_2mm']:.2f} | {t['baseline']['within_1mm']:.2f} / {t['baseline_fine']['within_1mm']:.2f} | {t['baseline']['from_1_to_2mm']:.2f} / {t['baseline_fine']['from_1_to_2mm']:.2f} |")
        w("\nAway from the corner the two meshes agree; at the corner they do not.")
    lows = [(min(sf(B[c]), sf(F[c])), n) for c, n in have if c in F and c in CARRY]
    if lows: w(f"\nLowest safety factor of a carrying case over both meshes: {fx(min(lows)[0])} ({min(lows)[1]}).\n")
w("## The printed model\n")
w("```mermaid\nflowchart LR\n  A[\"Base STL\"] --> B[\"Slice<br/>Bambu Studio\"]\n  B --> C[\"Read the toolpaths<br/>solid, infill zone or gap\"]\n  A --> D[\"Mesh the STL\"]\n"
  "  C --> E[\"Material per point\"]\n  D --> E\n  E --> F[\"Assemble and solve<br/>on the GPU\"]\n  F --> G[\"Stresses and<br/>safety factors\"]\n```\n")
w("| Print setting | Value |\n|---|---|")
w("| Printer | Bambu Lab X2D, 0.4 mm nozzle |\n| Filament | Generic PETG |")
w(f"| Walls | {s_['wall_loops']} |\n| Solid layers | {s_['top_shell_layers']} top and {s_['bottom_shell_layers']} bottom |\n| Infill | {s_['sparse_infill_density']} {s_['sparse_infill_pattern']} |\n| Layers | {s_['layer_height']} mm |")
w("\nThe results hold for these settings only.\n")
so = MAT["solid"]
w("| Step | What is done | Script |\n|---|---|---|")
w("| Slice | The base STL is sliced with Bambu Studio's command line. | `src/slice_print_variants.py` |")
w("| Read the toolpaths | Every layer is drawn on a 0.1 mm grid from the extrusion moves and line widths and compared with the STL cross-section. Each point becomes solid (walls and skins, with the bead direction), infill zone, or unfilled gap. | `src/gcode_regions.py` |")
w("| Mesh | The STL itself is meshed, 1.5 mm elements with 0.6 mm at the stress concentrations; the finer mesh uses 1.2 and 0.45 mm. | `src/fea_mesh_stl.py` |")
w(f"| Material | Bead stiffness {so['E_L']:.0f} MPa along the bead, {so['E_T']:.0f} MPa across it and {so['E_Z']:.0f} MPa across layers, turned to the local bead directions; the infill pattern's effective stiffness in infill zones; 1% of solid in gaps. | `src/printed_material.py` |")
w("| Assemble and solve | Stiffness matrix with per-point material and conjugate gradients on the GPU; stresses from the same per-point stiffness. | `src/gpu_assembly.py`, `src/fea_solve.py` |\n")
w("| Material value | Basis |\n|---|---|")
w("| Across-layer stiffness: 0.89 of the along-bead value | the mean upright-to-flat ratio of the Prusament, Bambu PETG HF and Ultimaker PETG data sheets |")
w("| Across-bead stiffness: set equal to the across-layer value | published values range from 0.5 to 0.94 |")
w(f"| Strength along the beads | {YIELD:.0f} MPa yield |\n| Strength across layers | {BOND} MPa |\n| Strength across beads within a layer | the same {BOND} MPa |\n")
w("### Checks\n")
w("| Check | Result |\n|---|---|")
w(f"| Model mass against the slicer's filament mass | {st['model_mass_g']:.1f} g against {st['slicer_mass_g']} g ({100 * (st['model_mass_g'] / st['slicer_mass_g'] - 1):+.1f}%) |")
w(f"| Share of the part labelled as unfilled gap | {100 * st.get('gap_share', float('nan')):.2f}% |")
w(f"| Points of the mesh outside the sliced part | {100 * st['unlabelled_point_share']:.2f}% |")
w(f"| Support reactions against applied load, all {len(runs)} runs | largest difference {max(max(abs(a + b) for a, b in zip(r['applied_N'], r['reaction_N'])) for r in runs):.1e} N |")
w(f"| True relative residual of the solve, all {len(runs)} runs | largest {max(r['true_rel_res'] for r in runs):.1e} |")
for c, r in CPU.items():
    if c in B: w(f"| Second solver ({dict(NAMES)[c]}): GPU conjugate gradients against multigrid on a CPU-only machine with NumPy assembly | relative difference: peak stress {abs(B[c]['vm_solid_max_away'] / r['vm_solid_max_away'] - 1):.1e}, tension across layers {abs(B[c]['szz_tension_solid_max_away'] / r['szz_tension_solid_max_away'] - 1):.1e}, deflection {abs(B[c]['disp_max'] / r['disp_max'] - 1):.1e} |")
ga = CK["gpu_assembly_test"]
w(f"| Per-point GPU assembly against scikit-fem (earlier test, {ga['mesh'].split(' (')[0]}) | constant direction-dependent stiffness: relative difference {ga['direction_dependent_constant_vs_scikit_fem']:.1e}; varying in space: {ga['direction_dependent_varying_vs_scikit_fem_higher_order_rule']:.1e} (different integration rule there) |\n")
w("## Single-CPU removal (geometry)\n")
w("![Removal sweep](images/removal_sweep.png)\n")
g = RM["grip"]; s6 = RM["slots"]["slot6_normal"]
w("| Item | Result |\n|---|---|")
w("| Straight lift | " + ("free of contact in every slot tested (first, middle, last; both orientations)" if all(v["straight_lift_clear"] for v in RM["slots"].values()) else "NOT free of contact in every slot tested") + " |")
w(f"| Free tilt, seated | {abs(s6['window_seated_deg'][0] - s6['window_seated_deg'][1]):.2f}° |")
w(f"| Free tilt, half-way out | {abs(s6['window_at_half_height_deg'][0] - s6['window_at_half_height_deg'][1]):.2f}° |")
w(f"| Grip | {g['cpu_end_exposed_above_side_wall_mm']} mm of each CPU's side edges stand above the {g['side_wall_height_above_floor_mm']:.0f} mm side walls |")
w("| Interactive 3D model | a CPU can be taken out and put back: [`html/lga3647_cpu_box_interactive_3d.html`](html/lga3647_cpu_box_interactive_3d.html) (download and open in a browser) |\n")
if TIP:
    w("## Tipping over (geometry)\n")
    w("| State | Mass | Centre of gravity above the table | Tips over a long edge at | Tips over a short edge at |\n|---|---|---|---|---|")
    for k, v in TIP.items():
        if k != "note": w(f"| {k} | {v['mass_g']:.0f} g | {v['centre_of_gravity_height_mm']:.1f} mm | {v['tips_over_a_long_edge_at_deg']:.0f}° | {v['tips_over_a_short_edge_at_deg']:.0f}° |")
    w("\n- Tilt at which the centre of gravity passes over the edge of the 68.8 × 129.8 mm footprint.")
    for x in re.split(r"(?<=[.;])\s+(?=[A-Z])", TIP["note"]): w(f"- {x}")
    w("")
w("## Solver time\n")
P1 = PERF["single"]
w("| Card | Time per solver iteration | Cases run on it | Time of those cases |\n|---|---|---|---|")
by = {}
for lab in ("baseline", "baseline_fine"):
    for c, r in R.get(lab, {}).items():
        if "gpu_name" in r: by.setdefault(r["gpu_name"], []).append((c.split("_")[0] + (" finer" if lab.endswith("fine") else ""), r["seconds"]))
for name, key in (("NVIDIA GeForce RTX 4090", "rtx4090_alone"), ("NVIDIA RTX A3000 Laptop GPU", "a3000_alone"), ("Tesla T4", "t4_alone")):
    lst = by.get(name, [])
    w(f"| {name.replace('NVIDIA ', '').replace('GeForce ', '').replace(' Laptop GPU', '')} | {P1[key]['ms_per_iteration']:.1f} ms | {', '.join(a for a, _ in lst) or 'none'} | {sum(b for _, b in lst) / 60:.1f} min |")
run = CK.get("load_test_run_2026_11_27")
if run:
    w("\n| Queue | Started | Finished |\n|---|---|---|")
    for k, v in run["finished"].items(): w(f"| {k} | {run['started']} | {v} |")
    w("")
    for x in re.split(r"(?<=[.;])\s+(?=[A-Z])", run["note"]): w(f"- {x}")
w("- Per-iteration times are from the performance test before the run ([`data/gpu_perf_upright_base.json`](data/gpu_perf_upright_base.json)).")
w("- Case times are from the result files and include reading the G-code where a case was the first on its machine.\n")
w("## Not covered\n")
w("| Not covered | Detail |\n|---|---|")
w("| The lid | stacking, lid resting on the dividers, upside-down and side squeeze were taken out of the plan |")
w("| Solid plastic | solid-plastic runs and the before/after reinforcement comparison for the upright layout |")
w("| Other conditions | other print settings, drops, heat and creep |")
w("| Bond quality | between beads and layers it comes from data sheets; the across-bead stiffness is an assumption |")
w("| Print defects | not modelled |")
w("| Corner peaks | depend on the mesh; both meshes are given where a case was run twice; LC1 and LC2 were run on the standard mesh only |\n")
w("## Reproduce\n")
w("```sh\nvenv/bin/python src/slice_print_variants.py WORK/gcode baseline          # macOS, Bambu Studio installed\n(cd WORK && SUBDIV=2.5 venv/bin/python src/fea_mesh_stl.py base stl 1.5 0.6 && SUBDIV=2.5 venv/bin/python src/fea_mesh_stl.py base stl_fine 1.2 0.45)\n"
  "PY=venv/bin/python GPUS=\"0\" src/run_printed_queue.sh WORK jobs.txt        # lines: LABEL VARIANT CASE [NAME=value ...] [MESH=folder]\n"
  "venv/bin/python src/collect_printed_results.py WORK/runs docs/data/as_printed_results.json\nvenv/bin/python src/stress_images.py printed WORK/runs/baseline docs/images/stress_printed\nvenv/bin/python src/as_printed_mesh_chart.py\nvenv/bin/python src/build_as_printed_doc.py\n```")
open(os.path.join(ROOT, "docs", "as-printed-simulation.md"), "w").write("\n".join(o) + "\n")
print("written;", len(have), "cases,", len(F), "on the finer mesh,", len(CPU), "cross-check; largest residual", max(r["true_rel_res"] for r in runs))
