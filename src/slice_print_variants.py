"""Slice the box parts (and infill sample cubes) for every print-setting variant with Bambu Studio's command line.
usage: slice_print_variants.py OUT_DIR [VARIANT ...]      (macOS application path; OUT_DIR outside the repository)
Writes OUT_DIR/VARIANT/{base,lid}.gcode, OUT_DIR/cube_INFILL/cube.gcode and OUT_DIR/slicer_summary.json
(print time and filament mass as reported by the slicer)."""
import json, subprocess, sys, os, re, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import bambu_flatten_presets as F
APP = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
MODELS = os.path.join(HERE, "..", "models")
BASELINE = dict(wall_loops=4, top_shell_layers=5, bottom_shell_layers=5, sparse_infill_density="15%", sparse_infill_pattern="gyroid", layer_height=0.20)
VARIANTS = {                      # one setting changed at a time around the baseline
    "baseline": {},
    "walls2": dict(wall_loops=2), "walls3": dict(wall_loops=3),
    "skins3": dict(top_shell_layers=3, bottom_shell_layers=3), "skins7": dict(top_shell_layers=7, bottom_shell_layers=7),
    "infill10": dict(sparse_infill_density="10%"), "infill25": dict(sparse_infill_density="25%"), "infill40": dict(sparse_infill_density="40%"),
    "layer016": dict(layer_height=0.16, top_shell_layers=6, bottom_shell_layers=6),      # skins kept near 1.0 mm
    "layer028": dict(layer_height=0.28, top_shell_layers=4, bottom_shell_layers=4),
    "project_file": dict(wall_loops=2, top_shell_layers=5, bottom_shell_layers=3, sparse_infill_pattern="grid"),   # settings of models/lga3647_cpu_box.3mf
}
CUBES = {"gyroid10": ("10%", "gyroid"), "gyroid15": ("15%", "gyroid"), "gyroid25": ("25%", "gyroid"), "gyroid40": ("40%", "gyroid"), "grid15": ("15%", "grid")}
FIXED = dict(enable_support="0", brim_type="no_brim", enable_prime_tower="0", top_shell_thickness="0", bottom_shell_thickness="0")

def settings(v):
    s = dict(BASELINE); s.update(v); return s

def header(gcode):
    out = {}
    with open(gcode, errors="ignore") as f:
        for i, line in enumerate(f):
            if i > 400: break
            m = re.match(r"; model printing time: (.+?); total estimated time: (.+)", line)
            if m: out["model_time"], out["total_time"] = m.group(1), m.group(2).strip()
            m = re.match(r"; total filament weight \[g\] : ([\d.]+)", line)
            if m: out["filament_g"] = float(m.group(1))
            m = re.match(r"; total filament length \[mm\] : ([\d.]+)", line)
            if m: out["filament_mm"] = float(m.group(1))
    return out

def seconds(t):
    return sum(int(n) * dict(d=86400, h=3600, m=60, s=1)[u] for n, u in re.findall(r"(\d+)([dhms])", t))

def slice_one(stl, proc, tmp, out_gcode):
    json.dump(proc, open(f"{tmp}/process.json", "w"))
    sl = f"{tmp}/sl"; shutil.rmtree(sl, ignore_errors=True)
    r = subprocess.run([APP, "--debug", "1", "--curr-bed-type", "Textured PEI Plate", "--load-settings", f"{tmp}/machine.json;{tmp}/process.json",
                        "--load-filaments", f"{tmp}/filament.json", "--arrange", "1", "--slice", "0", "--outputdir", sl, "--export-3mf", "sliced.3mf", stl],
                       capture_output=True, text=True, timeout=1800, cwd=tmp)
    g = f"{sl}/plate_1.gcode"
    if not os.path.exists(g): raise SystemExit(f"slicing failed for {stl}: exit {r.returncode}\n{(r.stdout + r.stderr)[-800:]}")
    os.makedirs(os.path.dirname(out_gcode), exist_ok=True); shutil.move(g, out_gcode)
    return header(out_gcode)

if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1]); want = sys.argv[2:]
    mach = F.resolve(F.index("machine"), "Bambu Lab X2D 0.4 nozzle"); mach["extruder_nozzle_stats"] = ["Standard#1", "Standard#1"]
    base_proc = F.resolve(F.index("process"), "0.20mm Standard @BBL X2D")
    fil = F.resolve(F.index("filament"), "Generic PETG @BBL X2D 0.4 nozzle")
    tmp = tempfile.mkdtemp()
    json.dump(mach, open(f"{tmp}/machine.json", "w")); json.dump(fil, open(f"{tmp}/filament.json", "w"))
    sp = f"{out}/slicer_summary.json"; summary = json.load(open(sp)) if os.path.exists(sp) else {}
    for name, v in VARIANTS.items():
        if want and name not in want: continue
        s = settings(v); proc = dict(base_proc); proc.update({k: str(x) for k, x in s.items()}); proc.update(FIXED)
        rec = dict(settings=s)
        for part in ("base", "lid"):
            rec[part] = slice_one(os.path.join(MODELS, f"lga3647_cpu_box_{part}.stl"), proc, tmp, f"{out}/{name}/{part}.gcode")
        rec["filament_g"] = round(rec["base"]["filament_g"] + rec["lid"]["filament_g"], 2)
        rec["model_time_s"] = seconds(rec["base"]["model_time"]) + seconds(rec["lid"]["model_time"])
        summary[name] = rec; print(name, rec["filament_g"], "g", rec["model_time_s"], "s", flush=True)
        json.dump(summary, open(sp, "w"), indent=1)
    import trimesh
    cube = f"{tmp}/cube.stl"; trimesh.creation.box((40, 40, 20)).export(cube)
    for name, (dens, pat) in CUBES.items():
        if want and ("cube_" + name) not in want: continue
        proc = dict(base_proc); proc.update({k: str(x) for k, x in BASELINE.items()}); proc.update(FIXED)
        proc.update(sparse_infill_density=dens, sparse_infill_pattern=pat, wall_loops="2", top_shell_layers="3", bottom_shell_layers="3")
        print("cube", name, slice_one(cube, proc, tmp, f"{out}/cube_{name}/cube.gcode"), flush=True)
