"""Build docs/html/lga3647_cpu_box_interactive_3d.html: one self-contained HTML5 page with a 3D scene of the box in which
CPUs can be taken out of their slots and put back by dragging.
usage: build_interactive_3d.py THREE_DIR
THREE_DIR holds three.min.js and OrbitControls.js of three.js r147 (MIT licence; https://unpkg.com/three@0.147.0/build/three.min.js and
.../examples/js/controls/OrbitControls.js).  Both are embedded, so the page needs no server and no internet.
Base and lid are the generator's meshes; the CPU is models/lga3647_cpu_model.stl stood upright.  Tilt limits per lift
height come from docs/data/removal_sweep.json.  Movement is guided by the slot geometry; it is not a physics simulation."""
import sys, os, io, json, base64, numpy as np, trimesh
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import make_lga3647_box as B
three = open(os.path.join(sys.argv[1], "three.min.js")).read(); orbit = open(os.path.join(sys.argv[1], "OrbitControls.js")).read()
def soup(tm):                      # triangle soup, float32, base64
    return base64.b64encode(np.asarray(tm.triangles, np.float32).tobytes()).decode()
base = B.to_trimesh(B.make_base()); lid = B.to_trimesh(B.make_lid())
cpu = trimesh.load(os.path.join(ROOT, "models", "lga3647_cpu_model.stl"))
T = B.CPU_T_MIN + (B.CPU_T_MAX - B.CPU_T_MIN) / 2 + B.LSC                # nominal 5.525 + components
v = cpu.vertices                    # model frame: x long (centred), y short (centred), z 0 (components) .. T (heat spreader)
# slot frame: x across the slot (centred), y from the heat-spreader-side divider face, z up from the slot floor
cpu_slot = trimesh.Trimesh(np.c_[-v[:, 1], 0.25 + (v[:, 2].max() - v[:, 2]), v[:, 0] + 38.0], cpu.faces, process=False)
tri = np.asarray(cpu_slot.triangles); yc = tri[:, :, 1].mean(1); ymax = tri[:, :, 1].max()
col = np.where(yc[:, None] > ymax - 1.15, [0.16, 0.16, 0.17], np.where(yc[:, None] > ymax - 2.25, [0.20, 0.52, 0.27], [0.80, 0.82, 0.84]))     # components, substrate, heat spreader
cpu_col = base64.b64encode(np.repeat(col, 3, axis=0).astype(np.float32).tobytes()).decode()
sweep = json.load(open(os.path.join(ROOT, "docs", "data", "removal_sweep.json")))["slots"][f"slot{B.N // 2}_normal"]
tilt = [abs(a if a is not None else 0.0) for a in sweep["free_angle_min"]]
im = Image.open(os.path.join(ROOT, "docs", "images", "renders", "lga3647_cpu_box_01_front_right.png")).convert("RGB"); im.thumbnail((900, 900)); buf = io.BytesIO(); im.save(buf, "JPEG", quality=80)
still = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
P = dict(N=B.N, Y0=B.Y0, PITCH=B.PITCH, ZF=B.ZF, H_PLATE=B.H_PLATE, OUT_X=B.OUT_X, OUT_Y=B.OUT_Y, Z_TOTAL=B.Z_TOTAL, SHOULDER=B.SHOULDER, CPU_H=76.0, CPU_T=float(v[:, 2].max()), tilt=tilt)
html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>LGA-3647 CPU box: interactive 3D model</title>
<style>
html,body{margin:0;min-height:100%;background:#eef0f3;color:#16202b;font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
html.js,html.js body{height:100%;overflow:hidden}
#view,#bar,#status{display:none}          /* shown only when JavaScript runs */
.js #view{display:block;position:fixed;inset:0;touch-action:none}
.js #bar{position:fixed;left:12px;top:12px;right:12px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;pointer-events:none}
#bar>*{pointer-events:auto}
h1{font-size:16px;margin:0 8px 0 0;background:rgba(255,255,255,.88);padding:7px 12px;border-radius:9px}
button{font:inherit;border:1px solid #c5ccd6;background:#fff;color:#16202b;border-radius:9px;padding:7px 13px;cursor:pointer}
button:hover{background:#f3f6fa}button.on{background:#2a78d6;border-color:#2a78d6;color:#fff}
.js #status{display:block;position:fixed;left:12px;bottom:12px;right:12px;background:rgba(255,255,255,.92);border:1px solid #d6dbe3;border-radius:10px;padding:9px 13px;max-width:760px}
#status b{font-weight:650}#status.warn{border-color:#e2a400;background:#fff8e1}
#hint{color:#4a5868;font-size:13.5px;margin-top:2px}
noscript{display:block;max-width:900px;margin:0 auto;padding:16px}noscript img{width:100%;height:auto;border-radius:10px}
</style></head><body>
<noscript><h2>LGA-3647 CPU box</h2><p>This page is an interactive 3D model and needs JavaScript and WebGL. With JavaScript switched off (some chat previews do that) only this still picture can be shown. Open the file in a normal browser to move the CPUs.</p><img alt="Render of the upright box with 12 CPUs" src="__STILL__"></noscript>
<div id="view"></div>
<div id="bar"><h1>LGA-3647 box, 12 CPUs upright</h1><button id="lid">Take the lid off</button><button id="cut">Cut-away</button><button id="reset">Reset</button></div>
<div id="status"><div id="msg"></div><div id="hint">Drag the background to look around, scroll or pinch to zoom. Drag a CPU up to lift it. Once clear of the box it follows the pointer, up and down and along the row; let go over the box to lower it into the marked slot, or beyond the box to lay it on the table.</div></div>
<script>document.documentElement.className = "js";</script>
<script>__THREE__</script>
<script>__ORBIT__</script>
<script>
"use strict";
const P = __PARAMS__;
const msgEl = document.getElementById("msg"), statusEl = document.getElementById("status");
function say(t, warn) { msgEl.innerHTML = t; statusEl.className = warn ? "warn" : ""; }
function f32(b64) { const s = atob(b64), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return new Float32Array(a.buffer); }
function geom(b64, colors) { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(f32(b64), 3)); if (colors) g.setAttribute("color", new THREE.BufferAttribute(f32(colors), 3)); g.computeVertexNormals(); return g; }
let renderer;
try { renderer = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true}); } catch (e) { say("<b>This browser could not start WebGL</b>, so the 3D model cannot be shown.", true); throw e; }
const view = document.getElementById("view"); renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2)); renderer.localClippingEnabled = true; view.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0xe3e6ea);
const camera = new THREE.PerspectiveCamera(32, 1, 5, 4000); camera.position.set(250, 210, 300);
const controls = new THREE.OrbitControls(camera, renderer.domElement); controls.target.set(40, 45, 0); controls.maxPolarAngle = Math.PI * 0.495; controls.minDistance = 120; controls.maxDistance = 1200; controls.update();
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8f98, 0.85)); const sun = new THREE.DirectionalLight(0xffffff, 0.75); sun.position.set(200, 400, 250); scene.add(sun);
const world = new THREE.Group(); world.rotation.x = -Math.PI / 2; scene.add(world);          // box frame: x across, y along the row, z up
const table = new THREE.Mesh(new THREE.PlaneGeometry(1400, 1400), new THREE.MeshBasicMaterial({color: 0xe3e6ea})); table.position.z = -0.05; world.add(table);
const pad = new THREE.Mesh(new THREE.PlaneGeometry(520, 420), new THREE.MeshBasicMaterial({color: 0xd3d8df})); pad.position.set(-20, 0, 0); world.add(pad);      // work mat under the box
const clip = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 1e6);                               // cut-away plane in world space (x = box x)
const boxMat = new THREE.MeshStandardMaterial({color: 0x48515e, roughness: 0.75, metalness: 0.05, side: THREE.DoubleSide, clippingPlanes: [clip]});
const lidMat = boxMat.clone(); lidMat.color.set(0x566170);
const baseMesh = new THREE.Mesh(geom("__BASE__"), boxMat); world.add(baseMesh);
const lidMesh = new THREE.Mesh(geom("__LID__"), lidMat); world.add(lidMesh);
const cpuGeom = geom("__CPU__", "__CPUCOL__");
const CLEAR = P.H_PLATE + 1.5, slotY = k => P.Y0 + P.PITCH * k, cpus = [];
const ghost = new THREE.Mesh(new THREE.BoxGeometry(57, 6.4, 3), new THREE.MeshBasicMaterial({color: 0x1baf7a, transparent: true, opacity: 0.55})); ghost.visible = false; world.add(ghost);
for (let k = 0; k < P.N; k++) {
  const pivot = new THREE.Group(), m = new THREE.Mesh(cpuGeom, new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.6, metalness: 0.15}));
  pivot.rotation.order = "ZXY"; m.position.set(0, -3.4, 0); pivot.add(m);                       // pivot on the bottom edge, mid thickness
  const c = {k: k, pivot: pivot, mesh: m, slot: k, lift: 0, tilt: 0, loose: null, x: 0, y: 0, yoff: 0}; m.userData.cpu = c; cpus.push(c); world.add(pivot); place(c);
}
function place(c) {
  if (c.loose) { c.pivot.rotation.set(-Math.PI / 2, 0, c.loose.rot); c.pivot.position.set(c.loose.x, c.loose.y, 3.7); return; }     // lying flat on the table, heat spreader up
  c.pivot.rotation.set(c.tilt * Math.PI / 180, 0, 0); c.pivot.position.set(c.x, (c.slot === null ? c.y : slotY(c.slot) + (c.yoff || 0)) + 3.4, P.ZF + c.lift);
}
let lidOn = true, lidAnim = null, cut = false; const lidHome = new THREE.Vector3(0, 0, 0), lidOff = new THREE.Vector3(-(P.OUT_X + 55), 0, -P.SHOULDER);
function tiltLimit(lift) { const i = Math.max(0, Math.min(P.tilt.length - 1, Math.round(lift))); return P.tilt[i]; }
function occupied(k, except) { return cpus.some(c => c !== except && c.slot === k && !c.loose); }
function nearestFree(y, except) { let best = null, bd = 1e9; for (let k = 0; k < P.N; k++) { if (occupied(k, except)) continue; const d = Math.abs(slotY(k) + 3.4 - y); if (d < bd) { bd = d; best = k; } } return best; }
const ray = new THREE.Raycaster(), ptr = new THREE.Vector2(); let drag = null;
function setPtr(e) { const r = renderer.domElement.getBoundingClientRect(); ptr.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1); ray.setFromCamera(ptr, camera); }
const HOVER = CLEAR + 10, TOPZ = P.ZF + P.H_PLATE;
function pxPerMm(c, ax) {           // how many screen pixels one millimetre along a box axis covers at this CPU (vector in px)
  const r = renderer.domElement.getBoundingClientRect(), a = c.pivot.position.clone(), b2 = a.clone(); b2[ax] += 1; world.localToWorld(a); world.localToWorld(b2); a.project(camera); b2.project(camera);
  return new THREE.Vector2((b2.x - a.x) * r.width / 2, -(b2.y - a.y) * r.height / 2);
}
function carry(c) {                 // free CPU: the grabbed point follows the pointer in a vertical plane, along the row of slots (or across it when the view looks along the row)
  const o = world.worldToLocal(ray.ray.origin.clone()), d = ray.ray.direction.clone().applyQuaternion(world.quaternion.clone().invert());
  const cam = world.worldToLocal(camera.position.clone()), vx = cam.x - c.x, vy = cam.y - (c.y + 3.4), alongRow = Math.abs(vx) / (Math.hypot(vx, vy) || 1) >= 0.3;
  const t = alongRow ? (c.x + drag.gx - o.x) / (d.x || 1e-9) : (c.y + 3.4 - o.y) / (d.y || 1e-9); if (!(t > 0) || !isFinite(t)) return;
  const p = o.add(d.multiplyScalar(t));
  if (alongRow) drag.ty = Math.max(-190, Math.min(190, p.y - 3.4)); else drag.tx = Math.max(-190, Math.min(190, p.x - drag.gx));
  const nearBox = Math.abs(drag.tx) < P.OUT_X / 2 + 45 && Math.abs(drag.ty + 3.4) < P.OUT_Y / 2 + 40;        // rise above the walls before reaching them
  drag.tz = Math.max(nearBox ? CLEAR : 0, Math.min(190, p.z - P.ZF - drag.gz));
}
function overBox(x, y) { return Math.abs(x) < P.OUT_X / 2 + 12 && Math.abs(y + 3.4) < P.OUT_Y / 2 + 6; }
function goFree(c) { if (c.slot !== null) { c.y = slotY(c.slot); c.slot = null; } c.tilt = 0; drag.mode = "free"; drag.tx = c.x; drag.ty = c.y; drag.tz = Math.max(c.lift, 0); }
let hovered = null;
function hover(e) {
  setPtr(e); const h = ray.intersectObjects(cpus.map(c => c.mesh), false)[0], c = h && !(lidOn && !h.object.userData.cpu.loose) ? h.object.userData.cpu : null;
  if (c !== hovered) { if (hovered) hovered.mesh.material.emissive.set(0x000000); hovered = c; if (c) c.mesh.material.emissive.set(0x1c2f45); }
  renderer.domElement.style.cursor = c ? "grab" : "";
}
view.addEventListener("pointerdown", e => {            // capture phase on the container: a hit on a CPU never reaches the orbit controls
  if (e.button > 0) return; setPtr(e); const hit = ray.intersectObjects(cpus.map(c => c.mesh), false)[0]; if (!hit) return;
  const c = hit.object.userData.cpu;
  if (lidOn && !c.loose) { say("<b>The lid is on.</b> Take it off first: the CPUs cannot be reached.", true); return; }
  e.stopPropagation(); e.preventDefault(); controls.enabled = false; renderer.domElement.style.cursor = "grabbing";
  for (let i = anims.length - 1; i >= 0; i--) if (anims[i].c === c) anims.splice(i, 1);        // a grab stops any slide this CPU was doing
  const gl = c.loose ? new THREE.Vector3(0, 0, 38) : c.pivot.worldToLocal(hit.point.clone());           // where on the CPU it was grabbed: across (x) and height above its bottom edge (z)
  drag = {c: c, sx: e.clientX, sy: e.clientY, lift0: c.lift, mode: "slot", tx: c.x, ty: c.y, gx: gl.x, gz: Math.max(0, Math.min(P.CPU_H, gl.z))};
  if (c.loose) { c.x = c.loose.x; c.y = c.loose.y - 3.4 + 38; c.loose = null; c.slot = null; c.lift = 0; c.tilt = 0; drag.gx = 0; place(c); goFree(c); drag.tz = 30; }
  else if (c.slot === null) goFree(c);
  say("<b>CPU " + (c.k + 1) + "</b> picked up.");
}, true);
window.addEventListener("pointermove", e => {
  if (!drag) { if (e.target === renderer.domElement) hover(e); return; }
  setPtr(e); const c = drag.c;
  if (drag.mode === "slot") {                                      // guided by the slot: up and down with the pointer, and a tilt as far as the slot allows
    const up = pxPerMm(c, "z"), along = pxPerMm(c, "y"), dx = e.clientX - drag.sx, dy = e.clientY - drag.sy, ul = Math.max(up.length(), 1.2), al = Math.max(along.length(), 1.2);
    const lift = Math.max(0, drag.lift0 + (dx * up.x + dy * up.y) / (up.length() || 1) / ul);
    if (lift >= CLEAR) { goFree(c); }
    else {
      const want = (dx * along.x + dy * along.y) / (along.length() || 1) / al * 0.5, lim = tiltLimit(lift); c.lift = lift; c.x = 0; c.tilt = -Math.max(0, Math.min(lim, -want));
      const blocked = (-want > lim + 0.6) || (want > 0.9); boxMat.emissive.set(blocked ? 0x7a3b00 : 0x000000);
      say("<b>CPU " + (c.k + 1) + "</b> in slot " + (c.slot + 1) + ": lifted " + lift.toFixed(0) + " mm, tilted " + Math.abs(c.tilt).toFixed(1) + "° (the slot allows " + lim.toFixed(2) + "° here)" + (blocked ? " <b>held by the divider</b>" : ""), blocked);
      ghost.visible = false; place(c); return;
    }
  }
  carry(c);
  boxMat.emissive.set(0x000000); const k = overBox(drag.tx, drag.ty) ? nearestFree(drag.ty + 3.4, c) : null;
  ghost.visible = k !== null; if (k !== null) ghost.position.set(0, slotY(k) + 3.2, TOPZ + 2);
  say("<b>CPU " + (c.k + 1) + "</b> is free. " + (k !== null ? "Let go to lower it into <b>slot " + (k + 1) + "</b>." : "Let go here to lay it on the table."));
});
function release(e) {
  if (!drag) return; const c = drag.c, d = drag; drag = null; controls.enabled = true; ghost.visible = false; boxMat.emissive.set(0x000000); renderer.domElement.style.cursor = "";
  if (d.mode === "slot") { animate(c, {lift: 0, tilt: 0, x: 0}, () => say("<b>CPU " + (c.k + 1) + "</b> is seated in slot " + (c.slot + 1) + ".")); return; }
  c.x = d.tx; c.y = d.ty; c.lift = Math.max(c.lift, 0); const k = overBox(c.x, c.y) ? nearestFree(c.y + 3.4, c) : null;
  if (k !== null) { c.slot = k; c.y = 0; const y0 = d.ty - slotY(k); c.yoff = y0; animate(c, {x: 0, yoff: 0, lift: Math.max(c.lift, HOVER)}, () => animate(c, {lift: 0}, () => say("<b>CPU " + (c.k + 1) + "</b> is seated in slot " + (k + 1) + "."))); }
  else { const clearX = P.OUT_X / 2 + 36, nearY = Math.abs(c.y + 3.4) < P.OUT_Y / 2 + 80;      // keep a laid-down CPU clear of the box
    c.loose = {x: (nearY && Math.abs(c.x) < clearX) ? (c.x < 0 ? -clearX : clearX) : c.x, y: c.y + 3.4 - 38, rot: 0}; c.lift = 0; place(c); say("<b>CPU " + (c.k + 1) + "</b> lies on the table. Drag it to pick it up again."); }
}
window.addEventListener("pointerup", release); window.addEventListener("pointercancel", release);
const anims = [];
function animate(c, to, done) { const from = {}; for (const key in to) from[key] = c[key]; anims.push({c: c, from: from, to: to, t: 0, done: done}); }
function lidTo(off) { lidAnim = {from: lidMesh.position.clone(), mid: new THREE.Vector3(off ? 0 : lidOff.x, 0, 75), to: (off ? lidOff : lidHome).clone(), t: 0}; lidOn = !off;
  document.getElementById("lid").textContent = off ? "Put the lid on" : "Take the lid off"; say(off ? "Lid off. <b>Drag a CPU upward</b> to take it out." : "Lid on."); }
document.getElementById("lid").onclick = () => {
  if (lidOn) { lidTo(true); return; }
  if (cpus.some(c => !c.loose && (c.slot === null || c.lift > 0.5))) { say("<b>A CPU is not seated.</b> Seat it or lay it on the table before closing the lid.", true); return; }
  lidTo(false);
};
document.getElementById("cut").onclick = e => { cut = !cut; clip.constant = cut ? 0 : 1e6; e.target.className = cut ? "on" : ""; say(cut ? "Cut-away: one half of base and lid is hidden, showing dividers, rails and the relief windows." : "Cut-away off."); };
document.getElementById("reset").onclick = () => { cpus.forEach((c, k) => { c.slot = k; c.lift = 0; c.tilt = 0; c.x = 0; c.yoff = 0; c.loose = null; place(c); }); anims.length = 0; lidAnim = null; lidMesh.position.copy(lidHome); lidOn = true; document.getElementById("lid").textContent = "Take the lid off"; say("Reset: 12 CPUs seated, lid on."); };
function resize() { const w = view.clientWidth, h = view.clientHeight; renderer.setSize(w, h, false); renderer.domElement.style.width = w + "px"; renderer.domElement.style.height = h + "px"; camera.aspect = w / h; camera.fov = w < h ? Math.min(70, 30 * h / w) : 32; camera.updateProjectionMatrix(); }
window.addEventListener("resize", resize); resize();
const ease = t => t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
function step(dt) {
  for (let i = anims.length - 1; i >= 0; i--) { const a = anims[i]; a.t = Math.min(1, a.t + dt / 0.45); const e = ease(a.t); for (const key in a.to) a.c[key] = a.from[key] + (a.to[key] - a.from[key]) * e; place(a.c); if (a.t >= 1) { anims.splice(i, 1); if (a.done) a.done(); } }
  if (drag && drag.mode === "free") { const c = drag.c, f = Math.min(1, dt * 18); c.x += (drag.tx - c.x) * f; c.y += (drag.ty - c.y) * f; c.lift += (drag.tz - c.lift) * f; place(c); }      // glide to the pointer
  if (lidAnim) { lidAnim.t = Math.min(1, lidAnim.t + dt / 0.9); const e = ease(lidAnim.t), a = lidAnim.from, m = lidAnim.mid, b = lidAnim.to;
    lidMesh.position.set((1 - e) * a.x + e * b.x, 0, (1 - e) * (1 - e) * a.z + 2 * e * (1 - e) * (m.z + 60) + e * e * b.z); if (lidAnim.t >= 1) lidAnim = null; }
}
let last = performance.now();
function frame(now) { step(Math.min(0.05, (now - last) / 1000)); last = now; renderer.render(scene, camera); requestAnimationFrame(frame); }
say("12 CPUs are seated and the lid is on. <b>Take the lid off</b> to start.");
// scripted moves for checking the page: add #demo=out6, #demo=table6, #demo=move6to3 or #demo=cut to the address
const demo = (location.hash.match(/demo=([a-z0-9]+)/) || [])[1];
if (demo) { lidMesh.position.copy(lidOff); lidOn = false; document.getElementById("lid").textContent = "Put the lid on"; const m = demo.match(/([a-z]+)(\\d+)?(?:to(\\d+))?/), c = cpus[(parseInt(m[2] || "6") - 1)];
  if (m[1] === "out") { c.lift = 45; c.tilt = -tiltLimit(45); say("<b>CPU " + (c.k + 1) + "</b> in slot " + (c.slot + 1) + ": lifted 45 mm, tilted " + tiltLimit(45).toFixed(2) + "°"); }
  if (m[1] === "table") { c.slot = null; c.loose = {x: 95, y: -20, rot: 0}; say("<b>CPU " + (c.k + 1) + "</b> lies on the table."); }
  if (m[1] === "move") { const o = cpus[parseInt(m[3]) - 1]; o.slot = null; o.loose = {x: 95, y: -40, rot: 0}; place(o); c.slot = parseInt(m[3]) - 1; say("<b>CPU " + (c.k + 1) + "</b> is seated in slot " + (c.slot + 1) + "."); }
  if (m[1] === "cut") { cut = true; clip.constant = 0; document.getElementById("cut").className = "on"; }
  place(c);
  if (m[1] === "drag" || m[1] === "dragout" || m[1] === "dragslot") setTimeout(() => {     // the same moves through real pointer events, to check picking and dragging
    renderer.render(scene, camera); const r = renderer.domElement.getBoundingClientRect(), q = new THREE.Vector3(0, 0, 60); c.pivot.localToWorld(q); q.project(camera);
    let x = r.left + (q.x + 1) / 2 * r.width, y = r.top + (1 - q.y) / 2 * r.height; const ev = (t, tgt) => tgt.dispatchEvent(new PointerEvent(t, {clientX: x, clientY: y, pointerId: 7, bubbles: true, cancelable: true}));
    ev("pointerdown", renderer.domElement); for (let i = 0; i < 12; i++) { y -= (m[1] === "drag" ? 14 : 30); ev("pointermove", window); }
    if (m[1] === "dragout") { for (let i = 0; i < 14; i++) { x += 22; ev("pointermove", window); } ev("pointerup", window); }
    if (m[1] === "dragslot") { for (let i = 0; i < 6; i++) { x -= 9; y += 4; ev("pointermove", window); } }
  }, 300); }
requestAnimationFrame(frame);
</script></body></html>
"""
html = (html.replace("__THREE__", three).replace("__ORBIT__", orbit).replace("__PARAMS__", json.dumps(P)).replace("__BASE__", soup(base)).replace("__LID__", soup(lid))
        .replace("__CPUCOL__", cpu_col).replace("__CPU__", soup(cpu_slot)).replace("__STILL__", still))
out = os.path.join(ROOT, "docs", "html", "lga3647_cpu_box_interactive_3d.html"); open(out, "w").write(html)
print(out, round(len(html) / 1e6, 2), "MB; triangles:", len(base.faces), len(lid.faces), len(cpu.faces))
