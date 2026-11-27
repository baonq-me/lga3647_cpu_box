"""Compare the thinner-wall variants with the current base, from the as-printed runs.
usage: compare_printed_variants.py OUT.json NAME=RUNS_DIR [NAME=RUNS_DIR ...]     (RUNS_DIR holds baseline/ and baseline_fine/ with res_*.json and field_*.npz)
Safety factor against 39 MPa (von Mises, along the beads) and 16.4 MPa (tension across layers and across beads), in solid plastic,
away from the supports (elements touching a clamped node left out, as in fea_solve.py).  'corner' = largest value anywhere; 'agreed' = largest value 1-2 mm from the place of that peak
(the corner peaks change with the mesh, the values 1-2 mm away agree between meshes)."""
import sys, os, json, glob, numpy as np
YIELD, BOND = 39.0, 16.4
CASES = ["LC1_base_on_table", "LC2_base_carried_by_ends", "LC3_base_held_one_end", "LC4_base_on_end_cpus_on_rails", "LC4b_base_on_long_side", "LC7_base_divider_lever_10N", "LC8_base_rail_segment_10N"]
QTY = (("vm", "vm_solid_max_away", "vm_solid_at", "vme", YIELD), ("layer", "szz_tension_solid_max_away", "szz_solid_at", "szz", BOND),
       ("across", "across_bead_tension_max_away", "across_bead_at", "across", BOND))

def ring(npz, at):
    z = np.load(npz); cen = z["p"][:, z["t"]].mean(1).T; out = {}
    dn = (z["u"] == 0.0).any(0)                  # clamped nodes (support dofs are exactly zero), as in fea_solve: elements touching them are left out
    solid = (z["solid"] > 0.5) & ~dn[z["t"]].any(0)
    for name, _, _, key, _ in QTY:
        pt = np.array(at[name], float); best = None
        for sx in (1, -1):                       # the peak can sit on either side; take the side with the larger value near it
            q = pt * np.array([sx, 1, 1]); d = np.linalg.norm(cen - q, axis=1)
            near, rg = (d < 1.0) & solid, (d > 1.0) & (d < 2.0) & solid
            n = float(z[key][near].max()) if near.any() else -1; r = float(z[key][rg].max()) if rg.any() else float("nan")
            if best is None or n > best[0]: best = (n, r)
        out[name] = dict(within_1mm=round(best[0], 4), from_1_to_2mm=round(best[1], 4))
    return out

def sf(v): return min(YIELD / max(v["vm"], 1e-9), BOND / max(v["layer"], 1e-9), BOND / max(v["across"], 1e-9))     # tension only: a value <= 0 does not limit

def variant(runs):
    out = {}
    for c in CASES:
        res = {lab: json.load(open(f)) for lab in ("baseline", "baseline_fine") for f in [f"{runs}/{lab}/res_{c}.json"] if os.path.exists(f)}
        if not res: continue
        ref = res.get("baseline_fine", res.get("baseline"))
        at = {name: [abs(ref[k2][0]), ref[k2][1], ref[k2][2]] for name, _, k2, _, _ in QTY}
        row = dict(meshes={})
        for lab, r in res.items():
            peak = {name: r[k] for name, k, _, _, _ in QTY}
            rg = ring(f"{runs}/{lab}/field_{c}.npz", at)
            agreed = {name: rg[name]["from_1_to_2mm"] for name, *_ in QTY}
            row["meshes"][lab] = dict(tets=r["tets"], peak_MPa={k: round(v, 4) for k, v in peak.items()}, peak_at={name: r[k2] for name, _, k2, _, _ in QTY},
                                      near_peak_MPa=rg, sf_corner=round(sf(peak), 2), sf_agreed=round(sf(agreed), 2), disp_max_mm=round(r["disp_max"], 4),
                                      checks=dict(true_rel_res=r["true_rel_res"], applied_N=r["applied_N"], reaction_N=r["reaction_N"], cg_iters=r["cg_iters"],
                                                  model_mass_g=round(r["model_mass_g"], 2), slicer_mass_g=r["slicer_mass_g"], unlabelled_point_share=r.get("unlabelled_point_share"),
                                                  gap_share=r.get("gap_share"), gpu=r.get("gpu_name"), seconds=r.get("seconds")))
        row["sf_corner_min"] = min(m["sf_corner"] for m in row["meshes"].values())
        row["sf_agreed_min"] = min(m["sf_agreed"] for m in row["meshes"].values())
        if "10N" in c:          # linear: force at which a limit is reached
            row["limit_force_N_corner"] = round(10 * row["sf_corner_min"], 1); row["limit_force_N_agreed"] = round(10 * row["sf_agreed_min"], 1)
            row["movement_mm_per_N"] = round(max(m["disp_max_mm"] for m in row["meshes"].values()) / 10, 3)
        out[c] = row
    return out

if __name__ == "__main__":
    dst = sys.argv[1]; res = {}
    for a in sys.argv[2:]:
        name, runs = a.split("=", 1); res[name] = variant(runs)
    json.dump(res, open(dst, "w"), indent=1)
    for name, v in res.items():
        print(f"== {name}")
        for c, r in v.items():
            extra = f"  limit {r['limit_force_N_agreed']} N agreed / {r['limit_force_N_corner']} N corner, {r['movement_mm_per_N']} mm/N" if "limit_force_N_agreed" in r else ""
            ms = " ".join(f"{lab[9:] or 'std'}: corner {m['sf_corner']}x agreed {m['sf_agreed']}x" for lab, m in r["meshes"].items())
            print(f"  {c[:5]:5s} {ms}{extra}")
