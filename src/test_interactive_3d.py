"""Mouse-interaction tests of docs/html/lga3647_cpu_box_interactive_3d.html, driven through a real browser.
usage: test_interactive_3d.py [SCREENSHOT_DIR]      needs `pip install playwright` and Google Chrome (software WebGL is used, no GPU needed)
Each test moves the real mouse pointer (down / move / up) and then reads the page's state; exit code 1 if a test fails."""
import sys, os, math
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); URL = "file://" + os.path.join(ROOT, "docs", "html", "lga3647_cpu_box_interactive_3d.html")
SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond), detail)); print(("PASS" if cond else "FAIL"), name, "|", detail, flush=True)

STATE = """(() => cpus.map(c => ({k: c.k, slot: c.slot, lift: +c.lift.toFixed(2), tilt: +c.tilt.toFixed(3), x: +c.x.toFixed(2), y: +c.y.toFixed(2), loose: c.loose ? {x: +c.loose.x.toFixed(1), y: +c.loose.y.toFixed(1)} : null})))()"""
def state(pg): return pg.evaluate(STATE)
def cam(pg): return pg.evaluate("[camera.position.x, camera.position.y, camera.position.z]")
def screen(pg, k, h=70.0, dx=0.0):
    """Screen position of a point on CPU k: h mm above its bottom edge, dx mm across (seated or lifted), or its centre when it lies on the table."""
    return pg.evaluate("""([k, h, dx]) => { const c = cpus[k], r = renderer.domElement.getBoundingClientRect(); c.pivot.updateWorldMatrix(true, true);
        const q = c.loose ? new THREE.Vector3(0, -3.6, 38) : new THREE.Vector3(dx, -3.2, h); c.pivot.localToWorld(q); q.project(camera);
        return [r.left + (q.x + 1) / 2 * r.width, r.top + (1 - q.y) / 2 * r.height]; }""", [k, h, dx])
def hit(pg, x, y):
    """Which CPU is under this screen point (-1 for none)."""
    return pg.evaluate("""([x, y]) => { const r = renderer.domElement.getBoundingClientRect(), p = new THREE.Vector2((x - r.left) / r.width * 2 - 1, -(y - r.top) / r.height * 2 + 1), rc = new THREE.Raycaster();
        rc.setFromCamera(p, camera); const h = rc.intersectObjects(cpus.map(c => c.mesh), false)[0]; return h ? h.object.userData.cpu.k : -1; }""", [x, y])
def grab_point(pg, k):
    """A visible point of CPU k (not hidden by a CPU in front)."""
    for h in (74, 72, 68, 60, 50, 38, 20, 8):
        for dx in (0, -20, 20, -26, 26):
            x, y = screen(pg, k, h, dx)
            if 0 < x < 1200 and 60 < y < 720 and hit(pg, x, y) == k: return x, y
    return None
def top_of_slot(pg, k, x=0.0):
    """Screen position at which the grabbed point of the carried CPU must be for the CPU to hover over slot k."""
    return pg.evaluate("""([k, x]) => { const r = renderer.domElement.getBoundingClientRect(), q = new THREE.Vector3(x + drag.gx, P.Y0 + P.PITCH * k + 3.4, P.ZF + HOVER + 15 + drag.gz); world.localToWorld(q); q.project(camera);
        return [r.left + (q.x + 1) / 2 * r.width, r.top + (1 - q.y) / 2 * r.height]; }""", [k, x])
def carry_to(pg, frm, to, n=10):
    for i in range(1, n + 1): pg.mouse.move(frm[0] + (to[0] - frm[0]) * i / n, frm[1] + (to[1] - frm[1]) * i / n, steps=4); pg.wait_for_timeout(35)
    pg.wait_for_timeout(450)
def drag(pg, start, moves, release=True, steps=8):
    pg.mouse.move(*start); pg.mouse.down(); x, y = start
    for dx, dy in moves:
        x += dx; y += dy; pg.mouse.move(x, y, steps=steps); pg.wait_for_timeout(30)
    if release: pg.mouse.up(); pg.wait_for_timeout(1300)
    return x, y
def settle(pg, ms=1300): pg.wait_for_timeout(ms)
def shot(pg, name):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); pg.screenshot(path=os.path.join(SHOTS, name + ".png"))
def fresh(pg, lid_off=True):
    pg.goto(URL); pg.wait_for_timeout(500)
    if lid_off: pg.click("#lid"); settle(pg, 1200)

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={"width": 1200, "height": 800}); errors = []; pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    P = None

    # 1. lid on: the CPUs cannot be moved
    fresh(pg, lid_off=False); P = pg.evaluate("P"); CLEAR = P["H_PLATE"] + 1.5
    pg.evaluate("lidMesh.visible = false"); g = grab_point(pg, 5); pg.evaluate("lidMesh.visible = true"); c0 = cam(pg)
    drag(pg, g, [(0, -120)]); s = state(pg)
    check("lid on: dragging where a CPU is does not move any CPU", all(c["lift"] == 0 and c["slot"] == c["k"] for c in s), f"lifts {[c['lift'] for c in s][:4]}...")

    # 2. lid button
    fresh(pg); check("lid button takes the lid off", pg.evaluate("lidOn") is False and pg.evaluate("lidMesh.position.x") < -80, f"lid x {pg.evaluate('lidMesh.position.x'):.0f}")

    # 3. straight lift inside the slot, held
    g = grab_point(pg, 5); check("a visible grab point exists for CPU 6", g is not None, str(g))
    c0 = cam(pg); drag(pg, g, [(0, -60)], release=False); s = state(pg)[5]; shot(pg, "03_lift_in_slot")
    check("drag up 60 px: the CPU under the pointer lifts and stays in its slot", s["slot"] == 5 and 5 < s["lift"] < CLEAR and abs(s["x"]) < 1e-6, f"lift {s['lift']} mm")
    q = pg.evaluate("""([k, z0]) => { const c = cpus[k], r = renderer.domElement.getBoundingClientRect(), a = new THREE.Vector3(0, -3.2, 0); c.pivot.localToWorld(a); a.project(camera); return [r.left + (a.x + 1) / 2 * r.width, r.top + (1 - a.y) / 2 * r.height]; }""", [5, 0])
    q0 = pg.evaluate("""() => { const r = renderer.domElement.getBoundingClientRect(), a = new THREE.Vector3(0, P.Y0 + P.PITCH * 5 + 0.2, P.ZF); world.localToWorld(a); a.project(camera); return [r.left + (a.x + 1) / 2 * r.width, r.top + (1 - a.y) / 2 * r.height]; }""")
    moved = math.hypot(q[0] - q0[0], q[1] - q0[1]); check("the CPU moved on screen about as far as the pointer did (60 px)", abs(moved - 60) < 8, f"{moved:.1f} px")
    check("dragging a CPU does not orbit the camera", cam(pg) == c0, "")
    others = [c for c in state(pg) if c["k"] != 5]; check("no other CPU moved", all(c["lift"] == 0 and c["slot"] == c["k"] for c in others), "")
    # pointer tracking: the grabbed point stays under the pointer
    lifts = []; x, y = g[0], g[1] - 60
    for i in range(6): y -= 12; pg.mouse.move(x, y, steps=3); pg.wait_for_timeout(20); lifts.append(state(pg)[5]["lift"])
    check("lift rises steadily with the pointer", all(b_ > a for a, b_ in zip(lifts, lifts[1:])), str(lifts))
    pg.mouse.up(); settle(pg); s = state(pg)[5]; check("released inside the slot: it slides back and seats", s["lift"] == 0 and s["slot"] == 5 and s["tilt"] == 0, f"lift {s['lift']}")

    # 4. cannot be pushed below the slot floor
    g = grab_point(pg, 5); drag(pg, g, [(0, 150)], release=False); s = state(pg)[5]; check("drag down: lift stays at 0", s["lift"] == 0, f"lift {s['lift']}"); pg.mouse.up(); settle(pg)

    # 5. tilt inside the slot is limited
    g = grab_point(pg, 5); drag(pg, g, [(0, -70), (-90, 0)], release=False); s = state(pg)[5]; lim = P["tilt"][round(s["lift"])]; shot(pg, "05_tilt_limit")
    check("sideways pull inside the slot: tilt never exceeds the slot's limit", abs(s["tilt"]) <= lim + 1e-6 and s["slot"] == 5 and abs(s["x"]) < 1e-6, f"tilt {s['tilt']} deg, limit {lim} at lift {s['lift']}")
    drag_back = state(pg)[5]; pg.mouse.move(g[0] + 90, g[1] - 70, steps=8); pg.wait_for_timeout(40); s2 = state(pg)[5]
    check("sideways pull the other way: still inside the slot and within the limit", s2["slot"] == 5 and abs(s2["tilt"]) <= P["tilt"][round(s2["lift"])] + 1e-6, f"tilt {s2['tilt']}")
    pg.mouse.up(); settle(pg)

    # 6. lift clear of the box: becomes free; release over the box -> back into the only free slot
    g = grab_point(pg, 5); end = drag(pg, g, [(0, -150), (0, -150), (0, -60)], release=False); s = state(pg)[5]; shot(pg, "06_free_above_box")
    pg.wait_for_timeout(400); s = state(pg)[5]
    check("lifted above the dividers: the CPU is free and still over its slot", s["slot"] is None and s["lift"] >= CLEAR and abs(s["x"]) < 6 and abs(s["y"] - (P["Y0"] + P["PITCH"] * 5)) < 8, f"lift {s['lift']} (clear at {CLEAR}), x {s['x']} y {s['y']}")
    check("target-slot marker is shown over the box", pg.evaluate("ghost.visible"), pg.inner_text("#msg"))
    pg.mouse.up(); settle(pg, 1600); s = state(pg)[5]; check("released over the box: it lowers into the free slot", s["slot"] == 5 and s["lift"] == 0 and abs(s["x"]) < 1e-6, f"slot {s['slot']} lift {s['lift']}")

    # 7. take a CPU out and lay it on the table
    g = grab_point(pg, 2); drag(pg, g, [(0, -150), (0, -150), (0, -40), (150, 0), (150, 0), (120, 40)]); s = state(pg)[2]; shot(pg, "07_on_table")
    clear = s["loose"] is not None and (abs(s["loose"]["x"]) >= P["OUT_X"] / 2 + 30 or abs(s["loose"]["y"]) >= P["OUT_Y"] / 2 + 30)
    check("dragged out beside the box and released: it lies on the table, clear of the box", clear, str(s["loose"]))
    check("message says so", "lies on the table" in pg.inner_text("#msg"), pg.inner_text("#msg"))

    # 8. move another CPU into the emptied slot 3, aiming with the pointer
    g = grab_point(pg, 7); x, y = drag(pg, g, [(0, -150), (0, -150), (0, -40)], release=False)
    tgt = top_of_slot(pg, 2); carry_to(pg, (x, y), tgt); s = state(pg)[7]
    near = pg.evaluate("ghost.visible ? Math.round((ghost.position.y - 3.2 - P.Y0) / P.PITCH) : -1"); shot(pg, "08_over_empty_slot")
    gp = pg.evaluate("""() => { const c = drag.c, r = renderer.domElement.getBoundingClientRect(), q = new THREE.Vector3(drag.gx, 0, drag.gz); c.pivot.localToWorld(q); q.project(camera); return [r.left + (q.x + 1) / 2 * r.width, r.top + (1 - q.y) / 2 * r.height]; }""")
    check("carried CPU follows the pointer: the grabbed point is within 6 px of the pointer", math.hypot(gp[0] - tgt[0], gp[1] - tgt[1]) < 6, f"{math.hypot(gp[0] - tgt[0], gp[1] - tgt[1]):.1f} px")
    check("and the CPU hovers over slot 3", abs(s["x"]) < 3 and abs(s["y"] - (P["Y0"] + P["PITCH"] * 2)) < 3, f"x {s['x']} y {s['y']}")
    check("pointer over the emptied slot 3: the marker shows slot 3", near == 2, f"marker over slot {near + 1}")
    pg.mouse.up(); settle(pg, 1900); s = state(pg)[7]
    check("released: CPU 8 is seated in slot 3, upright and on the floor", s["slot"] == 2 and s["lift"] == 0 and abs(s["x"]) < 1e-6 and s["loose"] is None, f"slot {None if s['slot'] is None else s['slot'] + 1}, lift {s['lift']}")
    occ = [c["slot"] for c in state(pg) if c["slot"] is not None]; check("no slot holds two CPUs", len(occ) == len(set(occ)), str(sorted(occ)))
    # pointer over an occupied slot: the marker goes to the nearest free one, never onto an occupied slot
    g = grab_point(pg, 10); x, y = drag(pg, g, [(0, -150), (0, -150), (0, -40)], release=False); carry_to(pg, (x, y), top_of_slot(pg, 4))
    near = pg.evaluate("ghost.visible ? Math.round((ghost.position.y - 3.2 - P.Y0) / P.PITCH) : -1"); occ = [c["slot"] for c in state(pg) if c["slot"] is not None]
    check("pointer over an occupied slot: the marker is on a free slot instead", near != -1 and near not in occ, f"marker slot {near + 1}, occupied {sorted(o + 1 for o in occ)}")
    carry_to(pg, top_of_slot(pg, 4), top_of_slot(pg, 10)); pg.mouse.up(); settle(pg, 1900); check("carried back to its own slot 11 and released: seated there", state(pg)[10]["slot"] == 10 and state(pg)[10]["lift"] == 0, str(state(pg)[10]["slot"]))

    # 9. pick the CPU up from the table and put it into the free slot 8
    g = screen(pg, 2); check("the CPU on the table is under its screen point", hit(pg, *g) == 2, str(g))
    pg.mouse.move(*g); pg.wait_for_timeout(120); check("hovering it shows the grab cursor", pg.evaluate("renderer.domElement.style.cursor") == "grab", pg.evaluate("renderer.domElement.style.cursor"))
    pg.mouse.down(); pg.mouse.move(g[0], g[1] - 20, steps=4); pg.wait_for_timeout(500); s = state(pg)[2]
    check("mouse down on it: it stands up and follows the pointer", s["loose"] is None and s["slot"] is None and s["tilt"] == 0, f"lift {s['lift']}")
    free = [k for k in range(P["N"]) if k not in [c["slot"] for c in state(pg) if c["slot"] is not None]]
    carry_to(pg, (g[0], g[1] - 20), top_of_slot(pg, free[0])); shot(pg, "09_back_over_box"); s = state(pg)[2]
    check("carried over the box: it has risen above the dividers", s["lift"] >= CLEAR, f"lift {s['lift']}"); pg.mouse.up(); settle(pg, 1900); s = state(pg)[2]
    check("carried over the free slot and released: seated in exactly that slot", s["slot"] == free[0] and s["lift"] == 0 and s["loose"] is None, f"free {[k + 1 for k in free]}, got {None if s['slot'] is None else s['slot'] + 1}")
    st = state(pg); check("all 12 CPUs are seated, one per slot", sorted(c["slot"] for c in st if c["slot"] is not None) == list(range(P["N"])) and all(c["lift"] == 0 for c in st), "")
    pg.mouse.move(1100, 700); pg.wait_for_timeout(120); check("away from the CPUs the cursor is the normal one", pg.evaluate("renderer.domElement.style.cursor") == "", "")

    # 10. background drag orbits, wheel zooms, CPUs untouched
    c0 = cam(pg); drag(pg, (1050, 650), [(-120, -40)]); c1 = cam(pg); check("dragging the background orbits the camera", c1 != c0, "")
    d0 = pg.evaluate("camera.position.distanceTo(controls.target)"); pg.mouse.move(600, 400); pg.mouse.wheel(0, -400); pg.wait_for_timeout(300); d1 = pg.evaluate("camera.position.distanceTo(controls.target)")
    check("mouse wheel zooms", abs(d1 - d0) > 5, f"{d0:.0f} -> {d1:.0f}"); pg.mouse.wheel(0, 400); pg.wait_for_timeout(300)
    check("orbit and zoom did not move any CPU", all(c["lift"] == 0 for c in state(pg)), "")

    # 11. dragging still works from other viewing directions
    for name, pos in (("from the other side", (-260, 200, -300)), ("along the row", (20, 150, 420)), ("from high above", (60, 520, 120)), ("from low", (330, 60, 240))):
        fresh(pg); pg.evaluate("([x, y, z]) => { camera.position.set(x, y, z); controls.update(); }", list(pos)); pg.wait_for_timeout(150)
        k = next((k for k in (5, 6, 4, 8, 2, 0, 11) if grab_point(pg, k)), None)
        if k is None: check(f"view {name}: a CPU can be grabbed", False, "no visible grab point"); continue
        g = grab_point(pg, k); drag(pg, g, [(0, -50)], release=False); s = state(pg)[k]; ptr_gap = None
        q = screen(pg, k, 0, 0); shot(pg, "11_" + name.replace(" ", "_"))
        check(f"view {name}: drag up 50 px lifts CPU {k + 1} a sensible amount", s["slot"] == k and 3 < s["lift"] < 75, f"lift {s['lift']} mm")
        pg.mouse.up(); settle(pg); check(f"view {name}: it seats again after release", state(pg)[k]["lift"] == 0, "")

    # 12. releasing outside the window, and a second press during the settle animation
    fresh(pg); g = grab_point(pg, 5); pg.mouse.move(*g); pg.mouse.down(); pg.mouse.move(g[0], g[1] - 80, steps=6); pg.mouse.move(g[0], -40, steps=6); pg.mouse.up(); settle(pg, 1700)
    s = state(pg)[5]; check("pointer released above the window edge: the CPU ends seated in a slot or on the table, not hanging", (s["slot"] is not None and s["lift"] == 0) or s["loose"] is not None, str(s))
    pg.evaluate("document.getElementById('reset').click()"); pg.click("#lid"); settle(pg, 1200)
    g = grab_point(pg, 5); drag(pg, g, [(0, -60)], release=True, steps=4) if False else None
    pg.mouse.move(*g); pg.mouse.down(); pg.mouse.move(g[0], g[1] - 60, steps=6); pg.mouse.up(); pg.wait_for_timeout(120)          # still sliding back
    g2 = grab_point(pg, 5)
    if g2: pg.mouse.move(*g2); pg.mouse.down(); pg.mouse.move(g2[0], g2[1] - 40, steps=6); pg.wait_for_timeout(700); mid = state(pg)[5]; pg.mouse.up(); settle(pg, 1500)
    s = state(pg)[5]; check("grabbed again while sliding back: follows the pointer, then seats", g2 is not None and mid["lift"] > 3 and s["lift"] == 0 and s["slot"] == 5, f"held at {mid['lift'] if g2 else None} mm, end {s['lift']}")

    # 13. lid rules
    g = grab_point(pg, 5); drag(pg, g, [(0, -60)], release=False); pg.evaluate("document.getElementById('lid').click()"); pg.wait_for_timeout(200)
    check("lid cannot be put on while a CPU is lifted", pg.evaluate("lidOn") is False and "not seated" in pg.inner_text("#msg"), pg.inner_text("#msg")); pg.mouse.up(); settle(pg)
    pg.click("#lid"); settle(pg, 1300); check("with all CPUs seated the lid goes on", pg.evaluate("lidOn") is True and abs(pg.evaluate("lidMesh.position.x")) < 0.5, "")
    check("no script errors during the tests", not errors, "; ".join(errors[:3]))
    b.close()
n_fail = sum(1 for _, ok, _ in results if not ok); print(f"\n{len(results) - n_fail} of {len(results)} checks passed"); sys.exit(1 if n_fail else 0)
