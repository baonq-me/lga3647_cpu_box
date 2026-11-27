"""Stiffness of printed PETG at a point, from what the G-code puts there (gcode_regions.py).
Solid regions (walls, skins): one printed bead is orthotropic - stiffest along the bead (L), softer across it in the
layer (T) and across layers (Z).  The 6x6 stiffness is rotated to the local bead angle and averaged over the bead
directions present at the point (exactly, using the mean cos/sin of 2x and 4x the angle).
Infill zones: orthotropic stiffness of the sparse pattern, from the unit-cell simulation (infill_unit_cell.py),
interpolated in density.
Voigt order: xx, yy, zz, yz, xz, xy (engineering shear strains).  Units MPa.
Run this file to check the rotation formulas against a direct tensor rotation."""
import json, os, numpy as np

# Printed PETG, bead frame.  Sources and reasoning: docs/as-printed-simulation.md, section "Material".
E_L, E_T, E_Z = 1600.0, 1600.0, 1600.0       # replaced below from the data file when present
NU = 0.38
RHO = 1.27e-9                                # t/mm3
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "data", "printed_petg_material.json")
if not os.path.exists(DATA): DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "printed_petg_material.json")
MAT = json.load(open(DATA)) if os.path.exists(DATA) else {}
E_L, E_T, E_Z, NU = (MAT.get("solid", {}).get(k, v) for k, v in (("E_L", E_L), ("E_T", E_T), ("E_Z", E_Z), ("nu", NU)))
E_T = float(os.environ.get("E_T", E_T))      # sensitivity runs: stiffness across beads within a layer
EMPTY_FLOOR = 0.01                           # unfilled gaps keep 1% of solid stiffness (keeps the matrix regular)

def bead_stiffness(EL=None, ET=None, EZ=None, nu=None):
    """6x6 stiffness of a bead lying along x.  Minor Poisson ratios follow from symmetry (nu_ij / E_i = nu_ji / E_j);
    shear moduli from the isotropic relation with the geometric mean of the two moduli involved."""
    EL, ET, EZ, nu = EL or E_L, ET or E_T, EZ or E_Z, nu or NU
    E = [EL, ET, EZ]; S = np.zeros((6, 6))
    for i in range(3):
        S[i, i] = 1 / E[i]
        for j in range(3):
            if i != j: S[i, j] = -nu / max(E[i], E[j])
    for k, (i, j) in zip((3, 4, 5), ((1, 2), (0, 2), (0, 1))): S[k, k] = 2 * (1 + nu) / np.sqrt(E[i] * E[j])
    return np.linalg.inv(S)

def isotropic(E, nu):
    return bead_stiffness(E, E, E, nu)

def oriented(Cb, ori, xp=np):
    """Average of the bead stiffness Cb over bead directions.  ori[..., 4] = mean cos2a, sin2a, cos4a, sin4a.  -> [..., 6, 6]"""
    c2, s2, c4, s4 = (ori[..., i] for i in range(4))
    Q11, Q22, Q12, Q66 = Cb[0, 0], Cb[1, 1], Cb[0, 1], Cb[5, 5]
    U1 = (3 * Q11 + 3 * Q22 + 2 * Q12 + 4 * Q66) / 8; U2 = (Q11 - Q22) / 2; U3 = (Q11 + Q22 - 2 * Q12 - 4 * Q66) / 8
    U4 = (Q11 + Q22 + 6 * Q12 - 4 * Q66) / 8; U5 = (Q11 + Q22 - 2 * Q12 + 4 * Q66) / 8
    C = xp.zeros(ori.shape[:-1] + (6, 6))
    C[..., 0, 0] = U1 + U2 * c2 + U3 * c4; C[..., 1, 1] = U1 - U2 * c2 + U3 * c4; C[..., 0, 1] = U4 - U3 * c4; C[..., 5, 5] = U5 - U3 * c4
    C[..., 0, 5] = U2 * s2 / 2 + U3 * s4; C[..., 1, 5] = U2 * s2 / 2 - U3 * s4
    a, d = (Cb[0, 2] + Cb[1, 2]) / 2, (Cb[0, 2] - Cb[1, 2]) / 2
    C[..., 0, 2] = a + d * c2; C[..., 1, 2] = a - d * c2; C[..., 2, 5] = d * s2; C[..., 2, 2] = Cb[2, 2]
    g, e = (Cb[3, 3] + Cb[4, 4]) / 2, (Cb[3, 3] - Cb[4, 4]) / 2          # Cb[3,3]: yz (T-Z), Cb[4,4]: xz (L-Z)
    C[..., 3, 3] = g + e * c2; C[..., 4, 4] = g - e * c2; C[..., 3, 4] = -e * s2
    for i, j in ((0, 1), (0, 5), (1, 5), (0, 2), (1, 2), (2, 5), (3, 4)): C[..., j, i] = C[..., i, j]
    return C

def infill_stiffness(density, pattern="gyroid"):
    """Orthotropic 6x6 of the sparse pattern at this density (share of the zone's volume that is plastic)."""
    tab = MAT["infill"].get(pattern) or MAT["infill"]["gyroid"]; d = np.array(tab["density"]); C = np.array(tab["C"])       # [n, 6, 6]
    if len(d) == 1: return C[0] * (density / d[0]) ** 2
    out = np.zeros((6, 6)); ld = np.log(d)
    for i in range(6):
        for j in range(6):
            v = C[:, i, j]
            if np.all(v > 0): out[i, j] = np.exp(np.interp(np.log(density), ld, np.log(v), left=np.nan, right=np.nan))
            if not np.isfinite(out[i, j]):        # outside the table: extend the end slope in log-log
                k = (0, 1) if density < d[0] else (-2, -1)
                out[i, j] = v[k[1]] * (density / d[k[1]]) ** (np.log(v[k[1]] / v[k[0]]) / np.log(d[k[1]] / d[k[0]])) if np.all(v > 0) else 0.0
    return out

class Printed:
    """Material at quadrature points.  scale multiplies every stiffness (temperature or creep studies)."""
    def __init__(self, infill_density, pattern="gyroid", scale=1.0, solid_only=False):
        self.Cb = bead_stiffness() * scale
        self.Ci = (infill_stiffness(infill_density, pattern) if not solid_only else self.Cb) * scale
        self.density, self.pattern = infill_density, pattern
    def C(self, fs, fi, ori, known, xp=np):
        Cs = oriented(xp.asarray(self.Cb), ori, xp); Ci = xp.asarray(self.Ci)
        iso = xp.asarray(oriented(self.Cb, np.zeros(4)))                     # direction-averaged solid, for points with no label
        w = xp.where(known, fs, 1.0); wi = xp.where(known, fi, 0.0); floor = xp.where(known, xp.maximum(0.0, 1 - fs - fi) * EMPTY_FLOOR, 0.0)
        Cs = xp.where(known[..., None, None], Cs, iso)
        return (w + floor)[..., None, None] * Cs + wi[..., None, None] * Ci
    def rho(self, fs, fi, known, packing=1.0, xp=np):
        return RHO * (xp.where(known, fs, 1.0) * packing + xp.where(known, fi, 0.0) * self.density)

def _rot(C, th):                              # direct rotation of a 6x6 stiffness about z (reference for the self-test)
    c, s = np.cos(th), np.sin(th); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    vm = [(0, 0), (1, 1), (2, 2), (1, 2), (0, 2), (0, 1)]; T = np.zeros((3, 3, 3, 3))
    for a, (i, j) in enumerate(vm):
        for b, (k, l) in enumerate(vm): T[i, j, k, l] = T[j, i, k, l] = T[i, j, l, k] = T[j, i, l, k] = C[a, b]
    T = np.einsum("ia,jb,kc,ld,abcd->ijkl", R, R, R, R, T)
    return np.array([[T[i, j, k, l] for (k, l) in vm] for (i, j) in vm])

if __name__ == "__main__":
    Cb = bead_stiffness(2000, 1500, 1200, 0.38); rng = np.random.default_rng(1); worst = 0
    for th in rng.uniform(-np.pi, np.pi, 20):
        ori = np.array([np.cos(2 * th), np.sin(2 * th), np.cos(4 * th), np.sin(4 * th)])
        worst = max(worst, np.abs(oriented(Cb, ori) - _rot(Cb, th)).max())
    ths = rng.uniform(-np.pi, np.pi, 7); ori = np.array([np.cos(2 * ths).mean(), np.sin(2 * ths).mean(), np.cos(4 * ths).mean(), np.sin(4 * ths).mean()])
    mix = np.abs(oriented(Cb, ori) - np.mean([_rot(Cb, t) for t in ths], 0)).max()
    iso = np.abs(oriented(isotropic(1600, 0.38), np.array([0.3, -0.2, 0.1, 0.5])) - isotropic(1600, 0.38)).max()
    print(f"single direction: max difference {worst:.2e} MPa; mixture of 7 directions: {mix:.2e}; isotropic stays isotropic: {iso:.2e}")
    print("bead stiffness in use: E_L, E_T, E_Z, nu =", E_L, E_T, E_Z, NU, "| eigenvalues > 0:", bool(np.all(np.linalg.eigvalsh(bead_stiffness()) > 0)))
    assert max(worst, mix, iso) < 1e-9
