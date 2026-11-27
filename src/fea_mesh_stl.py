"""Tet mesh of a part taken from its STL file (the printed shape: corner radii, detent, lead-in, lettering).
usage: fea_mesh_stl.py base|lid OUT_DIR H HBAND
The STL surface is split at sharp edges, re-meshed by gmsh and filled with tetrahedra; the mesh is written in the
generator's model coordinates (the lid STL is stored flipped for printing), as OUT_DIR/PART.msh + params_PART.json.
The same sizes and refinement bands as fea_mesh.py are used, so results compare like with like."""
import sys, json, os, tempfile, gmsh, trimesh, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_lga3647_box as B
part, out, h, hb = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
os.makedirs(out, exist_ok=True)
stl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", f"lga3647_cpu_box_{part}.stl")
if not os.path.exists(stl): stl = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"lga3647_cpu_box_{part}.stl")
hx, hy, ZF = B.IN_X / 2, B.IN_Y / 2, B.ZF
ux, uy, ox, oy = B.UP_X / 2, B.UP_Y / 2, B.OUT_X / 2, B.OUT_Y / 2
S = B.SHOULDER; bands = []
def to_stl(b):                              # band given in model coordinates -> STL coordinates
    if part == "base": return b
    x0, x1, y0, y1, z0, z1 = b; return [x0, x1, -y1, -y0, B.Z_TOTAL - z1, B.Z_TOTAL - z0]
if part == "base":
    for s in (-1, 1):
        bands += [sorted((s * (ux - 2), s * (ux + 2.5))) + [-oy, oy, S - 2, S + 3], [-ox, ox] + sorted((s * (uy - 2), s * (uy + 2.5))) + [S - 2, S + 3],
                  sorted((s * (hx - 2.5), s * (hx + 1))) + [-hy, hy, ZF + B.H_SIDE - 5, ZF + B.H_SIDE]]
else:
    xw, yw, Zc, Zt = ux + B.LID_CLR, uy + B.LID_CLR, B.Z_CEIL, B.Z_TOTAL
    for s in (-1, 1):
        bands += [sorted((s * (xw - 4.5), s * ox)) + [-oy, oy, Zc - 4.5, Zt], [-ox, ox] + sorted((s * (yw - 3), s * oy)) + [Zc - 3, Zt]]
def fix_degenerate(m, tol=1e-9):
    """Flip the long edge of every zero-area triangle (a vertex lying on the opposite edge) so that no degenerate face is left."""
    F = m.faces.copy(); V = m.vertices
    for _ in range(50):
        P = V[F]; area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
        bad = np.where(area < tol)[0]
        if not len(bad): break
        i = bad[0]; f = F[i]; L = [np.linalg.norm(V[f[(k + 1) % 3]] - V[f[(k + 2) % 3]]) for k in range(3)]; k = int(np.argmax(L))
        c, a, b = f[k], f[(k + 1) % 3], f[(k + 2) % 3]                 # long edge a->b, c lies on it
        j = [n for n in range(len(F)) if n != i and a in F[n] and b in F[n]]; assert len(j) == 1; j = j[0]
        d = [v for v in F[j] if v != a and v != b][0]
        F[i] = (a, d, c) if _order(F[j], b, a) else (a, c, d); F[j] = (c, d, b) if _order(F[j], b, a) else (c, b, d)
    return trimesh.Trimesh(V, F, process=False)
def _order(f, p, q):
    f = list(f); return f[(f.index(p) + 1) % 3] == q
# gmsh cannot re-mesh the long, thin triangles the generator writes: remove zero-area faces and split long edges first (shape unchanged)
tm = fix_degenerate(trimesh.load(stl)); tm.merge_vertices()
v_, f_ = trimesh.remesh.subdivide_to_size(tm.vertices, tm.faces, max_edge=float(os.environ.get("SUBDIV", "4.0"))); tm = trimesh.Trimesh(v_, f_); tm.merge_vertices()
assert tm.is_watertight
tmp = os.path.join(tempfile.mkdtemp(), "surface.stl"); tm.export(tmp)
gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
gmsh.merge(tmp)
gmsh.model.mesh.removeDuplicateNodes()
gmsh.model.mesh.classifySurfaces(float(os.environ.get("ANGLE", "40")) * np.pi / 180, True, True, np.pi)
gmsh.model.mesh.createGeometry()
surf = gmsh.model.getEntities(2)
vol = gmsh.model.geo.addVolume([gmsh.model.geo.addSurfaceLoop([s[1] for s in surf])])
gmsh.model.geo.synchronize()
fl = []
for b in bands:
    f = gmsh.model.mesh.field.add("Box")
    for key, val in zip(("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax"), to_stl(b)): gmsh.model.mesh.field.setNumber(f, key, val)
    gmsh.model.mesh.field.setNumber(f, "VIn", hb); gmsh.model.mesh.field.setNumber(f, "VOut", h); gmsh.model.mesh.field.setNumber(f, "Thickness", 3.0)
    fl.append(f)
fm = gmsh.model.mesh.field.add("Min"); gmsh.model.mesh.field.setNumbers(fm, "FieldsList", fl); gmsh.model.mesh.field.setAsBackgroundMesh(fm)
gmsh.option.setNumber("Mesh.MeshSizeMax", h); gmsh.option.setNumber("Mesh.MeshSizeMin", hb * 0.9)
gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0); gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
gmsh.option.setNumber("Mesh.Algorithm", int(os.environ.get("ALG2D", "5"))); gmsh.option.setNumber("Mesh.Algorithm3D", 10); gmsh.option.setNumber("Mesh.Optimize", 1); gmsh.option.setNumber("General.NumThreads", 8)
gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
gmsh.model.mesh.generate(3)
gmsh.model.addPhysicalGroup(3, [vol], 1)
if part == "lid":                           # back to model coordinates: STL = (x, -y, Z_TOTAL - z)
    gmsh.model.mesh.affineTransform([1, 0, 0, 0, 0, -1, 0, 0, 0, 0, -1, B.Z_TOTAL])
gmsh.write(f"{out}/{part}.msh")
et, etag, en = gmsh.model.mesh.getElements(3)
tags, xyz, _ = gmsh.model.mesh.getNodes(); idx = np.zeros(int(tags.max()) + 1, int); idx[tags.astype(int)] = np.arange(len(tags))
P = xyz.reshape(-1, 3)[idx[en[0].astype(int)].reshape(-1, 4)]
ve = np.abs(np.einsum("ei,ei->e", P[:, 1] - P[:, 0], np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]))) / 6; v = ve.sum() / 1000
print(part, "surfaces", len(surf), "tets", len(etag[0]), "mesh volume cm3", round(v, 3), "STL volume cm3", round(tm.volume / 1000, 3), "smallest tet mm3", f"{ve.min():.2e}"); gmsh.finalize()
if ve.min() < 1e-10:    # a flat tetrahedron makes the stiffness matrix NaN; mesh again with another SUBDIV
    os.remove(f"{out}/{part}.msh"); raise SystemExit(f"{int((ve < 1e-10).sum())} tetrahedra with volume below 1e-10 mm3: mesh rejected")
json.dump(dict(N=B.N, ZF=B.ZF, IN_X=B.IN_X, IN_Y=B.IN_Y, Y0=B.Y0, PITCH=B.PITCH, GAP=B.GAP, RAIL=B.RAIL, OUT_X=B.OUT_X, OUT_Y=B.OUT_Y,
               SHOULDER=B.SHOULDER, Z_TOTAL=B.Z_TOTAL, Z_CEIL=B.Z_CEIL, variant="stl", vol_cm3=v, from_stl=True), open(f"{out}/params_{part}.json", "w"))
