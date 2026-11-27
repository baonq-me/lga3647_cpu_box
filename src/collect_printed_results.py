"""Gather the as-printed run results into one file.   usage: collect_printed_results.py RUNS_DIR OUT.json [LOGS_DIR]
RUNS_DIR/LABEL/ holds res_*.json, field_*.npz, transient_*.json and strip_result.json written by fea_solve.py,
drop_transient.py and voxel_fea.py.  For the lid stacking case the peak stress at the wall-to-top corner is read
from the field file as well, because on the STL mesh the overall peak sits at the engraved lettering."""
import sys, os, json, glob, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import make_lga3647_box as B
runs, out = sys.argv[1], sys.argv[2]; res = {}; logs = sys.argv[3] if len(sys.argv) > 3 else None      # optional: folder with the queue's logs, to record which card ran a case
import re
for d in sorted(glob.glob(f"{runs}/*/")):
    label = os.path.basename(d.rstrip("/")); res[label] = {}
    for f in sorted(glob.glob(f"{d}/res_*.json")):
        r = json.load(open(f)); key = os.path.basename(f)[4:-5]; r.pop("mesh", None)
        fld = f"{d}/field_{key}.npz"
        if key.startswith("LC5") and os.path.exists(fld):
            z = np.load(fld); cen = z["p"][:, z["t"]].mean(1); vme = z["vme"]
            corner = ((np.abs(cen[0]) > B.OUT_X / 2 - 6) | (np.abs(cen[1]) > B.OUT_Y / 2 - 6)) & (cen[2] > B.Z_CEIL - 6)
            top = cen[2] > B.Z_TOTAL - 1.0
            k = int(np.argmax(np.where(corner, vme, 0))); r["vm_corner_max"] = float(vme[k]); r["vm_corner_at"] = [round(float(v), 1) for v in cen[:, k]]
            r["vm_top_surface_max"] = float(vme[top].max()); r["sag_centre_mm"] = float(np.abs(z["u"][2][(np.abs(z["p"][0]) < 3) & (np.abs(z["p"][1]) < 3)]).max())
        for lf in (glob.glob(f"{logs}/*_{label}_{key.split('_contact')[0] if 'contact' in key else key}.txt") if logs else []):
            g = re.search(r"moving to GPU \d+ \((.+?)\)", open(lf, errors="ignore").read())
            if g: r["gpu_name"] = g.group(1)
        res[label][key] = r
    for f in sorted(glob.glob(f"{d}/transient_*.json")):
        r = json.load(open(f)); h = r.pop("history"); r["history"] = dict(t_ms=[round(1000 * x["t"], 4) for x in h], contact_force_N=[round(x["contact_force_N"], 1) for x in h],
                                                                          vm_solid_away=[round(x.get("vm_solid_away", float("nan")), 3) for x in h])
        res[label][os.path.basename(f)[:-5]] = r
    if os.path.exists(f"{d}/strip_result.json"): res[label]["strip"] = json.load(open(f"{d}/strip_result.json"))
json.dump(res, open(out, "w"), indent=1)
print({k: len(v) for k, v in res.items()})
