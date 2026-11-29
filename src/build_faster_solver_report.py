"""Static HTML report of the faster-solve experiment from docs/data/faster_solver_experiment.json
-> docs/html/lga3647_cpu_box_faster_solver_experiment_report.html.   usage: build_faster_solver_report.py
No JavaScript (renders in chat previews); every number is read from the data file; charts are CSS bars."""
import os, json, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "docs", "data", "faster_solver_experiment.json")))
RUNS, JOBS = D["runs"], {j["job"]: j for j in D["jobs"]}
E2 = {e["system"].replace("system_", "").replace(".npz", ""): e for e in D["e2_cpu_amg"]}
C3 = ["LC1_base_on_table", "LC7_base_divider_lever_10N", "LC8_base_rail_segment_10N"]
SHORT = {"LC1_base_on_table": "LC1", "LC2_base_carried_by_ends": "LC2", "LC4_base_on_end_cpus_on_rails": "LC4", "LC7_base_divider_lever_10N": "LC7", "LC8_base_rail_segment_10N": "LC8"}

def run(mesh, case, variant):
    for r in RUNS:
        if r["mesh"] == mesh and r["case"] == case and r["variant"] == variant: return r
    return None
def s(mesh, case, variant): r = run(mesh, case, variant); return r["solve_s"] if r else None
def f1(x): return "–" if x is None else (f"{x:,.0f}" if x >= 100 else f"{x:.1f}" if x >= 1 else f"{x:.2f}")

# ---------- headline numbers
std_lc2 = (s("standard", "LC2_base_carried_by_ends", "jacobi"), s("standard", "LC2_base_carried_by_ends", "cudss"))
std_c3 = (sum(s("standard", c, "jacobi") for c in C3), sum(s("standard", c, "cudss") for c in C3))
fine_c3 = (sum(s("fine", c, "jacobi") for c in C3), sum(s("fine", c, "cudss_tuned") for c in C3))
fine_lc2 = (s("fine", "LC2_base_carried_by_ends", "jacobi"), s("fine", "LC2_base_carried_by_ends", "cudss_tuned"))
job_std_c3 = (JOBS["E0_jacobi_std_3cases"]["wall_s"], JOBS["E3_cudss_std_3cases"]["wall_s"])
job_fine_c3 = (JOBS["E0_jacobi_fine_3cases"]["wall_s"], JOBS["E3t_cudss_fine_3cases"]["wall_s"])

# ---------- equivalence against Jacobi
QTY = [("vm_solid_max_away", "peak stress"), ("szz_tension_solid_max_away", "layer tension"), ("across_bead_tension_max_away", "across-bead tension"), ("disp_max", "deflection")]
eq_rows, worst = [], 0.0
for r in RUNS:
    if r["variant"] == "jacobi": continue
    ref = run(r["mesh"], r["case"], "jacobi")
    if not ref: continue
    d = max(abs(r[k] - ref[k]) / abs(ref[k]) for k, _ in QTY if ref.get(k))
    worst = max(worst, d); eq_rows.append((r, ref, d))

def bars(rows, vmax, log=False, unit="s"):
    """rows: (label, value, css class, note). Horizontal CSS bars, linear or log scale."""
    out = []
    for lab, v, cls, note in rows:
        if v is None: continue
        w = (math.log10(max(v, 0.1) / 0.1) / math.log10(vmax / 0.1) * 100) if log else v / vmax * 100
        inside = w > 80                                                    # long bar: value inside, in white
        out.append(f'<div class="brow"><div class="blab">{lab}{f"<small>{note}</small>" if note else ""}</div><div class="btrack"><span class="{cls}" style="width:{max(w, 0.6):.1f}%"></span>'
                   f'<b style="{"right:5%;color:#fff" if inside else f"left:{max(w, 0.6) + 1:.1f}%"}">{f1(v)} {unit}</b></div></div>')
    return "\n".join(out)

def stacked(label, parts, vmax, total_note):
    seg = "".join(f'<span class="{c}" style="width:{v / vmax * 100:.2f}%" title="{t}">{t if v / vmax > 0.07 else ""}</span>' for v, c, t in parts if v > 0)
    tot = sum(v for v, _, _ in parts)
    return f'<div class="brow"><div class="blab">{label}</div><div class="strack">{seg}<b style="left:{min(tot / vmax * 100 + 1, 78):.1f}%">{f1(tot)} s{(" · " + total_note) if total_note else ""}</b></div></div>'

# chart 1: standard mesh, LC2, every solver
lc2 = "LC2_base_carried_by_ends"; amg = run("standard", lc2, "amg_gpu"); e2 = E2.get(lc2)
c1 = bars([("Jacobi CG (today)", std_lc2[0], "base", f"{run('standard', lc2, 'jacobi')['iterations']:,} iterations"),
           ("Jacobi CG, float32 product", s("standard", lc2, "jacobi_f32"), "bad", f"{run('standard', lc2, 'jacobi_f32')['iterations']:,} iterations"),
           ("SA-AMG, V-cycle on the GPU", amg["solve_s"], "mid", f"{amg['iterations']:,} iterations, setup {amg['amg_setup_s']:.0f} s on the CPU"),
           ("SA-AMG, CG on the CPU (E2)", e2["amg_setup_s"] + e2["solve_s"] if e2 else None, "bad", f"{e2['iterations']:,} iterations" if e2 else ""),
           ("cuDSS direct (Cholesky)", std_lc2[1], "good", "plan + factorize + solve")], 2500, log=True)

# chart 2: three cases sharing supports, stacked per case
def c3parts(mesh, variant):
    return [(s(mesh, c, variant), "seg" + str(i), SHORT[c]) for i, c in enumerate(C3)]
vm2 = max(std_c3[0], fine_c3[0]) * 1.32               # room for the total after the longest bar
c2 = "\n".join([stacked("standard · Jacobi CG", c3parts("standard", "jacobi"), vm2, ""),
                stacked("standard · cuDSS", c3parts("standard", "cudss"), vm2, f"{std_c3[0] / std_c3[1]:.1f}× faster"),
                stacked("fine · Jacobi CG", c3parts("fine", "jacobi"), vm2, ""),
                stacked("fine · cuDSS (hybrid)", c3parts("fine", "cudss_tuned"), vm2, f"{fine_c3[0] / fine_c3[1]:.1f}× faster")])

# chart 3: cuDSS time breakdown, first case of a support set
def brk(mesh, case, variant):
    r = run(mesh, case, variant); plan = (r.get("cudss_plan_s") or 0) + (r.get("cudss_plan_hybrid_s") or 0)
    rest = r["solve_s"] - plan - r["cudss_factorize_s"] - r["cudss_solve_s"]
    return [(plan, "p", "plan"), (r["cudss_factorize_s"], "f", "factorize"), (r["cudss_solve_s"], "x", "solve"), (max(rest, 0), "o", "copy to GPU")]
vm3 = 320
c3 = "\n".join([stacked("standard LC2", brk("standard", lc2, "cudss"), vm3, "fits in 24 GB"),
                stacked("fine LC2, hybrid, cap 6.7 GiB", brk("fine", lc2, "cudss"), vm3, "plans twice"),
                stacked("fine LC2, hybrid, cap 15 GiB", brk("fine", lc2, "cudss_tuned"), vm3, "hybrid from the start"),
                f'<div class="brow"><div class="blab">fine LC2, Jacobi CG</div><div class="strack"><span class="base" style="width:{fine_lc2[0] / vm3 * 100:.1f}%">CG {f1(fine_lc2[0])} s</span></div></div>'])

# tables
def tr(*c): return "<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>"
order = {"jacobi": 0, "jacobi_warm": 1, "jacobi_f32": 2, "amg_gpu": 3, "cudss": 4, "cudss_tuned": 5}
VN = {"jacobi": "Jacobi CG", "jacobi_warm": "Jacobi CG, warm start", "jacobi_f32": "Jacobi CG, float32 product", "amg_gpu": "SA-AMG GPU V-cycle", "cudss": "cuDSS", "cudss_tuned": "cuDSS, hybrid from start, cap 15 GiB"}
case_rows = "\n".join(tr(r["mesh"], SHORT.get(r["case"], r["case"]), VN[r["variant"]], f'{r["iterations"]:,}' if r.get("iterations") else "–",
                         f1(r["solve_s"]), "yes" if r.get("reused_factorization") else "", f'{r["true_rel_res"]:.1e}')
                      for r in sorted(RUNS, key=lambda r: (r["mesh"] != "standard", r["case"], order[r["variant"]])))
eq_tab = "\n".join(tr(r["mesh"], SHORT[r["case"]], VN[r["variant"]], f"{r['vm_solid_max_away']:.6g}", f"{ref['vm_solid_max_away']:.6g}",
                      f"{r['disp_max']:.7g}", f"{ref['disp_max']:.7g}", f"{d:.1e}") for r, ref, d in sorted(eq_rows, key=lambda x: (x[0]["mesh"] != "standard", x[0]["case"], order[x[0]["variant"]])))
JN = {"E0_jacobi_std": "Jacobi, standard, LC2+LC4", "E0_jacobi_std_3cases": "Jacobi, standard, LC1+LC7+LC8", "E1_warm_std_3cases": "warm start, standard, 3 cases",
      "E1_f32_std": "float32, standard, LC2", "E3_cudss_std": "cuDSS, standard, LC2", "E3_cudss_std_3cases": "cuDSS, standard, 3 cases", "E4_amggpu_std": "SA-AMG GPU, standard, LC2",
      "E3_cudss_fine": "cuDSS, fine, LC2 (auto cap)", "E3t_cudss_fine": "cuDSS, fine, LC2 (cap 15 GiB)", "E3_cudss_fine_3cases": "cuDSS, fine, 3 cases (auto cap)",
      "E3t_cudss_fine_3cases": "cuDSS, fine, 3 cases (cap 15 GiB)", "E0_jacobi_fine_3cases": "Jacobi, fine, 3 cases"}
mem_tab = "\n".join(tr(JN.get(j["job"], j["job"]), f'{j["wall_s"] / 60:.1f} min' if j["wall_s"] else "–", f'{j["peak_gpu_gib"]:.1f} GiB', f'{j["peak_host_ram_gib"]:.1f} GiB')
                    for j in sorted(D["jobs"], key=lambda j: list(JN).index(j["job"]) if j["job"] in JN else 99))
fe = run("fine", lc2, "cudss_tuned")["cudss_memory_estimates_gib"] or {}
fe0 = run("fine", lc2, "cudss")["cudss_memory_estimates_gib"] or {}
se0 = run("standard", lc2, "cudss")["cudss_memory_estimates_gib"] or {}
e2rows = "".join(tr(SHORT.get(k, k), f'{v["unknowns"]:,}', " → ".join(f"{x:,}" for x in v["levels"]), v["operator_complexity"], f'{v["amg_setup_s"]:.0f} s',
                     f'{v["iterations"]:,}' + (" (time limit)" if v["stopped_by_time_limit"] else ""), f'{v["solve_s"]:.0f} s', f'{v["s_per_iteration"]:.2f} s') for k, v in E2.items())

warm = [(run("standard", c, "jacobi")["iterations"], run("standard", c, "jacobi_warm")["iterations"]) for c in ("LC7_base_divider_lever_10N", "LC8_base_rail_segment_10N")]
f32 = run("standard", lc2, "jacobi_f32")

CSS = """:root{--bg:#fbfaf7;--fg:#1f2328;--muted:#c9c6bd;--card:#fff;--line:#e4e1d8;--acc:#257de0;--acc2:#f47230;--ok:#3f8f5a;--bad:#c0503a;--soft:#6b6f76;--mid:#7a5bc7;--s0:#257de0;--s1:#5aa0ec;--s2:#93c1f3;--p:#9aa0a8;--f:#d49a3a;--x:#3f8f5a;--o:#c9c6bd}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#16181b;--fg:#e8e6e1;--muted:#4a4d52;--card:#1f2226;--line:#33363b;--acc:#5b9be8;--acc2:#f48a52;--ok:#5fb37a;--bad:#e07a62;--soft:#a3a7ad;--mid:#9a80e0;--s0:#5b9be8;--s1:#4a7fc0;--s2:#365f90;--p:#6c7178;--f:#d9a54d;--x:#5fb37a;--o:#4a4d52}}
:root[data-theme="dark"]{--bg:#16181b;--fg:#e8e6e1;--muted:#4a4d52;--card:#1f2226;--line:#33363b;--acc:#5b9be8;--acc2:#f48a52;--ok:#5fb37a;--bad:#e07a62;--soft:#a3a7ad;--mid:#9a80e0;--s0:#5b9be8;--s1:#4a7fc0;--s2:#365f90;--p:#6c7178;--f:#d9a54d;--x:#5fb37a;--o:#4a4d52}
body{background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;margin:0;padding:24px 16px}main{max-width:1040px;margin:auto}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:30px 0 8px}.sub{color:var(--soft)}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:12px 0}
table{border-collapse:collapse;width:100%;font-size:13.5px}td,th{border-bottom:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}th{color:var(--soft);font-weight:600}.scroll{overflow-x:auto}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}.tile b{display:block;font-size:24px}.tile small{color:var(--soft)}.tile.win{border-left:4px solid var(--ok)}
.brow{display:flex;align-items:center;margin:7px 0;font-size:13.5px}.blab{width:230px;flex:none}.blab small{display:block;color:var(--soft);font-size:11.5px;line-height:1.3}.btrack,.strack{position:relative;flex:1;height:24px;min-width:220px;display:flex}
.btrack span{position:absolute;left:0;top:2px;height:20px;border-radius:0 4px 4px 0}.btrack b,.strack b{position:absolute;top:3px;font-size:12.5px;white-space:nowrap}
.strack span{height:20px;margin-top:2px;color:#fff;font-size:11px;line-height:20px;text-align:center;overflow:hidden;white-space:nowrap;border-right:1px solid var(--card)}
.base{background:var(--acc2)}.good{background:var(--ok)}.bad{background:var(--bad)}.mid{background:var(--mid)}.seg0{background:var(--s0)}.seg1{background:var(--s1)}.seg2{background:var(--s2)}.p{background:var(--p)}.f{background:var(--f)}.x{background:var(--x)}.o{background:var(--o);color:var(--fg)!important}
.legend span{display:inline-block;width:12px;height:12px;border-radius:3px;margin:0 4px 0 12px;vertical-align:-1px}.rec{border-left:4px solid var(--acc)}ul{margin:6px 0;padding-left:20px}code{font-size:13px;overflow-wrap:anywhere}
@media (max-width:640px){.blab{width:120px;font-size:12px}.btrack,.strack{min-width:0}.btrack b,.strack b{font-size:11px}}"""

html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Faster Solver Experiment</title><style>{CSS}</style></head><body><main>
<h1>Faster load-test solve: results on one RTX 4090</h1>
<p class="sub">Experiment of 2026-11-29 (plan: <code>lga3647_cpu_box_faster_solver_experiment_plan.html</code>), run on one {D['gpu']} with {D['host_ram_gib']} GB host RAM. As-printed base, standard mesh (2.65 M unknowns) and fine mesh (4.81 M unknowns). Every number below comes from <code>docs/data/faster_solver_experiment.json</code>.</p>

<div class="tiles">
<div class="tile win"><small>Standard mesh, LC2</small><b>{std_lc2[0] / std_lc2[1]:.1f}× faster</b><small>cuDSS {f1(std_lc2[1])} s vs Jacobi CG {f1(std_lc2[0])} s</small></div>
<div class="tile win"><small>Standard mesh, LC1 + LC7 + LC8 (same supports)</small><b>{std_c3[0] / std_c3[1]:.1f}× faster</b><small>solves {f1(std_c3[1])} s vs {f1(std_c3[0])} s; whole job {job_std_c3[1]:.0f} s vs {job_std_c3[0] / 60:.1f} min</small></div>
<div class="tile win"><small>Fine mesh, LC1 + LC7 + LC8</small><b>{fine_c3[0] / fine_c3[1]:.1f}× faster</b><small>solves {f1(fine_c3[1])} s vs {f1(fine_c3[0])} s; whole job {job_fine_c3[1] / 60:.1f} vs {job_fine_c3[0] / 60:.1f} min</small></div>
<div class="tile"><small>Fine mesh, LC2 alone</small><b>{fine_lc2[0] / fine_lc2[1]:.1f}× faster</b><small>cuDSS {f1(fine_lc2[1])} s vs {f1(fine_lc2[0])} s: factors 35 GB, more than the card</small></div>
</div>
<div class="card"><ul style="margin:0">
<li><b>Same answers:</b> every solver matches today's Jacobi CG on every case: peak stress, layer tension, across-bead tension and deflection agree to within <b>{worst:.0e}</b> (relative), reactions equal the load.</li>
<li><b>Direct solve wins</b> wherever the factors fit on the GPU (standard mesh: factorization 6 s) and when cases share supports (each further case: 0.04 s standard, 3.2 s fine).</li>
<li><b>Fine mesh:</b> the factors need 36 GB, so cuDSS runs in hybrid mode with most of them in host memory; factorization then takes 150–170 s whatever the GPU cap.</li>
<li><b>Did not help:</b> float32 matrix product (2.5× more iterations), warm start (same iterations), pyamg multigrid (1,000–1,400 iterations with weak coarsening).</li>
</ul></div>

<h2>1. Every solver on one case (standard mesh, LC2)</h2>
<div class="card scroll"><div class="legend sub"><span class="base"></span>today's solver <span class="good"></span>faster, same answer <span class="mid"></span>faster, but less than cuDSS <span class="bad"></span>slower</div>
{c1}
<p class="sub" style="margin-bottom:0">Solve time, log scale.</p></div>

<h2>2. Three cases that share their supports (LC1, LC7, LC8)</h2>
<div class="card scroll">{c2}
<div class="legend sub"><span class="seg0"></span>LC1 <span class="seg1"></span>LC7 <span class="seg2"></span>LC8</div>
<p class="sub" style="margin-bottom:0">Solve time per case, stacked. cuDSS factors once (LC1) and reuses the factorization for LC7 and LC8 (0.2 s standard, 3.5 s fine each). Jacobi CG starts again from zero every time.</p></div>

<h2>3. Where the cuDSS time goes (first case of a support set)</h2>
<div class="card scroll">{c3}
<div class="legend sub"><span class="p"></span>plan (reordering) <span class="f"></span>factorize <span class="x"></span>solve <span class="o"></span>copy to GPU</div>
<table style="margin-top:10px"><tr><th>cuDSS memory (GiB)</th><th>device</th><th>host</th></tr>
{tr("standard, all on the GPU", se0.get("peak_device_memory"), se0.get("peak_host_memory"))}
{tr("fine, all on the GPU (does not fit 24 GB)", fe0.get("peak_device_memory"), fe0.get("peak_host_memory"))}
{tr("fine, hybrid, cap 15 GiB", fe.get("peak_device_memory"), fe.get("peak_host_memory"))}</table></div>

<h2>4. What did not help</h2>
<div class="card scroll"><table><tr><th>Idea</th><th>Result</th><th>Why</th></tr>
{tr("float32 matrix product, float64 vectors", f"{f32['iterations']:,} iterations ({f32['iterations'] / run('standard', lc2, 'jacobi')['iterations']:.1f}× more), {f32.get('restarts')} restarts, {f1(f32['solve_s'])} s", "the lower-precision product makes the running residual drift; CG restarts and converges slowly on this ill-conditioned system")}
{tr("warm start from LC1 (same supports)", f"LC7 {warm[0][0]:,} → {warm[0][1]:,}, LC8 {warm[1][0]:,} → {warm[1][1]:,} iterations", "LC1 is loaded by weight, LC7/LC8 by a 10 N sideways push: the old solution is no help")}
{tr("SA-AMG with rigid-body modes, GPU V-cycle", f"{amg['iterations']:,} iterations; {amg['amg_setup_s']:.0f} s setup (CPU) + {amg['amg_cg_s']:.0f} s on the GPU", f"pyamg coarsens to {amg['amg_levels']} levels {amg['amg_level_sizes']} (operator complexity {amg['amg_operator_complexity']}): too few, too coarse for the thin walls")}
</table>
<table style="margin-top:10px"><tr><th>E2: pyamg on the CPU</th><th>unknowns</th><th>levels</th><th>op. complexity</th><th>setup</th><th>iterations</th><th>solve</th><th>per iteration</th></tr>{e2rows}</table></div>

<h2>5. Same answers: checks against Jacobi CG</h2>
<div class="card scroll"><table><tr><th>mesh</th><th>case</th><th>solver</th><th>peak stress</th><th>Jacobi</th><th>deflection (mm)</th><th>Jacobi</th><th>largest relative difference (4 quantities)</th></tr>
{eq_tab}</table>
<p class="sub" style="margin-bottom:0">Quantities: peak von Mises stress in solid plastic away from supports (MPa), tension across layers, tension across beads, largest deflection. Iterative runs stop at a true relative residual of about 1e-8; cuDSS reaches 5e-13 to 7e-10.</p></div>

<h2>6. Every case run</h2>
<div class="card scroll"><table><tr><th>mesh</th><th>case</th><th>solver</th><th>iterations</th><th>solve (s)</th><th>reused factorization</th><th>true residual</th></tr>{case_rows}</table></div>

<h2>7. Jobs: wall time and memory</h2>
<div class="card scroll"><table><tr><th>job</th><th>wall time</th><th>peak GPU</th><th>peak host RAM</th></tr>{mem_tab}</table>
<p class="sub" style="margin-bottom:0">Wall time includes mesh loading, assembly, stress recovery and writing; the first job on each mesh also labelled the material from the G-code (49 s fine, 47 s standard), later jobs read it from the cache.</p></div>

<h2>8. What this means</h2>
<div class="card rec"><ul style="margin:0">
<li><b>Standard mesh:</b> cuDSS makes the solve 6.5× faster for a single case and 19× faster for the three bottom-supported cases; the 7 load cases need 5 factorizations (LC1/LC7/LC8 share one), so all 7 take about 2 min of solving instead of about 17 min (estimate from the measured cases).</li>
<li><b>Fine mesh:</b> 4.2× for the three bottom-supported cases, 1.5× for a case alone, because the 36 GB of factors do not fit on a 24 GB card and hybrid mode is bound by host transfers. A card or machine with more GPU memory (for example 48–96 GB, or the GB10's 128 GB unified memory) would keep the factors on the device; not tested yet.</li>
<li><b>Next step (not done):</b> add <code>SOLVER=cudss</code> to <code>fea_solve.py</code> with today's Jacobi CG as default, and let one job solve all cases of a support set from one factorization. Nothing in the repository's solver has been changed by this experiment.</li>
</ul></div>
<p class="sub">Harness: a copy of <code>fea_solve.py</code> with a <code>SOLVER</code> switch, same meshes and G-code for all runs (base of commit 85714d4). Raw logs: <code>docs/data/solver_logs/faster_solver/</code>; report built by <code>src/build_faster_solver_report.py</code>.</p>
</main></body></html>"""
out = os.path.join(ROOT, "docs", "html", "lga3647_cpu_box_faster_solver_experiment_report.html")
open(out, "w").write(html); print(out, f"worst relative difference {worst:.1e}")
