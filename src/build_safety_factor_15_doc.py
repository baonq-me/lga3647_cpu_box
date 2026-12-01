"""docs/safety-factor-15.md from docs/data/safety_factor_15_comparison.json (every number is read from the data file).
usage: build_safety_factor_15_doc.py"""
import os, json, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "docs", "data", "safety_factor_15_comparison.json"))); V = D["variants"]
ORDER = ["before", "B1", "B2", "B3", "B2d14", "B3d14"]
NAME = {"before": "Before (until 2026-11-29)", "B1": "B1", "B2": "B2", "B3": "B3", "B2d14": "**B2d14 (the box 2026-11-29 to 2026-12-01)**", "B3d14": "B3d14 (tested afterwards, not adopted)"}
CASES = [("LC1_base_on_table", "LC1 on a table"), ("LC2_base_carried_by_ends", "LC2 bridged at both ends"), ("LC3_base_held_one_end", "LC3 held by one end"),
         ("LC4_base_on_end_cpus_on_rails", "LC4 standing on its end"), ("LC4b_base_on_long_side", "LC4b lying on its long side")]

def sf(x): return f"{x:,.0f}×" if x >= 100 else (f"{x:.1f}×" if x >= 10 else f"{x:.2f}×")

def sentences(t):
    """Split a long data-file string into sentences (at '. ' or '; ' before a capital or a quote), for bullets."""
    return [x.strip() for x in re.split(r"(?<=[.;])\s+(?=[A-Z'])", t) if x.strip()]

def bullets(t): return [f"- {x.rstrip(';')}" for x in sentences(t)]

W = V[D["winner"]]
L = ["# Thinner again: safety factor about 15×", "",
     "![Load tests of B2d14 and of every variant](images/load_tests_sf15.png)", "",
     "| | |", "|---|---|",
     f"| Comparison of | {D['date']} |",
     f"| Goal | {D['goal']} |",
     "| Method | Four variants were built, sliced and load-tested as printed on two meshes |",
     "| Outcome | the lightest one that passes every rule became the box in `models/` |", "",
     "![Filament per design](images/print_filament.png)", "",
     "## Variants and verdict", "",
     "| Variant | Side / end walls | Dividers | Lid walls | Base / lid STL | Closed box | Filament (slicer) | Lowest carrying | Lever divider (LC7) | Lever rail (LC8) | Passes |",
     "|---|---|---|---|---|---|---|---|---|---|---|"]
for k in ORDER:
    v = V[k]; s = v["summary"]; f = v["filament"]; b = v["closed_box_mm"]
    L.append(f"| {NAME[k]} | {v['wall_mm']} / {v['end_wall_mm']} mm | {v['divider_mm']} mm | {v['lid_wall_mm']} mm | {v['base_stl_cm3']} / {v['lid_stl_cm3']} cm³ | "
             f"{b[0]} × {b[1]} × {b[2]} mm | {f['base_g']:.1f} + {f['lid_g']:.1f} = {f['total_g']:.1f} g | {sf(s['carrying_sf_agreed_min'])} | "
             f"{s['lever_LC7_limit_N']['agreed']} N | {s['lever_LC8_limit_N']['agreed']} N | {'yes' if v['passes'] else 'no'} |")
pr = D["pass_rules"]
L += ["", "Floor 2.0 mm and lid top 3.6 mm in all.", "", "**Verdict**", ""] + [f"- {x.rstrip(';')}" for x in sentences(D["result"])[0].split("; ")] + [f"- {x.rstrip(';')}" for x in sentences(D["result"])[1:]]
L += ["", "| Pass rule | Condition |", "|---|---|", f"| Carrying | {pr['carrying']} |", f"| Levering | {pr['levering']} |", f"| Print | {pr['print']} |",
      f"| Winner | {pr['winner']} |", f"| Lid | {pr['lid']} |", "",
      "| Extra variant | How it came about | Status |", "|---|---|---|",
      "| B2d14 | not one of the three planned variants: the plan named it as the fallback if B2 failed only on levering, which is what happened | the box from 2026-11-29 to 2026-12-01 ([safety-factor-3-to-5.md](safety-factor-3-to-5.md)) |",
      "| B3d14 (B3 with 1.4 mm dividers, lid lead-in 1.0 mm) | tested afterwards on request: it passes and is lighter | waits for a test print of the lid: its 1.2 mm lid walls leave a 0.2 mm rim and no rim at the four corners |", "",
      "Report: [`html/lga3647_cpu_box_lighter_option_and_queue_fix_report.html`](html/lga3647_cpu_box_lighter_option_and_queue_fix_report.html).", "",
      "## Carrying cases, safety factor 1–2 mm from the peak (lower of both meshes)", "",
      "| Case | " + " | ".join(NAME[k].replace("**", "") for k in ORDER) + " |", "|---|" + "---|" * len(ORDER)]
for c, n in CASES:
    row = []
    for k in ORDER:
        if k == "before": src = json.load(open(os.path.join(ROOT, "docs", "data", "thinner_walls_comparison.json")))["variants"]["final"]["cases"]
        else: src = V[k]["cases"]
        row.append(sf(src[c]["sf_agreed_min"]) if c in src else "not run")
    L.append(f"| {n} | " + " | ".join(row) + " |")
L += ["", "- LC1 and LC2 were run for the winner only (as for the earlier box, they are far from any limit).",
      "- The value at the peak itself (a sharp corner where a divider meets the top of the side wall) changes with the mesh and does not decide; it is in the data file for every run.", "",
      "**Safety factor**", ""] + bullets(D["safety_factor"])
L += ["", "## Stress pictures of B2d14 (standard mesh)", "",
      "| Standing on its end (LC4) | Divider levered, 10 N (LC7) |", "|---|---|",
      "| ![LC4](images/stress_printed_sf15/LC4_base_on_end_cpus_on_rails.png) | ![LC7](images/stress_printed_sf15/LC7_base_divider_lever_10N.png) |", "",
      "| One rail segment, 10 N (LC8) | Held by one end (LC3) |", "|---|---|",
      "| ![LC8](images/stress_printed_sf15/LC8_base_rail_segment_10N.png) | ![LC3](images/stress_printed_sf15/LC3_base_held_one_end.png) |", "",
      "All seven cases: [`images/stress_printed_sf15/`](images/stress_printed_sf15/).", "",
      "## Print check (G-code against the STL)", "", "| Variant | Missing area, summed over all layers | Largest in one layer |", "|---|---|---|"]
for k, h in D["gcode_holes"]["result"].items(): L.append(f"| {k} | {h['missing_mm2_summed']} mm² | {h['largest_layer_mm2']} mm² |")
L += ["", "**Base**", ""] + bullets(D["gcode_holes"]["note"]) + ["", "**Lid**", ""] + bullets(D["lid_gcode_check_winner"]) + [f"- {D['lid_note']}"]
L += ["", "## Tip-over of B2d14", "", "| Load | Mass | Over a long edge | Over a short edge |", "|---|---|---|---|"]
for k, t in D["tip_over_deg_winner"].items():
    if isinstance(t, dict) and "mass_g" in t: L.append(f"| {k} | {t['mass_g']:.0f} g | {t['tips_over_a_long_edge_at_deg']}° | {t['tips_over_a_short_edge_at_deg']}° |")
L += ["", "## How it was run", "",
      "```mermaid", "flowchart LR",
      '  A["Variant constants<br/>src/make_lga3647_box.py"] --> B["STL"]',
      '  B --> C["G-code<br/>Bambu Studio"]',
      '  C --> D["Print check<br/>src/gcode_holes.py"]',
      '  B --> E["STL mesh, two sizes<br/>src/fea_mesh_stl.py"]',
      '  C --> F["As-printed solve<br/>src/fea_solve.py with GCODE="]',
      '  E --> F',
      '  F --> G["Safety factors<br/>src/compare_printed_variants.py"]',
      '  D --> H["Verdict"]',
      '  G --> H', "```", "",
      "| | |", "|---|---|", f"| Model | {D['model']} |", f"| Meshes | {D['meshes']} |", f"| Print settings | {D['print_settings']} |", f"| Machines | {D['computing']} |",
      f"| Check run | {D['check_run']} |", "",
      "Data: [`data/safety_factor_15_comparison.json`](data/safety_factor_15_comparison.json) · solver logs: [`data/solver_logs/safety_factor_15/`](data/solver_logs/safety_factor_15/) · "
      "plan: [`html/lga3647_cpu_box_safety_factor_15_plan.html`](html/lga3647_cpu_box_safety_factor_15_plan.html) · this page is written by `src/build_safety_factor_15_doc.py`.", ""]
p = os.path.join(ROOT, "docs", "safety-factor-15.md"); open(p, "w").write("\n".join(L)); print(p)
