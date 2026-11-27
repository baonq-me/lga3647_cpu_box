"""Tet meshes for FEA of the 12-slot box.  usage: fea_mesh.py base|lid VARIANT(baseline...|final) H HBAND [LID_TOP]
Writes VARIANT/PART.msh and VARIANT/params_PART.json in the current directory.
Geometry rebuilt in gmsh/OCC from the generator's parameters (corner radii, engraving,
detent and rim lead-in left out).  'baseline' leaves out the reinforcement features.
A fine band (HBAND) is put on the stress concentrations in every variant."""
import sys, json, os, gmsh, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_lga3647_box as B
part, var, h, hb = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
R = not var.startswith("baseline")
if len(sys.argv) > 5:                      # lid top thickness override (variant study)
    B.Z_TOTAL = B.Z_CEIL + float(sys.argv[5])
out = var; os.makedirs(out, exist_ok=True)
occ = gmsh.model.occ
def box(x0, x1, y0, y1, z0, z1): return (3, occ.addBox(x0, y0, z0, x1 - x0, y1 - y0, z1 - z0))
def prism(pts, d):
    p = [occ.addPoint(*q) for q in pts]
    l = [occ.addLine(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]
    s = occ.addPlaneSurface([occ.addCurveLoop(l)])
    return [e for e in occ.extrude([(2, s)], *d) if e[0] == 3][0]
gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
hx, hy, ZF = B.IN_X / 2, B.IN_Y / 2, B.ZF
ux, uy, ox, oy = B.UP_X / 2, B.UP_Y / 2, B.OUT_X / 2, B.OUT_Y / 2
bands = []                                 # (x0,x1,y0,y1,z0,z1) refined regions
if part == "base":
    S, Zt = B.SHOULDER, B.Z_TOP_BASE
    body = [box(-ox, ox, -oy, oy, 0, S), box(-ux, ux, -uy, uy, S - 1, Zt)]
    cut = [box(-hx, hx, -hy, hy, ZF, Zt + 1)]
    for s in (-1, 1):
        xa, xb = sorted((s * hx, s * (ux + 1)))
        cut.append(box(xa, xb, -hy, hy, ZF + B.H_SIDE, Zt + 1))
    add, win = [], []
    if R:
        f, c = B.SHOULDER_FILLET, B.BASE_TOP_CHAMFER
        for s in (-1, 1):                  # shoulder fillets (4 sides) and top chamfer of the end walls
            add.append(prism([(s * (ux - .5), -uy - f, S - .5), (s * (ux + f + .5), -uy - f, S - .5), (s * (ux - .5), -uy - f, S + f + .5)], (0, 2 * (uy + f), 0)))
            add.append(prism([(-ux - f, s * (uy - .5), S - .5), (-ux - f, s * (uy + f + .5), S - .5), (-ux - f, s * (uy - .5), S + f + .5)], (2 * (ux + f), 0, 0)))
            cut.append(prism([(-ux - 1, s * (uy - c), Zt), (-ux - 1, s * (uy + .5), Zt - c - .5), (-ux - 1, s * (uy + .5), Zt)], (2 * ux + 2, 0, 0)))
    shell, _ = occ.cut(occ.fuse([body[0]], [body[1]])[0], cut)
    HS, HP = B.H_SIDE, B.H_PLATE
    u = B.PLATE_UP
    prof = [(-hx, 0), (hx, 0), (hx, HS), (u + 2, HS), (u, HS + 2), (u, HP - 1.5), (u - 1.5, HP), (-u + 1.5, HP), (-u, HP - 1.5), (-u, HS + 2), (-u - 2, HS), (-hx, HS)]
    for k in range(1, B.N + 1):
        yB = B.Y0 + B.PITCH * (k - 1) + B.GAP + B.RAIL
        if k < B.N: add.append(prism([(x, yB, z + ZF) for x, z in prof], (0, B.PLATE, 0)))
        add.append(box(-hx, hx, yB - B.RAIL, yB, ZF, ZF + B.RAIL_BOT_H))
        seg = [(yB, B.SEG_Z0 - B.RAIL), (yB - B.RAIL, B.SEG_Z0), (yB - B.RAIL, HP - 0.8), (yB - B.RAIL + 0.8, HP), (yB, HP)]
        for s in (-1, 1):
            xa = min(s * B.SEG_X[0], s * B.SEG_X[1])
            add.append(prism([(xa, y, z + ZF) for y, z in seg], (B.SEG_X[1] - B.SEG_X[0], 0, 0)))
            if R:
                r = B.ROOT_FILLET
                add.append(prism([(s * hx, yB, ZF), (s * (hx - r), yB, ZF), (s * hx, yB - r, ZF)], (0, 0, HS)))
        win.append(prism([(x, yB - 0.1, z + ZF) for x, z in B.WIN], (0, (B.PLATE + 0.2) if k < B.N else 1.5, 0)))
    full, _ = occ.fuse(shell, add)
    occ.cut(full, win)
    for s in (-1, 1):                      # shoulder ring + divider/side-wall junction near the wall top
        bands += [sorted((s * (ux - 2), s * (ux + 2.5))) + [-oy, oy, S - 2, S + 3], [-ox, ox] + sorted((s * (uy - 2), s * (uy + 2.5))) + [S - 2, S + 3],
                  sorted((s * (hx - 2.5), s * (hx + 1))) + [-hy, hy, ZF + HS - 5, ZF + HS]]
else:
    Zc, Zt, S = B.Z_CEIL, B.Z_TOTAL, B.SHOULDER
    xw, yw = ux + B.LID_CLR, uy + B.LID_CLR
    o = box(-ox, ox, -oy, oy, S, Zt)
    c = [box(-xw, xw, -yw, yw, S - 1, Zc)]
    for s in (-1, 1):
        c.append(box(-B.OUT_X, B.OUT_X, s * B.STRAP_Y - B.STRAP_W / 2, s * B.STRAP_Y + B.STRAP_W / 2, Zt - B.STRAP_D, Zt + 1))
    lid, _ = occ.cut([o], c)
    if R:
        a, g, add = B.LID_CHAMFER, B.LID_GUSSET, []
        for s in (-1, 1):
            add.append(prism([(s * (xw + .2), -yw, Zc + .2), (s * (xw - a - .2), -yw, Zc + .2), (s * (xw + .2), -yw, Zc - a - .2)], (0, 2 * yw, 0)))
            add.append(prism([(-xw, s * (yw + .2), Zc + .2), (-xw, s * (yw - a - .2), Zc + .2), (-xw, s * (yw + .2), Zc - a - .2)], (2 * xw, 0, 0)))
            if g:
                yg = hy - 0.5
                add.append(prism([(s * (xw + .2), -yg, Zc + .2), (s * (xw - g - .2), -yg, Zc + .2), (s * (xw + .2), -yg, Zc - g - .2)], (0, 2 * yg, 0)))
        occ.fuse(lid, add)
    for s in (-1, 1):
        bands += [sorted((s * (xw - 4.5), s * ox)) + [-oy, oy, Zc - 4.5, Zt], [-ox, ox] + sorted((s * (yw - 3), s * oy)) + [Zc - 3, Zt]]
occ.synchronize()
vols = gmsh.model.getEntities(3)
vol = sum(occ.getMass(3, v[1]) for v in vols) / 1000
print(part, var, "solids:", len(vols), "volume cm3:", round(vol, 2))
fl = []
for b in bands:
    f = gmsh.model.mesh.field.add("Box")
    for key, val in zip(("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax"), b): gmsh.model.mesh.field.setNumber(f, key, val)
    gmsh.model.mesh.field.setNumber(f, "VIn", hb); gmsh.model.mesh.field.setNumber(f, "VOut", h); gmsh.model.mesh.field.setNumber(f, "Thickness", 3.0)
    fl.append(f)
fm = gmsh.model.mesh.field.add("Min"); gmsh.model.mesh.field.setNumbers(fm, "FieldsList", fl); gmsh.model.mesh.field.setAsBackgroundMesh(fm)
gmsh.option.setNumber("Mesh.MeshSizeMax", h); gmsh.option.setNumber("Mesh.MeshSizeMin", hb * 0.9)
gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0); gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
gmsh.option.setNumber("Mesh.Algorithm3D", 10); gmsh.option.setNumber("Mesh.Optimize", 1); gmsh.option.setNumber("General.NumThreads", 8)
gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
gmsh.model.mesh.generate(3)
gmsh.model.addPhysicalGroup(3, [v[1] for v in vols], 1)
gmsh.write(f"{out}/{part}.msh")
et, etag, en = gmsh.model.mesh.getElements(3)
print(part, var, "tets", len(etag[0])); gmsh.finalize()
json.dump(dict(N=B.N, ZF=B.ZF, IN_X=B.IN_X, IN_Y=B.IN_Y, Y0=B.Y0, PITCH=B.PITCH, GAP=B.GAP, RAIL=B.RAIL, OUT_X=B.OUT_X, OUT_Y=B.OUT_Y,
               SHOULDER=B.SHOULDER, Z_TOTAL=B.Z_TOTAL, Z_CEIL=B.Z_CEIL, variant=var, vol_cm3=vol), open(f"{out}/params_{part}.json", "w"))
