"""Build the static (no JavaScript) HTML report in docs/ from docs/data and docs/images."""
import json, base64, io, os, html, csv, numpy as np
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs") + os.sep
YIELD, LAYER, N = 39.0, 16.4, 12
W = N * 0.112 * 9.81
D = json.load(open(OUT + "data/fea_results_before_after.json"))
B, M, F = D["before"], D["reinforced_same_height"], D["final"]
CASES = [("LC1_base_on_table", "Base on a table", f"Resting flat with {N} CPUs"), ("LC2_base_carried_by_ends", "Base bridged at both ends", "Supported only at the two short ends"),
         ("LC3_base_held_one_end", "Base held by one end", "Gripped at one short end, rest hangs free"), ("LC4_base_on_end_cpus_on_rails", "Box standing on its end", "CPU weight pushed onto rails and dividers"),
         ("LC5_lid_stack_100N", "Lid, 100 N stacked on top", "About six more loaded boxes on the lid"), ("LC6_lid_inverted_cpus", "Lid, box upside-down", f"All {N} CPUs resting inside the lid")]
pk = lambda r: r["vm_max_away_from_supports"]; zz = lambda r: max(r["szz_tension_max_away"], 0.0)
sf = lambda r: min(YIELD / max(pk(r), 1e-9), LAYER / zz(r) if zz(r) > 1e-9 else 1e9)
def img(path, alt, maxw=1200, q=80):
    im = Image.open(path).convert("RGB")
    if im.width > maxw: im = im.resize((maxw, int(im.height * maxw / im.width)))
    b = io.BytesIO(); im.save(b, "JPEG", quality=q, optimize=True)
    return f'<img alt="{html.escape(alt)}" src="data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()}">'
def fmt(v): return f"{v:.3f}" if v < 1 else f"{v:.2f}"
def rbar(x, y, w, h, cls, tip):      # horizontal bar: square at baseline, 4px rounded data end
    w = max(w, 1.5); r = min(4, w)
    return f'<path class="{cls} mark" d="M{x},{y}h{w - r:.1f}a{r},{r} 0 0 1 {r},{r}v{h - 2 * r}a{r},{r} 0 0 1 -{r},{r}h-{w - r:.1f}z"><title>{html.escape(tip)}</title></path>'
def col(x, y0, w, h, cls, tip):      # vertical column from baseline y0 upward
    h = max(h, 1.5); r = min(4, h)
    return f'<path class="{cls} mark" d="M{x},{y0}v-{h - r:.1f}a{r},{r} 0 0 1 {r},-{r}h{w - 2 * r}a{r},{r} 0 0 1 {r},{r}v{h - r:.1f}z"><title>{html.escape(tip)}</title></path>'
def pair_panel(name, sub, b, a, unit):
    Wd, L, R = 340, 52, 62; mx = max(b, a) * 1.0; sc = (Wd - L - R) / mx if mx > 0 else 0
    ch = (a - b) / b * 100 if b > 1e-9 else 0
    delta = f"{ch:+.0f}%" if abs(ch) >= 0.5 else "no change"
    s = [f'<svg viewBox="0 0 {Wd} 104" role="img" aria-label="{html.escape(name)}: before {fmt(b)} {unit}, after {fmt(a)} {unit}">',
         f'<text x="0" y="14" class="t1">{html.escape(name)}</text><text x="0" y="30" class="t3">{html.escape(sub)}</text>',
         f'<text x="{Wd}" y="14" text-anchor="end" class="t2b">{delta}</text>',
         f'<line x1="{L}" y1="40" x2="{L}" y2="98" class="axis"/>']
    for i, (lab, v, cls) in enumerate((("before", b, "s2"), ("after", a, "s1"))):
        y = 44 + i * 28
        s.append(f'<text x="{L - 6}" y="{y + 14}" text-anchor="end" class="t3">{lab}</text>' + rbar(L, y, v * sc, 20, cls, f"{name}, {lab}: {fmt(v)} {unit}")
                 + f'<text x="{L + max(v * sc, 1.5) + 6:.1f}" y="{y + 14}" class="t2">{fmt(v)}</text>')
    return '<div class="panel">' + "".join(s) + "</svg></div>"
def stage_chart(title, unit, vals, labels):
    Wd, L, R = 520, 176, 60; mx = max(vals); sc = (Wd - L - R) / mx
    s = [f'<svg viewBox="0 0 {Wd} {30 + 34 * len(vals)}" role="img" aria-label="{html.escape(title)}"><text x="0" y="14" class="t1">{html.escape(title)}</text>',
         f'<line x1="{L}" y1="24" x2="{L}" y2="{26 + 34 * len(vals)}" class="axis"/>']
    for i, (v, lab) in enumerate(zip(vals, labels)):
        y = 30 + i * 34
        s.append(f'<text x="{L - 8}" y="{y + 15}" text-anchor="end" class="t3">{html.escape(lab)}</text>' + rbar(L, y, v * sc, 22, "s1", f"{lab}: {fmt(v)} {unit}") + f'<text x="{L + v * sc + 6:.1f}" y="{y + 15}" class="t2">{fmt(v)} {unit}</text>')
    return '<div class="panel wide">' + "".join(s) + "</svg></div>"
def safety_chart():
    Wd, L, R, top = 440, 158, 58, 34; X = lambda v: L + np.log10(v) / 5 * (Wd - L - R); H = top + 34 * len(CASES) + 30
    s = [f'<svg viewBox="0 0 {Wd} {H}" role="img" aria-label="Safety factor per load case, final shape">']
    for d in range(6):
        x = X(10 ** d); lab = ["1", "10", "100", "1k", "10k", "100k"][d]
        s.append(f'<line x1="{x:.0f}" y1="{top - 6}" x2="{x:.0f}" y2="{H - 28}" class="grid"/><text x="{x:.0f}" y="{H - 12}" text-anchor="middle" class="t3">{lab}×</text>')
    s.append(f'<line x1="{X(1):.0f}" y1="{top - 6}" x2="{X(1):.0f}" y2="{H - 28}" class="limit"/><text x="{X(1) + 5:.0f}" y="{top - 12}" class="t3">1× = breaks</text>')
    for i, (cid, name, _) in enumerate(CASES):
        y = top + 12 + i * 34; vb, va = sf(B[cid]), sf(F[cid])
        s.append(f'<text x="{L - 12}" y="{y + 4}" text-anchor="end" class="t3">{name}</text><line x1="{X(1):.0f}" y1="{y}" x2="{X(va):.1f}" y2="{y}" class="stem"/>')
        if abs(np.log10(va / vb)) > 0.02:
            s.append(f'<circle cx="{X(vb):.1f}" cy="{y}" r="5" class="s2 ring mark"><title>{name}, before: {vb:,.1f}×</title></circle>')
        s.append(f'<circle cx="{X(va):.1f}" cy="{y}" r="6" class="s1 ring mark"><title>{name}, after: {va:,.1f}×</title></circle><text x="{X(va) + 12:.1f}" y="{y + 4}" class="t2">{va:,.0f}×</text>' if va >= 10 else
                 f'<circle cx="{X(va):.1f}" cy="{y}" r="6" class="s1 ring mark"><title>{name}, after: {va:,.1f}×</title></circle><text x="{X(va) + 12:.1f}" y="{y + 4}" class="t2">{va:.1f}×</text>')
    return '<div class="panel full"><div style="max-width:640px;margin:0 auto">' + "".join(s) + "</svg></div></div>"
def pcm_chart():
    rows = list(csv.reader(open(OUT + "data/lab_machine_memory_bandwidth_intel_pcm.csv")))[2:]
    sec = lambda t: int(t[:2]) * 3600 + int(t[3:5]) * 60 + float(t[6:])
    t = np.array([sec(r[1]) for r in rows]); t = (t - t[0]) / 60
    g = lambda i: np.array([float(r[i]) if r[i].strip() else 0.0 for r in rows]) / 1000
    ser = [("System total", g(130), "s1"), ("Socket 0", g(62), "s2"), ("Socket 1", g(123), "s3")]
    k = 4; n = len(t) // k; tt = t[:n * k].reshape(n, k).mean(1)
    Wd, Hh, L, R, T, Bm = 760, 300, 44, 96, 30, 36; X = lambda m: L + m / 35 * (Wd - L - R); Y = lambda v: T + (1 - v / 80) * (Hh - T - Bm)
    s = [f'<svg viewBox="0 0 {Wd} {Hh}" role="img" aria-label="Memory bandwidth over time on the lab machine">']
    for v in (0, 20, 40, 60, 80): s.append(f'<line x1="{L}" y1="{Y(v):.0f}" x2="{Wd - R}" y2="{Y(v):.0f}" class="grid"/><text x="{L - 6}" y="{Y(v) + 4:.0f}" text-anchor="end" class="t3">{v}</text>')
    for m in range(0, 36, 5): s.append(f'<text x="{X(m):.0f}" y="{Hh - 18}" text-anchor="middle" class="t3">{m}</text>')
    s.append(f'<text x="{(L + Wd - R) / 2:.0f}" y="{Hh - 3}" text-anchor="middle" class="t3">minutes since recording start</text><text x="{L - 6}" y="{T - 12}" text-anchor="end" class="t3">GB/s</text>')
    for a, b_, lab in ((0, 3.75, "40 proc."), (6.0, 18.9, "Batched variant, 40 proc. (slower, not adopted)"), (27.7, 28.5, "4"), (29.1, 29.85, "20"), (30.5, 31.25, "40")):
        s.append(f'<rect x="{X(a):.1f}" y="{T}" width="{X(b_) - X(a):.1f}" height="{Hh - T - Bm}" class="band"/><text x="{(X(a) + X(b_)) / 2:.1f}" y="{T - 6}" text-anchor="middle" class="t3">{lab}</text>')
    for name, v, cls in ser:
        vv = v[:n * k].reshape(n, k).mean(1)
        pts = " ".join(f"{X(a):.1f},{Y(min(b_, 80)):.1f}" for a, b_ in zip(tt, vv))
        s.append(f'<polyline points="{pts}" class="line {cls}l"><title>{name}</title></polyline>')
    for i, (name, v, cls) in enumerate(ser):
        s.append(f'<line x1="{Wd - R + 10}" y1="{T + 14 + i * 20}" x2="{Wd - R + 28}" y2="{T + 14 + i * 20}" class="line {cls}l"/><text x="{Wd - R + 33}" y="{T + 18 + i * 20}" class="t3">{name}</text>')
    return '<div class="panel full scroll"><div style="min-width:640px">' + "".join(s) + "</svg></div></div>"
def col_chart(title, unit, vals, labels, f="{:.0f}"):
    Wd, Hh, base = 250, 190, 150; mx = max(vals); bw = 24; gap = (Wd - 40) / len(vals)
    s = [f'<svg viewBox="0 0 {Wd} {Hh}" role="img" aria-label="{html.escape(title)}"><text x="0" y="14" class="t1">{html.escape(title)}</text><line x1="14" y1="{base}" x2="{Wd - 14}" y2="{base}" class="axis"/>']
    for i, (v, lab) in enumerate(zip(vals, labels)):
        x = 20 + gap * i + (gap - bw) / 2; h = v / mx * 100
        s.append(col(x, base, bw, h, "s1", f"{lab} processes: {f.format(v)} {unit}") + f'<text x="{x + bw / 2:.1f}" y="{base - h - 6:.1f}" text-anchor="middle" class="t2">{f.format(v)}</text><text x="{x + bw / 2:.1f}" y="{base + 16}" text-anchor="middle" class="t3">{lab}</text>')
    s.append(f'<text x="{Wd / 2}" y="{Hh - 6}" text-anchor="middle" class="t3">assembly processes</text>')
    return '<div class="panel">' + "".join(s) + "</svg></div>"

L5 = [B["LC5_lid_stack_100N"], M["LC5_lid_stack_100N"], F["LC5_lid_stack_100N"]]; stg = ["Original lid", "Chamfer + gussets", "Final: + 3.6 mm top"]
cpu = [c[0] for c in CASES if c[0] != "LC5_lid_stack_100N"]; sf_cpu = min(sf(F[c]) for c in cpu); sf5b, sf5 = sf(L5[0]), sf(L5[2])
trow = "".join(f"<tr><td>{n}</td><td class=num>{pk(B[c]):.3f}</td><td class=num>{pk(F[c]):.3f}</td><td class=num>{zz(B[c]):.3f}</td><td class=num>{zz(F[c]):.3f}</td><td class=num>{B[c]['disp_max']:.3f}</td><td class=num>{F[c]['disp_max']:.3f}</td><td class=num>{sf(B[c]):,.1f}×</td><td class=num>{sf(F[c]):,.1f}×</td></tr>" for c, n, _ in CASES)
figs = "".join(f"<figure>{img(OUT + f'images/stress/{c}.png', n, 900)}<figcaption><b>{n}.</b> {d}. Peak {pk(F[c]):.3g} MPa, deflection {F[c]['disp_max']:.2g} mm.</figcaption></figure>" for c, n, d in CASES if c != "LC5_lid_stack_100N")
css = """:root{--bg:#f4f4f2;--surface:#fcfcfb;--line:#e3e2dd;--t1:#0b0b0b;--t2:#52514e;--t3:#6f6e69;--s1:#2a78d6;--s2:#eb6834;--s3:#1baf7a;--good:#0ca30c;--crit:#d03b3b;--band:rgba(0,0,0,.05)}
@media (prefers-color-scheme:dark){:root{--bg:#111110;--surface:#1a1a19;--line:#33332f;--t1:#f0efec;--t2:#c3c2b7;--t3:#9c9b93;--s1:#3987e5;--s2:#d95926;--s3:#199e70;--band:rgba(255,255,255,.06)}}
*{box-sizing:border-box}body{font:16px/1.5 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:var(--t1);background:var(--bg);margin:0}
main{max-width:1080px;margin:0 auto;padding:16px}h1{font-size:26px;line-height:1.2;margin:.4em 0 .2em}h2{font-size:20px;margin:1.8em 0 .5em}p{margin:.5em 0}.mut{color:var(--t3);font-size:14px}
.card,.panel,figure,.tile{background:var(--surface);border:1px solid var(--line);border-radius:12px}.card{padding:14px 16px;margin:12px 0;border-left:6px solid var(--good)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0}.tile{padding:12px 14px}.tile .l{color:var(--t3);font-size:13px}.tile .v{font-size:24px;font-weight:650;line-height:1.25}.tile .d{color:var(--t2);font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}.panel{padding:12px 14px}.panel.wide{grid-column:span 1}.panel.full{margin:10px 0}.scroll{overflow-x:auto}
svg{display:block;width:100%;height:auto;font-family:inherit}svg text{font-size:12px}.t1{fill:var(--t1);font-weight:600;font-size:13px}.t2{fill:var(--t1)}.t2b{fill:var(--t2);font-weight:600}.t3{fill:var(--t3);font-size:11.5px}
.s1{fill:var(--s1)}.s2{fill:var(--s2)}.s3{fill:var(--s3)}.ring{stroke:var(--surface);stroke-width:2}.mark:hover{filter:brightness(1.15)}
.line{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}.s1l{stroke:var(--s1)}.s2l{stroke:var(--s2)}.s3l{stroke:var(--s3)}
.axis{stroke:var(--t3);stroke-width:1}svg .grid{stroke:var(--line);stroke-width:1}.stem{stroke:var(--line);stroke-width:2}.limit{stroke:var(--crit);stroke-width:1.5}.band{fill:var(--band)}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--t2);margin:6px 2px}.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
img{max-width:100%;height:auto;display:block;border-radius:8px}figure{margin:10px 0;padding:8px}figcaption{font-size:14px;color:var(--t2);padding:6px 4px 2px}.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
table{border-collapse:collapse;width:100%;font-size:14px;background:var(--surface)}th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{color:var(--t2);font-weight:600}.num{text-align:right;white-space:nowrap}td:first-child{min-width:160px}
details{margin:10px 0}summary{cursor:pointer;color:var(--t2);font-size:14px}li{margin:.25em 0}"""
legend = '<div class="legend"><span><i style="background:var(--s2)"></i>before reinforcement</span><span><i style="background:var(--s1)"></i>after reinforcement</span></div>'
doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LGA-3647 12-CPU box: visual report</title><style>{css}</style></head><body><main>
<h1>LGA-3647 12-CPU box: visual report</h1>
<p class=mut>Reinforcement, PETG printability and strength, from simulation and slicer analysis. Nothing has been physically printed or load-tested.</p>
<div class=card><b>The box prints in PETG without supports and carries {N} CPUs with a wide margin. The lid, its weakest part, is now stiffer and less stressed.</b><br>
With 100 N stacked on the lid the safety factor rose from {sf5b:.1f}× to {sf5:.1f}× and the sag fell from {L5[0]['disp_max']:.2f} to {L5[2]['disp_max']:.2f} mm. From CPU weight alone the smallest safety factor is {sf_cpu:.0f}×.</div>
<div class=tiles>
<div class=tile><div class=l>Closed size</div><div class=v>88 × 130 × 64</div><div class=d>mm (88.3 × 129.8 × 63.6), 0.73 L</div></div>
<div class=tile><div class=l>Payload</div><div class=v>{N * 0.112:.2f} kg</div><div class=d>{N} CPUs × 112 g</div></div>
<div class=tile><div class=l>Smallest safety factor</div><div class=v>{sf_cpu:.0f}×</div><div class=d>CPU weight; {sf5:.1f}× with 100 N stacked</div></div>
<div class=tile><div class=l>Print time</div><div class=v>14 h 25 m</div><div class=d>base 10 h 51 m + lid 3 h 34 m; +28 min vs unreinforced</div></div>
<div class=tile><div class=l>Filament</div><div class=v>249 g</div><div class=d>PETG, both parts; +3 g vs unreinforced</div></div></div>
<figure>{img(OUT + 'images/renders/lga3647_cpu_box_01_front_right.png', 'Box loaded with 12 CPUs', 1200)}</figure>

<h2>1. What was reinforced</h2>
<p>The plain 12-CPU box was simulated first. Its three highest-stress spots were sharp inside corners, and each got a targeted change. The outer footprint and the slots are unchanged; the box is 0.6 mm taller.</p>
<figure>{img(OUT + 'images/reinforcement_before_after_sections.png', 'Before and after cross-sections of the three reinforced spots', 1400)}<figcaption><b>Left:</b> lid ceiling corner, with a 1.5 mm chamfer all round and a 3 mm gusset on the long sides; the lid top also went from 3.0 to 3.6 mm. <b>Middle:</b> 1 mm fillet at the plinth step. <b>Right:</b> 1.2 mm fillet joining each divider to the side wall, 0.8 mm clear of the CPU.</figcaption></figure>

<h2>2. The lid: where the gain is</h2>
<div class=grid>{stage_chart("Peak stress with 100 N stacked on the lid", "MPa", [pk(r) for r in L5], stg)}{stage_chart("Lid sag with 100 N stacked on the lid", "mm", [r['disp_max'] for r in L5], stg)}</div>
<p class=mut>The chamfer and gussets alone cut the peak stress by about 13%. Most of the rest comes from the thicker top, because the lid bends as a plate across its 84 mm width. The lid touches the 11 dividers after 0.2 mm of sag and they then share the load; the model ignores that, so these are upper bounds.</p>
<div class=two><figure>{img(OUT + 'images/stress/LC5_before.png', 'Lid before reinforcement', 900)}<figcaption><b>Before.</b> Peak {pk(L5[0]):.2f} MPa at the sharp ceiling corner, sag {L5[0]['disp_max']:.2f} mm.</figcaption></figure>
<figure>{img(OUT + 'images/stress/LC5_lid_stack_100N.png', 'Lid after reinforcement', 900)}<figcaption><b>After.</b> Peak {pk(L5[2]):.2f} MPa, sag {L5[2]['disp_max']:.2f} mm. Each picture has its own colour scale.</figcaption></figure></div>

<h2>3. Every load case, before and after</h2>
<p><b>Peak stress (MPa).</b> Each panel has its own scale, because the cases differ by a factor of several thousand.</p>{legend}
<div class=grid>{''.join(pair_panel(n, d, pk(B[c]), pk(F[c]), 'MPa') for c, n, d in CASES)}</div>
<p style="margin-top:1.2em"><b>Largest deflection (mm).</b></p>{legend}
<div class=grid>{''.join(pair_panel(n, d, B[c]['disp_max'], F[c]['disp_max'], 'mm') for c, n, d in CASES)}</div>
<ul><li><b>Only the lid gained meaningfully.</b> The base margins were already large.</li>
<li><b>Divider fillets:</b> the box is 6% stiffer standing on its end, but the peak stress there did not fall (0.31 → 0.33 MPa); it moved to the top end of a fillet.</li></ul>
<p><b>Safety factor per load case</b> (log scale): the lower of yield strength over peak stress and layer-bond strength over across-layer tension.</p>{legend}
{safety_chart()}
<details><summary>Table view of all numbers</summary><div class=scroll><table><tr><th rowspan=2>Load case</th><th colspan=2>Peak stress (MPa)</th><th colspan=2>Across-layer tension (MPa)</th><th colspan=2>Deflection (mm)</th><th colspan=2>Safety factor</th></tr>
<tr><th>before</th><th>after</th><th>before</th><th>after</th><th>before</th><th>after</th><th>before</th><th>after</th></tr>{trow}</table></div>
<p class=mut>Lid with 100 N, chamfer and gussets only (3.0 mm top): peak {pk(L5[1]):.2f} MPa, across-layer tension {zz(L5[1]):.2f} MPa, sag {L5[1]['disp_max']:.3f} mm, safety factor {sf(L5[1]):.1f}×. Limits used: yield 39 MPa, layer bond 16.4 MPa. Peak stress is taken away from the clamped supports.</p></details>

<h2>4. Stress pictures, final shape</h2>
<div class=two>{figs}</div>

<h2>5. Printing in PETG</h2>
<div class=tiles>
<div class=tile><div class=l>Base</div><div class=v>10 h 51 m</div><div class=d>174 g, 299 layers, upright</div></div>
<div class=tile><div class=l>Lid</div><div class=v>3 h 34 m</div><div class=d>75 g, 208 layers, upside-down</div></div>
<div class=tile><div class=l>Supports</div><div class=v>None</div><div class=d>sliced with supports off, no errors</div></div>
<div class=tile><div class=l>Longest bridge</div><div class=v>16 mm</div><div class=d>roof of each divider window</div></div></div>
<p class=mut>Sliced with Creality Print for the Ender-3 V3 SE: 0.4 mm nozzle, 0.20 mm layers, 4 walls, 15% infill, 240/235 °C nozzle, 70 °C bed. The new fillets, chamfers and gussets add no overhangs. The only overhang steeper than 45° is the 0.6 mm-deep engraved lettering.</p>
<figure>{img(OUT + 'images/renders/lga3647_cpu_box_all_angles.png', 'Nine views of the box with CPUs', 1500)}</figure>

<h2>6. Compute: memory bandwidth on the lab machine</h2>
<p>Recorded with Intel PCM once a second while the lab machine (2 × Xeon Gold 6230, 40 cores) assembled stiffness matrices.</p>
{pcm_chart()}
<div class=grid>{col_chart("Memory traffic (GB/s)", "GB/s", [37, 69, 69], ["4", "20", "40"])}{col_chart("Instructions per cycle", "", [0.43, 0.16, 0.11], ["4", "20", "40"], "{:.2f}")}{col_chart("Instructions in a 75 s window (billions)", "billion", [367, 511, 583], ["4", "20", "40"])}</div>
<p class=mut>The assembly is limited by memory, not by core count: traffic levels off at about 69 GB/s from 20 processes on, and ten times the processes complete well under twice the work (each 75 s window includes about 30 s of single-threaded mesh loading, so these figures are indicative). The machine has two memory modules per socket, so only two of six channels are in use. In the full-length runs socket 0 stayed at its 34 GB/s limit while socket 1 was mostly idle. Memory bandwidth was not recorded on the training machine: Intel PCM does not support its AMD CPU and the kernel counters need root access.</p>

<p><b>Follow-up: assembly moved to the RTX 4090.</b> The stiffness matrix is now built on the GPU with CuPy instead of on CPU cores, which removes this bottleneck.</p>
<div class=tiles>
<div class=tile><div class=l>Lid matrix on 40 lab CPU cores</div><div class=v>351 s</div><div class=d>713,281 elements, 3.4 million unknowns</div></div>
<div class=tile><div class=l>Same matrix on the RTX 4090</div><div class=v>2.3 s</div><div class=d>about 7 GB of GPU memory</div></div>
<div class=tile><div class=l>Base matrix on the RTX 4090</div><div class=v>1.7 s</div><div class=d>324 s on the lab CPU cores</div></div>
<div class=tile><div class=l>All 12 load cases, rerun</div><div class=v>18 min</div><div class=d>two at a time on the 4090; one case alone takes 83–107 s, was up to 24 minutes</div></div></div>
<p class=mut>Checked two ways: on a small mesh the GPU matrix equals the CPU matrix to rounding error (relative difference 1e-15), and two full load cases rerun on the same meshes reproduce the earlier stresses and deflections to six digits. The before/after numbers in this report come from a complete rerun with GPU assembly on freshly generated meshes; deflections match the first run to four digits and corner peak stresses within about 5%.</p>

<h2>7. Limits of this check</h2>
<ul><li><b>No physical test.</b> Fit, the lid's click detent and single-CPU removal are untested.</li>
<li><b>Corner stresses are estimates</b> that depend on mesh size; the same 0.5–0.6 mm mesh was used before and after, so the comparison is like for like.</li>
<li><b>Solid material assumed</b>; the real lid top and floor have 15% infill in the middle.</li>
<li><b>Material numbers are from data sheets</b>, not from your filament. Drops, heat and creep were not simulated.</li>
<li><b>ESD:</b> plain PETG is insulating; use ESD-safe PETG or an antistatic liner.</li></ul>
<p class=mut>Method: linear-elastic finite elements, {F['LC1_base_on_table']['dofs'] / 1e6:.1f} million unknowns for the base and {F['LC5_lid_stack_100N']['dofs'] / 1e6:.1f} million for the lid, all 12 before/after runs assembled and solved on an RTX 4090; an earlier run of the same cases was cross-checked with a different solver on the lab machine. CPU data: Intel TMSDG 616776. Material data: Prusament and Ultimaker PETG data sheets.</p>
</main></body></html>"""
p = OUT + "lga3647_cpu_box_visual_report_reinforcement_petg_strength.html"
open(p, "w").write(doc); print(p, round(os.path.getsize(p) / 1e6, 2), "MB", "scripts:", doc.count("<script"))
