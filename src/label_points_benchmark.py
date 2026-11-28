"""Benchmark of the 'Label points from the G-code' step of fea_solve.py (as-printed base, fine mesh), split into its parts.
usage: bench_label.py REPO_SRC MESH.msh PART.gcode PART.stl [ROUNDS]
Places the same sample points as fea_solve.py (8 per corner cell, seed 0), reads the G-code (gcode_regions.Regions) and labels
the points (Regions.sample), whose time is split into drawing the layers (Regions.layer) and looking the points up.  Prints one
line per round and a checksum of the labels, which must be the same on every machine."""
import sys, os, time, json, platform, hashlib, resource
SRC, MESH, GCODE, STL = sys.argv[1:5]; ROUNDS = int(sys.argv[5]) if len(sys.argv) > 5 else 3
sys.path.insert(0, SRC)
t = time.perf_counter(); import numpy as np, scipy, PIL, trimesh; from skfem import MeshTet; import gcode_regions; t_imp = time.perf_counter() - t
def rss_gib():
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss; return r / 2**30 if sys.platform == "darwin" else r / 2**20
def cpu_name():
    if sys.platform == "darwin":
        import subprocess; return subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    names = sorted({l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.lower().startswith(("model name", "cpu part"))})
    try:
        import subprocess; out = subprocess.run(["lscpu"], capture_output=True, text=True).stdout
        names = sorted({l.split(":", 1)[1].strip() for l in out.splitlines() if l.startswith("Model name")})
    except Exception: pass
    return " + ".join(names)
print(json.dumps(dict(cpu=cpu_name(), arch=platform.machine(), python=platform.python_version(), numpy=np.__version__,
                      scipy=scipy.__version__, pillow=PIL.__version__, trimesh=trimesh.__version__, imports_s=round(t_imp, 2))), flush=True)
for rnd in range(1, ROUNDS + 1):
    T = {}; t = time.perf_counter()
    m = MeshTet.load(MESH); T["load_mesh"] = time.perf_counter() - t
    t = time.perf_counter()
    KS = 8; rng = np.random.default_rng(0); lamb = np.sort(rng.dirichlet(np.ones(4), KS), axis=1)[:, ::-1]
    P4 = m.p.T[m.t.T]; pts = np.concatenate([np.einsum("kv,evc->ekc", np.roll(lamb, q, axis=1), P4) for q in range(4)], 1).reshape(-1, 3); del P4
    T["place_points"] = time.perf_counter() - t
    t = time.perf_counter(); Rg = gcode_regions.Regions(GCODE, STL, log=lambda *a: None); T["read_gcode"] = time.perf_counter() - t
    lay = [0.0]; orig = Rg.layer
    def timed_layer(k):
        t0 = time.perf_counter(); out = orig(k); lay[0] += time.perf_counter() - t0; return out
    Rg.layer = timed_layer
    t = time.perf_counter(); fs, fi, ori, known = Rg.sample(pts); T["label_points"] = time.perf_counter() - t
    T["  draw_layers"] = lay[0]; T["  look_up_points"] = T["label_points"] - lay[0]
    h = hashlib.md5(np.round(fs, 5).tobytes() + np.round(fi, 5).tobytes() + known.tobytes()).hexdigest()[:12]
    print(json.dumps(dict(round=rnd, points=len(pts), layers=len(Rg.ztop), **{k.strip(): round(v, 2) for k, v in T.items()},
                          checksum=h, unknown_share=round(float(1 - known.mean()), 5), peak_rss_gib=round(rss_gib(), 1))), flush=True)
    del fs, fi, ori, known, Rg, pts, m
