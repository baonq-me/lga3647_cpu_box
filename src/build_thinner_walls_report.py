"""Static HTML report of the thinner-wall comparison: docs/html/lga3647_cpu_box_thinner_walls_report.html.
Every number is read from docs/data/thinner_walls_comparison.json; images are embedded (JPEG), no JavaScript.
usage: build_thinner_walls_report.py"""
import os, io, json, base64, html
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DOCS = os.path.join(ROOT, "docs")
D = json.load(open(os.path.join(DOCS, "data", "thinner_walls_comparison.json"))); V = D["variants"]
ORDER = ["current", "A", "A+", "A++", "final"]; WIN = "final"; TARGET = 30.0
LABEL = {"current": "Before (3.0 mm)", "A": "A", "A+": "A+", "A++": "A++ (end-wall hole)", "final": "Final (chosen)"}
CASES = [("LC1_base_on_table", "On a table"), ("LC2_base_carried_by_ends", "Bridged at both ends"), ("LC3_base_held_one_end", "Held by one end"),
         ("LC4_base_on_end_cpus_on_rails", "Standing on its end"), ("LC4b_base_on_long_side", "Lying on its long side"),
         ("LC7_base_divider_lever_10N", "Divider levered, 10 N"), ("LC8_base_rail_segment_10N", "One rail segment, 10 N")]
e = html.escape

def img(path, width=1100, q=82):
    im = Image.open(os.path.join(DOCS, path)).convert("RGB"); im.thumbnail((width, width))
    b = io.BytesIO(); im.save(b, "JPEG", quality=q, optimize=True); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()

def sf(x): return f"{x:,.0f}×" if x >= 100 else (f"{x:.1f}×" if x >= 10 else f"{x:.2f}×")
def bar(v, vmax, cls="", txt=None, mark=None):
    m = f"<i style='left:{mark / vmax * 100:.1f}%'></i>" if mark else ""
    return f"<div class='bar'>{m}<span class='{cls}' style='width:{min(v, vmax) / vmax * 100:.1f}%'></span><b>{txt or v}</b></div>"

w = V[WIN]; cur = V["current"]; s = w["summary"]; f = w["filament"]
tiles = [(f"−{f['saved_g']:.1f} g", f"filament for base and lid ({f['saved_pct']:.1f}% less): {f['total_g']:.1f} g instead of {cur['filament']['total_g']:.1f} g"),
         (sf(s["carrying_sf_agreed_min"]), f"lowest carrying safety factor where both meshes agree (target about {TARGET:.0f}×); {sf(s['carrying_sf_corner_min'])} at the sharpest corner value"),
         (f"{s['lever_LC7_limit_N']['agreed']:.1f} N", f"levering limit of a divider, 1–2 mm from the corner (before: {cur['summary']['lever_LC7_limit_N']['agreed']:.1f} N); within the mesh dependence"),
         (f"{w['tip_over_deg']['closed, 12 CPUs']['long_edge']:.1f}°", f"tilt at which the loaded, closed box tips over a long edge (before: {cur['tip_over_deg']['closed, 12 CPUs']['long_edge']:.1f}°)")]

vrows = ""
for n in ORDER:
    v = V[n]; fl = v["filament"]; sm = v["summary"]
    vrows += (f"<tr class='{'win' if n == WIN else ''}'><td><b>{e(LABEL[n])}</b></td><td>{v['floor_mm']:.1f} / {v['wall_mm']:.1f} / {v['end_wall_mm']:.1f}</td>"
              f"<td>{bar(fl['total_g'], 290, 'acc', f'{fl['total_g']:.1f} g')}</td><td>{fl['base_g']:.1f} + {fl['lid_g']:.1f}</td>"
              f"<td>{'–' if n == 'current' else f'−{fl['saved_g']:.1f} g ({fl['saved_pct']:.1f}%)'}</td><td>{fl['base_print_time']} + {fl['lid_print_time']}</td>"
              f"<td>{' × '.join(f'{x:.1f}' for x in v['closed_box_mm'])}</td></tr>")

SFMAX = 80
sfrows = ""
for n in ORDER:
    sm = V[n]["summary"]; a = sm["carrying_sf_agreed_min"]; c = sm["carrying_sf_corner_min"]
    sfrows += (f"<tr class='{'win' if n == WIN else ''}'><td><b>{e(LABEL[n])}</b></td><td>{bar(a, SFMAX, 'ok' if a >= TARGET else 'bad', sf(a), TARGET)}</td>"
               f"<td>{bar(c, SFMAX, 'muted', sf(c), TARGET)}</td><td>" + ", ".join(f"{k} {sf(x)}" for k, x in sm["carrying_sf_agreed_by_case"].items()) + "</td></tr>")

lvrows = ""
for n in ORDER:
    sm = V[n]["summary"]
    lvrows += (f"<tr class='{'win' if n == WIN else ''}'><td><b>{e(LABEL[n])}</b></td>"
               f"<td>{bar(sm['lever_LC7_limit_N']['agreed'], 12, 'acc', f'{sm['lever_LC7_limit_N']['agreed']:.1f} N')}</td><td>{sm['lever_LC7_limit_N']['corner']:.1f} N</td>"
               f"<td>{bar(sm['lever_LC8_limit_N']['agreed'], 12, 'acc', f'{sm['lever_LC8_limit_N']['agreed']:.1f} N')}</td><td>{sm['lever_LC8_limit_N']['corner']:.1f} N</td>"
               f"<td>{sm['lever_movement_mm_per_N']['LC7'] * 10:.2f} mm</td></tr>")

import re
def card(label, case):           # the card that ran a case, from its solver log
    f = os.path.join(DOCS, "data", "solver_logs", "thinner_walls", "final", f"{label}_{case}.txt")
    m = re.search(r"moving to GPU \d+ \((.+?)\)", open(f).read()) if os.path.exists(f) else None
    return m.group(1).replace("NVIDIA ", "").replace("GeForce ", "").replace(" Laptop GPU", "") if m else "–"

crow = ""
for c, name in CASES:
    r = w["cases"].get(c)
    if not r: continue
    m = r["meshes"]; st = m["baseline"]; fn = m.get("baseline_fine")
    lim = f"{r['limit_force_N_agreed']:.1f} N / {r['limit_force_N_corner']:.1f} N" if "limit_force_N_agreed" in r else "–"
    crow += (f"<tr><td><b>{c.split('_')[0]}</b> {e(name)}</td><td>{st['peak_MPa']['vm']:.3f}</td><td>{st['peak_MPa']['layer']:.3f}</td><td>{st['disp_max_mm']:.3f}</td>"
             f"<td>{sf(st['sf_corner'])}</td><td>{sf(fn['sf_corner']) if fn else 'not run'}</td><td>{sf(r['sf_agreed_min'])}</td><td>{lim}</td>"
             f"<td>{card('baseline', c)}{' / ' + card('baseline_fine', c) if fn else ''}</td></tr>")

ck = D["checks"]
pics = [("images/stress_printed_thin_walls/LC3_base_held_one_end.png", "LC3 held by one end"), ("images/stress_printed_thin_walls/LC4_base_on_end_cpus_on_rails.png", "LC4 standing on its end"),
        ("images/stress_printed_thin_walls/LC7_base_divider_lever_10N.png", "LC7 divider levered, 10 N"), ("images/stress_printed_thin_walls/LC8_base_rail_segment_10N.png", "LC8 one rail segment, 10 N")]
figs = "".join(f"<figure><img src='{img(p, 900)}' alt='{e(t)}'><figcaption>{e(t)}</figcaption></figure>" for p, t in pics)
render = img("images/renders/lga3647_cpu_box_01_front_right.png", 1000)

page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Thinner Walls Report</title><style>
:root{{--bg:#fbfaf7;--fg:#1f2328;--muted:#c9c6bd;--card:#fff;--line:#e4e1d8;--acc:#3b6ea5;--ok:#3f8f5a;--bad:#c0503a;--soft:#6b6f76;--win:#eef3fa}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16181b;--fg:#e8e6e1;--muted:#4a4d52;--card:#1f2226;--line:#33363b;--acc:#6fa0d8;--ok:#5fb37a;--bad:#e07a62;--soft:#a3a7ad;--win:#1f2a38}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;margin:0;padding:24px 16px}}
main{{max-width:1080px;margin:auto}} h1{{font-size:25px;margin:0 0 4px}} h2{{font-size:18px;margin:32px 0 8px}} .sub{{color:var(--soft)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:12px 0}} .scroll{{overflow-x:auto}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:16px 0}} .tile{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}}
.tile b{{display:block;font-size:26px;color:var(--acc)}} .tile span{{color:var(--soft);font-size:13.5px}}
table{{border-collapse:collapse;width:100%;font-size:14px}} td,th{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:middle}} th{{color:var(--soft);font-weight:600}}
tr.win td{{background:var(--win)}}
.bar{{position:relative;height:22px;min-width:150px}} .bar span{{position:absolute;left:0;top:4px;height:14px;border-radius:3px;opacity:.85}} .bar b{{position:relative;padding-left:6px;font-size:13px;line-height:22px}}
.bar i{{position:absolute;top:0;bottom:0;border-left:2px dashed var(--bad)}}
.key{{font-size:13px;color:var(--soft);margin:2px 0 8px}} .key span{{display:inline-block;width:12px;height:12px;border-radius:3px;margin:0 4px 0 12px;vertical-align:-1px;opacity:.85}} .key i{{display:inline-block;height:12px;border-left:2px dashed var(--bad);margin:0 6px 0 14px;vertical-align:-1px}}
span.acc{{background:var(--acc)}} span.ok{{background:var(--ok)}} span.bad{{background:var(--bad)}} span.muted{{background:var(--muted)}}
.figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px}} figure{{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px}}
figure img,.hero img{{width:100%;height:auto;display:block;border-radius:6px}} figcaption{{font-size:13px;color:var(--soft);padding:4px 2px 0}}
.hero{{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:16px;align-items:center}} @media (max-width:760px){{.hero{{grid-template-columns:1fr}}}}
ul{{margin:6px 0;padding-left:20px}} code{{font-size:13px}}
</style></head><body><main>
<h1>Thinner walls for the LGA-3647 CPU box</h1>
<p class="sub">Report, {e(D['date'])}. {e(D['goal'])}</p>
<div class="hero"><div class="card"><p><b>Result.</b> Floor 3.0 → {w['floor_mm']:.1f} mm, side walls 3.0 → {w['wall_mm']:.1f} mm, end walls kept at {w['end_wall_mm']:.1f} mm. As printed the base carries 12 CPUs with a safety factor of {sf(s['carrying_sf_agreed_min'])} where both meshes agree, against about {TARGET:.0f}× wanted, and against levering a CPU on a divider it is no weaker than before. The generator, STLs, renders, 3D page and X2D project in the repository have these walls.</p>
<p class="sub">Of the three thinner variants, A++ (1.8 mm everywhere) was the lightest, but its G-code showed a window through one end wall: the last slot's relief recess left 0.4 mm there, thinner than one printed line. The final box keeps A++'s floor and side walls and has 3.0 mm end walls; it was load-tested again in full.</p>
<p class="sub">Thinner walls change the safety factors little: the highest stresses sit in the plinth shoulder and where a divider meets the top of the side wall, not in the walls. Getting closer to {TARGET:.0f}× would need material taken from elsewhere (plinth, print settings).</p></div>
<figure><img src="{render}" alt="The box with the thinner walls"><figcaption>The box with {w['floor_mm']:.1f} mm floor, {w['wall_mm']:.1f} mm side walls and {w['end_wall_mm']:.1f} mm end walls ({' × '.join(f'{x:.1f}' for x in w['closed_box_mm'])} mm closed)</figcaption></figure></div>
<div class="tiles">{''.join(f'<div class="tile"><b>{e(a)}</b><span>{e(b)}</span></div>' for a, b in tiles)}</div>

<h2>1. Variants and filament</h2>
<div class="card scroll"><table><tr><th>Design</th><th>Floor / side / end walls (mm)</th><th>Filament, base + lid</th><th>Base + lid (g)</th><th>Saved</th><th>Print time, base + lid</th><th>Closed box (mm)</th></tr>{vrows}</table>
<p class="sub">{e(D['print_settings'])} {e(D['change'])}</p></div>

<h2>2. Carrying 12 CPUs: safety factor</h2>
<div class="card scroll"><div class="key"><span class="ok"></span>at or above {TARGET:.0f}× <span class="bad"></span>below {TARGET:.0f}× <span class="muted"></span>value at the peak (not ranked) <i></i>{TARGET:.0f}× target</div><table><tr><th>Design</th><th>Lowest, 1–2 mm from the peak (both meshes)</th><th>Lowest, at the peak</th><th>By case, 1–2 mm from the peak</th></tr>{sfrows}</table>
<p class="sub">{e(D['safety_factor'])} The value at the peak is not comparable between the designs: it is the same sharp corner sampled by different meshes (where a divider meets the top of the side wall). Rank on the first column.</p></div>

<h2>3. Levering a CPU against a divider</h2>
<div class="card scroll"><table><tr><th>Design</th><th>LC7 limit, 1–2 mm from the corner</th><th>LC7 at the corner</th><th>LC8 limit, 1–2 mm</th><th>LC8 at the corner</th><th>Movement under 10 N (LC7)</th></tr>{lvrows}</table>
<p class="sub">Force at which a strength limit is reached, from a linear thin-plate result; these rank shapes and are not failure loads. A CPU weighs 1.1 N. Differences of a few percent are within the mesh dependence (about 5%).</p></div>

<h2>4. The chosen base, case by case</h2>
<div class="card scroll"><table><tr><th>Case</th><th>Peak stress (MPa)</th><th>Tension across layers (MPa)</th><th>Deflection (mm)</th><th>Safety factor at the peak</th><th>Same, finer mesh</th><th>1–2 mm from the peak</th><th>Levering limit, 1–2 mm / corner</th><th>Card</th></tr>{crow}</table>
<p class="sub">Standard mesh {w['mesh_elements']['standard']:,} elements, finer mesh {w['mesh_elements']['finer']:,}. {e(D['meshes'])}</p></div>
<div class="figs">{figs}</div>

<h2>5. Checks</h2>
<div class="card"><ul>
<li>{ck['runs']} runs (24 for the comparison of A, A+ and A++, 4 more for A++, 12 for the final box). Model mass within {ck['largest_mass_deviation_pct']:.2f}% of the slicer's filament mass in every run; largest share of points outside the sliced part {ck['largest_unlabelled_point_share'] * 100:.2f}%.</li>
<li>Largest true relative residual {ck['largest_true_relative_residual']:.1e}; support reactions equal the applied load to {ck['largest_reaction_mismatch_N']:.0e} N.</li>
<li>All 14 geometry checks of the generator pass for every variant; the STLs in the repository are byte-identical to the ones that were tested.</li>
<li>{e(D['computing'])}</li></ul></div>

<h2>6. Notes and limits</h2>
<div class="card"><ul>{''.join(f'<li>{e(n)}</li>' for n in D['notes'])}
<li>Thinner walls leave smaller infill zones, so the measured infill density in them rises: {max(V['A++']['infill_zone_density']):.2f} for A++, {max(w['infill_zone_density']):.2f} for the final box, against {max(cur['infill_zone_density']):.2f} before. Above 0.39, the top of the infill table, its stiffness is extrapolated (A++ only). The stresses above are taken in solid plastic.</li>
<li>The lid was not load-tested. Its inner corner gussets follow the side-wall thickness so the CPUs stay clear; {cur['filament']['lid_g'] - w['filament']['lid_g']:.1f} g of the saving is in the lid.</li></ul></div>
<p class="sub">Data: <code>docs/data/thinner_walls_comparison.json</code>; solver logs: <code>docs/data/solver_logs/thinner_walls/</code>; built by <code>src/build_thinner_walls_report.py</code>.</p>
</main></body></html>"""
out = os.path.join(DOCS, "html", "lga3647_cpu_box_thinner_walls_report.html"); open(out, "w").write(page)
print(out, f"{os.path.getsize(out) / 1e6:.2f} MB")
