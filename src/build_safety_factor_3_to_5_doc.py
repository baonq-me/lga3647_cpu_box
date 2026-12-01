"""docs/safety-factor-3-to-5.md from docs/data/safety_factor_3_to_5_comparison.json (every number is read from the data file).
usage: build_safety_factor_3_to_5_doc.py"""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "docs", "data", "safety_factor_3_to_5_comparison.json"))); V = D["variants"]
ORDER = ["before", "d10", "d11", "d12", "r2e24", "r2e23", "d13", "r3e26"]
NAME = {"before": "Before (until 2026-12-01)", "d10": "**d10 (the box now)**", "d11": "d11", "d12": "d12", "r2e24": "r2e24", "r2e23": "r2e23", "d13": "d13", "r3e26": "r3e26"}
CASES = [("LC1_base_on_table", "LC1 on a table"), ("LC2_base_carried_by_ends", "LC2 bridged at both ends"), ("LC3_base_held_one_end", "LC3 held by one end"),
         ("LC4_base_on_end_cpus_on_rails", "LC4 standing on its end"), ("LC4b_base_on_long_side", "LC4b lying on its long side")]
TESTED = ["d10", "d11", "d12", "d13"]

def sf(x): return f"{x:,.0f}×" if x >= 100 else (f"{x:.1f}×" if x >= 10 else f"{x:.2f}×")

def dash(v, f): return f(v) if v is not None else "not run"

W = V[D["winner"]]; pr = D["pass_rules"]; B0 = V["before"]
L = ["# Lighter again: safety factor 3–5× asked, levering decides", "",
     "![Load tests of the current box and of every variant](images/load_tests.png)", "",
     "| | |", "|---|---|",
     f"| Comparison of | {D['date']} |",
     f"| Goal | {D['goal']} |",
     f"| Plan | [`html/lga3647_cpu_box_safety_factor_3_to_5_plan.html`](html/lga3647_cpu_box_safety_factor_3_to_5_plan.html), option B |",
     "| Method | seven variants built and sliced, the G-code checked against the STL, four load-tested as printed |",
     f"| Outcome | {D['winner']} became the box in `models/`: {W['filament']['total_g']:.2f} g instead of {B0['filament']['total_g']:.2f} g "
     f"(−{W['filament']['saved_g']:.2f} g, −{W['filament']['saved_pct']}%) |", "",
     "![Filament per design](images/print_filament.png)", "",
     "## Variants and verdict", "",
     "| Variant | Round | End walls | Dividers | Base / lid STL | Closed box | Filament base + lid | Base print time | Lowest carrying | Lever LC7 / LC8 | G-code check | Passes |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for k in ORDER:
    v = V[k]; f = v["filament"]; b = v["closed_box_mm"]; s = v.get("summary")
    h = v["gcode_holes"]; hole = f"{h['missing_mm2_summed']} mm² missing" + ("" if h.get("passes", True) else ", pockets")
    lev = f"{s['lever_LC7_limit_N']['agreed']} / {s['lever_LC8_limit_N']['agreed']} N" if v.get("load_tested", k == "before") else "not run"
    carry = sf(s["carrying_sf_agreed_min"]) if v.get("load_tested", k == "before") else "not run"
    L.append(f"| {NAME[k]} | {v.get('round', '–')} | {v['end_wall_mm']} mm | {v['divider_mm']} mm | {v['base_stl_cm3']} / {v['lid_stl_cm3']} cm³ | "
             f"{b[0]} × {b[1]} × {b[2]} mm | {f['base_g']:.1f} + {f['lid_g']:.1f} = {f['total_g']:.1f} g | {f['base_print_time']} | {carry} | {lev} | {hole} | {'yes' if v['passes'] else 'no'} |")
L += ["", f"Floor {W['floor_mm']} mm (before: {B0['floor_mm']} mm), side walls {W['wall_mm']} mm, lid walls {W['lid_wall_mm']} mm and lid top {W['lid_top_mm']} mm in all variants. "
      "Lowest carrying and levering: 1–2 mm from the peak, lower of the meshes run.", "",
      "**Verdict**", ""] + [f"- {x.strip()}" for x in D["result"].split(". ") if x.strip()] + [
      "", "| Pass rule | Condition |", "|---|---|", f"| Carrying | {pr['carrying']} |", f"| Levering | {pr['levering']} |", f"| Print | {pr['print']} |",
      f"| Geometry | {pr['geometry']} |", f"| Winner | {pr['winner']} |", f"| Lid | {pr['lid']} |", "",
      "## Why 3–5× was not reached", "", f"- {D['why_not_3_to_5']}", "",
      "| | d10 (the box now) | Rule |", "|---|---|---|",
      f"| Lowest carrying safety factor | {sf(W['summary']['carrying_sf_agreed_min'])} | 3–5× aimed for |",
      f"| Levering limit LC7 / LC8 | {W['summary']['lever_LC7_limit_N']['agreed']} / {W['summary']['lever_LC8_limit_N']['agreed']} N | ≥ 3.2 N |",
      f"| Movement of the levered divider top | {W['summary']['lever_movement_mm_per_N']['LC7']} mm per N (LC7), {W['summary']['lever_movement_mm_per_N']['LC8']} mm per N (LC8) | – |", "",
      "## Deviations from the plan", ""] + [f"- {x}" for x in D["deviations"]] + [
      "", "## Generator checks on the way (all 15 must pass)", "", "| Change | Passed | Failed | Failing check |", "|---|---|---|---|"]
for a in D["generator_attempts"]: L.append(f"| {a['change']} | {a['passed']} | {a['failed']} | {a['failing'] or '–'} |")
L += ["", "## Carrying cases, safety factor 1–2 mm from the peak (lower of the meshes run)", "",
      "| Case | " + " | ".join(NAME[k].replace("**", "") for k in ["before"] + TESTED) + " |", "|---|" + "---|" * (1 + len(TESTED))]
for c, n in CASES:
    row = [sf(V[k]["cases"][c]["sf_agreed_min"]) if c in V[k].get("cases", {}) else "not run" for k in TESTED]
    bef = json.load(open(os.path.join(ROOT, "docs", "data", "safety_factor_15_comparison.json")))["variants"]["B2d14"]["cases"]
    L.append(f"| {n} | {sf(bef[c]['sf_agreed_min'])} | " + " | ".join(row) + " |")
L += ["", f"- Meshes: {D['meshes']}",
      "- LC1 and LC2 were run for the winner only (as for the earlier boxes, they are far from any limit).",
      "- The value at the peak itself (a sharp corner where a divider meets the top of the side wall) changes with the mesh and does not decide; it is in the data file for every run.", "",
      "## Stress pictures of the box now (standard mesh)", "",
      "| Standing on its end (LC4) | Divider levered, 10 N (LC7) |", "|---|---|",
      "| ![LC4](images/stress_printed_sf3to5/LC4_base_on_end_cpus_on_rails.png) | ![LC7](images/stress_printed_sf3to5/LC7_base_divider_lever_10N.png) |", "",
      "| One rail segment, 10 N (LC8) | Held by one end (LC3) |", "|---|---|",
      "| ![LC8](images/stress_printed_sf3to5/LC8_base_rail_segment_10N.png) | ![LC3](images/stress_printed_sf3to5/LC3_base_held_one_end.png) |", "",
      "All seven cases: [`images/stress_printed_sf3to5/`](images/stress_printed_sf3to5/).", "",
      "## Print check (G-code against the STL)", "",
      "| Variant | Missing area, all layers | Largest in one layer | Layers with a gap over 2 mm² | End-wall strip: layers without infill (z 3–22 mm) | Verdict |", "|---|---|---|---|---|---|"]
for k in ORDER[1:]:
    h = V[k]["gcode_holes"]; st = h["end_wall_strip"]
    L.append(f"| {k} | {h['missing_mm2_summed']} mm² | {h['largest_layer_mm2']} mm² | {h['layers_with_a_gap_over_2mm2']} | {st['layers_without_infill']} of {st['layers_checked']} | {'no hole' if h['passes'] else 'closed pockets'} |")
L += ["", "**Base**", ""] + [f"- {x.strip()}." for x in D["gcode_holes"]["note"].rstrip(".").split(". ") if x.strip()] + [
      "", "**Lid**", "", f"- {D['gcode_holes']['lid_winner']}", "",
      "## Tip-over of the box now", "", "| Load | Mass | Over a long edge | Over a short edge |", "|---|---|---|---|"]
for k, t in D["tip_over_deg_winner"].items():
    if isinstance(t, dict) and "mass_g" in t: L.append(f"| {k} | {t['mass_g']:.0f} g | {t['tips_over_a_long_edge_at_deg']}° | {t['tips_over_a_short_edge_at_deg']}° |")
L += ["", f"- {D['tip_over_deg_winner']['note']}", "",
      "## How it was run", "",
      "```mermaid", "flowchart LR",
      '  A["Variant constants<br/>src/make_lga3647_box.py"] --> B["15 checks + STL"]',
      '  B --> C["G-code<br/>Bambu Studio"]',
      '  C --> D["Print check<br/>src/gcode_holes.py"]',
      '  B --> E["STL mesh<br/>src/fea_mesh_stl.py"]',
      '  C --> F["As-printed solve, cuDSS<br/>src/fea_solve.py with GCODE="]',
      '  E --> F',
      '  F --> G["Safety factors<br/>src/compare_printed_variants.py"]',
      '  D --> H["Verdict"]',
      '  G --> H', "```", "",
      "| | |", "|---|---|", f"| Model | {D['model']} |", f"| Meshes | {D['meshes']} |", f"| Print settings | {D['print_settings']} |", f"| Machines | {D['computing']} |", "",
      "Data: [`data/safety_factor_3_to_5_comparison.json`](data/safety_factor_3_to_5_comparison.json) · solver logs: [`data/solver_logs/safety_factor_3_to_5/`](data/solver_logs/safety_factor_3_to_5/) · "
      "previous study: [`safety-factor-15.md`](safety-factor-15.md) · this page is written by `src/build_safety_factor_3_to_5_doc.py`.", ""]
p = os.path.join(ROOT, "docs", "safety-factor-3-to-5.md"); open(p, "w").write("\n".join(L)); print(p)
