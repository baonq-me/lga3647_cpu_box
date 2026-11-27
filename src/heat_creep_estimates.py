"""Heat, creep and thermal-fit estimates for the box, from the as-printed simulation results and published PETG data.
usage: heat_creep_estimates.py RUNS_DIR        (RUNS_DIR/baseline holds res_LC5_lid_stack_100N.json and res_LC5_lid_stack_contact_*N.json)
Writes docs/data/heat_creep_estimates.json.  Linear viscoelasticity: under a constant load, a deflection grows in
proportion to the creep compliance D(t); with the lid resting on the dividers, the deflection is read from the
contact runs at the load  100 N x D(t)/D(0)  (same displacements as the real load on the softer material); the stress of
such a run is divided by the same factor."""
import sys, os, json, glob, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import make_lga3647_box as B

# Creep compliance of printed PETG, D(t) = D0 + D1 * t^m  (1/MPa, t in s): Romeijn et al., Additive Manufacturing 2022,
# doi 10.1016/j.addma.2022.103145, Table 12.  Flexural creep, 22 h per test, pellet-extruded PETG with Tg 80 C.
FITS = {"23": (6.73e-4, 1.24e-7, 0.582), "45": (7.33e-4, 2.31e-7, 0.566), "55": (6.83e-4, 8.12e-8, 0.710), "60": (7.10e-4, 1.15e-6, 0.600)}
MASTER = (6.68e-4, 1.49e-7, 0.574)       # momentary master curve at 23 C, covers 4.21e6 s (49 days), no physical ageing
SHIFT45 = (1.8251, 1.0913)               # time and compliance shift factors for 45 C
TEST_S, MASTER_S = 22.1 * 3600, 4.21e6
D = lambda f, t: f[0] + f[1] * t ** f[2]
TIMES = {"1 day": 86400.0, "1 month": 30 * 86400.0, "1 year": 365 * 86400.0}

runs = sys.argv[1]; r0 = json.load(open(f"{runs}/baseline/res_LC5_lid_stack_100N.json")); sag0 = r0["disp_max"]
con = sorted((json.load(open(f)) for f in glob.glob(f"{runs}/baseline/res_LC5_lid_stack_contact_*N.json")), key=lambda r: r["load_N"])
cl = np.array([0.0] + [c["load_N"] for c in con]); cs = np.array([0.0] + [c["disp_max"] for c in con]); cv = np.array([0.0] + [c["vm_solid_max_away"] for c in con])
out = dict(sources=dict(creep="Romeijn et al. 2022, Additive Manufacturing, doi 10.1016/j.addma.2022.103145, Table 12",
                        stiffness_vs_temperature="same paper (1/D0 of the creep fits); Struz et al. 2024, Polymers 16(21) 3018, Table 9",
                        expansion="Eastman Eastar 6763 data sheet (5.1e-5 /K, bulk); Intel Packaging Databook ch. 5 (substrate 12-16e-6, copper 16-18e-6 /K)",
                        softening="heat deflection temperature at 0.45 / 1.8 MPa: Bambu PETG HF 69 / 62 C, Prusament PETG 68 C / -, Eastar 6763 70 / 64 C; glass transition 66 C (Bambu PETG HF) to 80 C"),
           lid_sag_100N_as_printed_mm=sag0, ceiling_gap_mm=B.CEIL_GAP, contact_runs=[dict(load_N=c["load_N"], sag_mm=c["disp_max"], vm_solid=c["vm_solid_max_away"], contact_force_N=c["contact_force_N"]) for c in con])

# ---- heat: short-time stiffness -----------------------------------------------------------------------------
E23 = 1 / FITS["23"][0]
out["heat_short_time"] = {f"{T} C": dict(stiffness_ratio=round((1 / FITS[T][0]) / E23, 3), deflection_factor=round(FITS[T][0] / FITS["23"][0], 3)) for T in ("45", "55", "60")}
out["heat_short_time"]["40 C (Struz, storage modulus 1100 -> 883 over 20-40 C)"] = dict(stiffness_ratio=round(883 / 1100, 3), deflection_factor=round(1100 / 883, 3))
out["heat_short_time"]["note"] = "Ratios of fit intercepts, not monotonic; all LC1-LC8 deflections scale by the deflection factor, stresses under a given force do not change."

# ---- creep --------------------------------------------------------------------------------------------------
def sag_contact(factor):
    P = 100.0 * factor
    if len(cl) < 2: return None, None, False
    return float(np.interp(P, cl, cs)), float(np.interp(P, cl, cv)), bool(P <= cl[-1])
creep = {}
for T, shift in (("23", (1.0, 1.0)), ("45", SHIFT45)):
    for name, t in TIMES.items():
        te = t * shift[0]; f = D(MASTER, te) * shift[1] / MASTER[0]; s, v, inside = sag_contact(f)
        row = dict(compliance_factor=round(float(f), 3), sag_rim_only_mm=round(sag0 * f, 3), within_measured_range=bool(te <= MASTER_S))
        if s is not None: row.update(sag_with_dividers_mm=round(s, 3), vm_solid_with_dividers_MPa=round(v / float(f), 2), within_contact_runs=inside)   # stress = (run at 100 N x f) / f: the softer material carries the real 100 N
        creep[f"{T} C, {name}"] = row
    creep[f"{T} C, 22 h (direct fit of the test at this temperature)"] = dict(compliance_factor=round(float(D(FITS[T], TEST_S) / FITS["23"][0]), 3))
for T in ("55", "60"): creep[f"{T} C, 22 h (direct fit of the test at this temperature)"] = dict(compliance_factor=round(float(D(FITS[T], TEST_S) / FITS["23"][0]), 3), sag_rim_only_mm=round(sag0 * float(D(FITS[T], TEST_S) / FITS["23"][0]), 3))
out["creep_lid_100N"] = creep
out["creep_note"] = ("Factors beyond 49 days (23 C) are extrapolated. The master curve leaves out physical ageing, which slows creep, so long-time factors are upper estimates. "
                     "The source reports failures of its creep bars at 65-70 C.")
out["detent_retention"] = {name: round(float(MASTER[0] / D(MASTER, t)), 2) for name, t in TIMES.items()}
out["detent_note"] = "Share of the detent's initial clamping force left when the lid stays closed at 23 C (relaxation taken as 1 / compliance factor); same caveats as creep."

# ---- thermal fit --------------------------------------------------------------------------------------------
A_PETG, A_SUB, A_CU = 51e-6, (12e-6, 16e-6), (16e-6, 18e-6)
fit = {}
for T in (-20, 0, 23, 40, 60):
    dT = T - 23
    length = [(B.SLOT_L - B.CPU_X) + dT * (B.SLOT_L * A_PETG - B.CPU_X * a) for a in A_SUB]                 # slot length minus CPU edge in the slot
    thick = [(B.GAP - B.CPU_T_MAX) + dT * (B.GAP * A_PETG - B.CPU_T_MAX * a) for a in A_CU]
    fit[f"{T} C"] = dict(end_clearance_mm=[round(min(length), 3), round(max(length), 3)], thickness_clearance_mm=[round(min(thick), 3), round(max(thick), 3)],
                         box_length_change_mm=round(B.OUT_Y * A_PETG * dT, 3))
out["thermal_fit"] = fit
out["thermal_fit_note"] = "Largest CPU from the drawing in the nominal slot. Lid and base are the same material, so their fit does not change with temperature."
json.dump(out, open(os.path.join(ROOT, "docs", "data", "heat_creep_estimates.json"), "w"), indent=1)
print(json.dumps({k: out[k] for k in ("heat_short_time", "creep_lid_100N", "detent_retention", "thermal_fit")}, indent=1))
