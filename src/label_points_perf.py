"""Variant of label_points_benchmark.py for perf stat: one round, MODE = setup | draw | full.
setup: load mesh, place the 30.3 M points, read the G-code.  draw: setup + draw all 392 layers (Regions.layer).  full: setup + Regions.sample.
Counters of drawing = draw - setup; of looking up = full - draw.  usage: bench_label_perf.py MODE SRC MESH GCODE STL"""
import sys, time, json
MODE, SRC, MESH, GCODE, STL = sys.argv[1:6]; sys.path.insert(0, SRC)
import numpy as np; from skfem import MeshTet; import gcode_regions
t = time.perf_counter(); m = MeshTet.load(MESH)
KS = 8; rng = np.random.default_rng(0); lamb = np.sort(rng.dirichlet(np.ones(4), KS), axis=1)[:, ::-1]
P4 = m.p.T[m.t.T]; pts = np.concatenate([np.einsum("kv,evc->ekc", np.roll(lamb, q, axis=1), P4) for q in range(4)], 1).reshape(-1, 3); del P4
Rg = gcode_regions.Regions(GCODE, STL, log=lambda *a: None); t_setup = time.perf_counter() - t
t = time.perf_counter(); ck = None
if MODE == "draw":
    for j in range(len(Rg.ztop)): Rg.layer(j)
elif MODE == "full":
    fs, fi, ori, known = Rg.sample(pts); ck = float(fs.sum())
print(json.dumps(dict(mode=MODE, setup_s=round(t_setup, 2), phase_s=round(time.perf_counter() - t, 2), fs_sum=ck)), flush=True)
