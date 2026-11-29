"""Task 0074: the Measure tool on the 2D plan (Build, Furnish, View; PC light and phone dark). A test room is drawn
beside the made-up house: walls 100 mm thick round an inside of 3000 × 2400 mm, a door in the right wall, a cupboard
800 × 400 mm against the top wall. Checked from the model in mm: two taps near opposite wall faces give 3000 mm square
across; the inside corner, a door edge and a cupboard corner snap exactly; a slanted measure shows its X / Y parts;
"Free space" by one tap gives the wall-to-wall 3000 and the cupboard-front-to-wall 2000; several measures stay; Keep
saves them with the house (undo / redo), Clear, Remove kept; PDF plans draw kept measures only when asked; on the phone
a held finger shows the magnifier and lifting places the point."""
from common import *

# the test room: inside from (X0 + 0.05, Y0 + 0.05) to (X0 + 3.05, Y0 + 2.45)
SETUP = """() => { const a = window.__hp.app, pl = a.shownVersion().plan, st = a.currentStorey();
  const xs = pl.walls.flatMap(w => [w.a[0], w.b[0]]), ys = pl.walls.flatMap(w => [w.a[1], w.b[1]]);
  const X0 = Math.ceil(Math.max(...xs)) + 6, Y0 = Math.floor(Math.min(...ys));
  const c = [[X0, Y0], [X0 + 3.1, Y0], [X0 + 3.1, Y0 + 2.5], [X0, Y0 + 2.5]];
  for (let i = 0; i < 4; i++) a.addWall(c[i], c[(i + 1) % 4], 0.1, 'interior');
  const right = pl.walls.find(w => w.storey === st.id && Math.abs(w.a[0] - (X0 + 3.1)) < 1e-6 && Math.abs(w.b[0] - (X0 + 3.1)) < 1e-6);
  a.addOpening(right.id, 'door', 0.7, 0.83);
  a.mutate(p => { const l = a.activeLayout(); l.items.push({ id: 'f_m2test', type: 'cabinet', storey: st.id, x: X0 + 1.55, y: Y0 + 0.25, rot: 0, w: 0.8, d: 0.4, h: 0.9, color: '#ffffff', shop: {} }); }, { project: true });
  a.select(null); return [X0, Y0]; }"""
# the 2D view looks at the test room (centred, 110 px a metre)
LOOK = """([X0, Y0]) => { const v = window.__hp.app.panes[0].view, k = v.W < 500 ? 95 : 110; v.cam.s = k; v.cam.tx = v.W / 2 - (X0 + 1.55) * k; v.cam.ty = v.H / 2 + (v.W < 500 ? 70 : 0) - (Y0 + 1.25) * k; v.applyCam(); }"""
LAST = "() => { const L = window.__hp.app.measures2d || []; const m = L[L.length - 1]; return m ? { L: Math.round(Math.hypot(m.b[0] - m.a[0], m.b[1] - m.a[1]) * 10000) / 10, a: m.a, b: m.b, ka: m.ka, kb: m.kb, n: L.length } : null; }"
N = "() => (window.__hp.app.measures2d || []).length"
KEPT = "() => (window.__hp.app.project.measures || []).length"


def tap(pg, phone, x, y):
    sp = to_screen(pg, x, y)
    if phone: pg.touchscreen.tap(sp[0], sp[1])
    else: pg.mouse.click(sp[0], sp[1])
    pg.wait_for_timeout(350)


def bar_click(pg, phone, sel):
    if phone: pg.tap(sel)
    else: pg.click(sel)
    pg.wait_for_timeout(300)


def run(p, phone):
    tag = 'phone' if phone else 'pc'
    b, pg = open_app(p, phone=phone, theme='dark' if phone else 'light')
    open_example(pg)
    if not phone:
        pg.click('#display-toggle button[data-mode="plan"]'); pg.wait_for_timeout(400)
    else:
        pg.evaluate("() => window.__hp.app.setDisplay('plan')"); pg.wait_for_timeout(400)
    pg.click('#dim-toggle button[data-dim="2d"]') if not phone else pg.tap('#dim-toggle button[data-dim="2d"]')
    pg.wait_for_timeout(600)
    X0, Y0 = pg.evaluate(SETUP); pg.wait_for_timeout(500)
    ix0, iy0, ix1, iy1 = X0 + 0.05, Y0 + 0.05, X0 + 3.05, Y0 + 2.45
    pg.evaluate(LOOK, [X0, Y0]); pg.wait_for_timeout(300)

    # ── Build: the Measure tool ──
    pg.evaluate("() => document.querySelector('button[data-tool=\"measure\"]').click()"); pg.wait_for_timeout(400)
    check(f'{tag}: Build – Measure is on and its bar shows Two points / Free space', pg.evaluate("() => window.__hp.app.tool") == 'measure' and pg.locator('#m2-two').count() == 1 and pg.locator('#m2-free').count() == 1)
    pg.evaluate(LOOK, [X0, Y0]); pg.wait_for_timeout(200)
    # wall to wall: two taps near the opposite faces, not level – the second goes square across
    tap(pg, phone, ix0 + 0.04, iy0 + 1.6)
    tap(pg, phone, ix1 - 0.04, iy0 + 1.75)
    m = pg.evaluate(LAST)
    check(f'{tag}: wall face to wall face across the room = 3000 mm (square across)', m and abs(m['L'] - 3000) <= 0.5 and m['ka'] == 'face' and m['kb'] == 'face', m)
    read = pg.evaluate("() => { const e = document.querySelector('#m2-read'); return e ? e.textContent : ''; }")
    check(f'{tag}: the bar reads 3000 mm', '3000 mm' in read, read)
    # the inside corner, then the outside corner across: slanted, so X and Y parts
    tap(pg, phone, ix0 + 0.06, iy0 + 0.05)
    tap(pg, phone, X0 + 3.15 - 0.02, Y0 + 2.55 - 0.02)
    m = pg.evaluate(LAST)
    ok = m and m['ka'] == 'corner' and abs(m['a'][0] - ix0) < 1e-4 and abs(m['a'][1] - iy0) < 1e-4 and m['kb'] == 'corner' and abs(m['b'][0] - (X0 + 3.15)) < 1e-4 and abs(m['b'][1] - (Y0 + 2.55)) < 1e-4
    check(f'{tag}: the inside corner and the outside corner snap exactly', ok, m)
    read = pg.evaluate("() => document.querySelector('#m2-read').textContent")
    check(f'{tag}: a slanted measure shows its X / Y parts (X 3100 · Y 2500)', 'X 3100' in read and 'Y 2500' in read, read)
    check(f'{tag}: … and draws them on the plan', pg.locator('.m2 .m2-parts').count() >= 1)
    # a door edge (inside face of the right wall, door from 0.285 to 1.115 along the wall) and a cupboard corner
    tap(pg, phone, ix1 - 0.03, Y0 + 1.115 + 0.05)
    tap(pg, phone, X0 + 1.95 + 0.05, Y0 + 0.45 + 0.04)
    m = pg.evaluate(LAST)
    check(f'{tag}: a door edge snaps (inside face, end of the door)', m and m['ka'] == 'opening' and abs(m['a'][0] - ix1) < 1e-4 and abs(m['a'][1] - (Y0 + 1.115)) < 1e-4, m)
    check(f'{tag}: a cupboard corner snaps', m and m['kb'] == 'furn' and abs(m['b'][0] - (X0 + 1.95)) < 1e-4 and abs(m['b'][1] - (Y0 + 0.45)) < 1e-4, m)
    check(f'{tag}: several measures stay (3) and are drawn', pg.evaluate(N) == 3 and pg.locator('.m2:not(.m2-kept) .m2-label').count() >= 3, pg.evaluate(N))
    # free space by one tap: wall to wall across, cupboard front to the bottom wall
    bar_click(pg, phone, '#m2-free')
    tap(pg, phone, X0 + 1.55, Y0 + 1.8)
    got = pg.evaluate("() => (window.__hp.app.measures2d || []).filter(m => m.free).map(m => Math.round(Math.hypot(m.b[0] - m.a[0], m.b[1] - m.a[1]) * 1000)).sort((a, b) => a - b)")
    check(f'{tag}: Free space – one tap gives 2000 (cupboard to wall) and 3000 (wall to wall)', got == [2000, 3000], got)
    bar_click(pg, phone, '#m2-two')
    if not phone:
        # Esc drops a first point that waits for its second
        tap(pg, phone, ix0 + 0.5, iy0 + 0.5)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
        check(f'{tag}: Esc drops the waiting first point, the measures stay', pg.evaluate("() => !window.__hp.app.panes[0].view.measure") and pg.evaluate(N) == 5)
        pg.evaluate("() => document.querySelector('button[data-tool=\"measure\"]').getAttribute('aria-pressed') === 'true' || window.__hp.app.setTool('measure')"); pg.wait_for_timeout(200)
    # Keep: saved with the house, undo / redo
    bar_click(pg, phone, '#m2-keep')
    check(f'{tag}: Keep saves the 5 measures with the house and clears the session list', pg.evaluate(KEPT) == 5 and pg.evaluate(N) == 0, (pg.evaluate(KEPT), pg.evaluate(N)))
    saved = pg.evaluate("() => JSON.stringify(window.__hp.app.project.measures[0])")
    mg = pg.evaluate("() => { const H = window.__hp, p = H.app.project, mine = JSON.parse(JSON.stringify(p)); delete mine.measures; return H.mergeChanges(mine, p).filter(c => c.group === H.t('Kept measures') || JSON.stringify(c).includes('Kept measures')).length; }")
    check(f'{tag}: merging another copy offers its kept measures', mg == 5, mg)
    check(f'{tag}: a kept measure is {{id, storey, a, b}} in plan metres', all(k in saved for k in ['"id"', '"storey"', '"a"', '"b"']), saved)
    pg.evaluate("() => window.__hp.app.undo()"); pg.wait_for_timeout(300)
    check(f'{tag}: Undo takes the kept measures away', pg.evaluate(KEPT) == 0)
    pg.evaluate("() => window.__hp.app.redo()"); pg.wait_for_timeout(300)
    check(f'{tag}: Redo brings them back', pg.evaluate(KEPT) == 5)
    pg.evaluate("() => window.__hp.app.setTool('select')"); pg.wait_for_timeout(300)
    pg.evaluate(LOOK, [X0, Y0]); pg.wait_for_timeout(200)
    check(f'{tag}: kept measures stay on the plan with another tool', pg.locator('.m2-kept').count() == 5, pg.locator('.m2-kept').count())

    # ── Furnish: the Measure button and Clear ──
    pg.evaluate("() => window.__hp.app.setMode('furnish')"); pg.wait_for_timeout(800)
    pg.evaluate("() => document.querySelector('.rail-tools button[data-tool=\"measure\"]').click()"); pg.wait_for_timeout(400)
    pg.evaluate(LOOK, [X0, Y0]); pg.wait_for_timeout(200)
    check(f'{tag}: Furnish has Measure, with its bar', pg.evaluate("() => window.__hp.app.tool") == 'measure' and pg.locator('#m2-free').count() == 1)
    tap(pg, phone, ix0 + 0.04, Y0 + 0.23)
    tap(pg, phone, X0 + 1.15 - 0.04, Y0 + 0.25)
    m = pg.evaluate(LAST)
    check(f'{tag}: Furnish – wall face to the cupboard side = 1100 mm', m and abs(m['L'] - 1100) <= 0.5 and m['kb'] == 'furnface', m)
    if phone:
        # the magnifier: hold a finger still, slide, lift
        cdp = pg.context.new_cdp_session(pg)
        s0 = to_screen(pg, ix0 + 0.5, iy0 + 1.0); s1 = to_screen(pg, ix0 + 0.04, iy0 + 1.0)
        tx0 = pg.evaluate("() => window.__hp.app.panes[0].view.cam.tx")
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': s0[0], 'y': s0[1]}]})
        pg.wait_for_timeout(500)
        check(f'{tag}: a held finger shows the magnifier', pg.locator('.m2-loupe').count() == 1)
        for i in range(1, 9):
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': s0[0] + (s1[0] - s0[0]) * i / 8, 'y': s0[1]}]})
            pg.wait_for_timeout(40)
        check(f'{tag}: … it follows the finger and does not pan the plan', pg.locator('.m2-loupe').count() == 1 and abs(pg.evaluate("() => window.__hp.app.panes[0].view.cam.tx") - tx0) < 0.5)
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        pg.wait_for_timeout(400)
        pend = pg.evaluate("() => { const m = window.__hp.app.panes[0].view.measure; return m && m.a; }")
        check(f'{tag}: lifting the finger places the point (snapped to the wall face)', pend and pend['kind'] == 'face' and abs(pend['p'][0] - ix0) < 1e-4, pend)
        check(f'{tag}: the magnifier goes when the finger lifts', pg.locator('.m2-loupe').count() == 0)
        pg.screenshot(path=SHOTS + 'measure2d-phone.png')
    else:
        pg.screenshot(path=SHOTS + 'measure2d-pc.png')
    bar_click(pg, phone, '#m2-clear')
    check(f'{tag}: Clear empties the measures (the kept ones stay)', pg.evaluate(N) == 0 and pg.evaluate(KEPT) == 5)

    # ── View: Measure in 2D ──
    pg.evaluate("() => window.__hp.app.setMode('view')"); pg.wait_for_timeout(800)
    pg.evaluate("() => document.querySelector('.rail-tools button[data-tool=\"measure\"]').click()"); pg.wait_for_timeout(400)
    pg.evaluate(LOOK, [X0, Y0]); pg.wait_for_timeout(200)
    tap(pg, phone, X0 + 1.5, iy1 - 0.03)
    tap(pg, phone, X0 + 1.52, Y0 + 0.45 + 0.03)
    m = pg.evaluate(LAST)
    check(f'{tag}: View – bottom wall face to the cupboard front = 2000 mm', m and abs(m['L'] - 2000) <= 0.5, m)
    # along one wall face (not square across onto itself)
    tap(pg, phone, ix0 + 0.03, Y0 + 1.4)
    tap(pg, phone, ix0 + 0.03, Y0 + 1.8)
    m = pg.evaluate(LAST)
    check(f'{tag}: two taps along the same wall face = 400 mm along it', m and abs(m['L'] - 400) <= 0.5, m)
    bar_click(pg, phone, '#m2-close')
    check(f'{tag}: the close button of the bar goes back to Select', pg.evaluate("() => window.__hp.app.tool") == 'select')
    pg.evaluate("() => window.__hp.app.setTool('measure')"); pg.wait_for_timeout(300)

    # ── PDF plans: kept measures only when asked ──
    if not phone:
        diff = pg.evaluate("""async () => { const a = window.__hp.app, st = a.currentStorey();
          const pic = async on => { const cv = await a.planPicture(st, 120, 80, 200, { measures: on, bbox: { minX: X0 - 1, minY: Y0 - 1, maxX: X0 + 4, maxY: Y0 + 3.5 } }); const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += 765 - d[i] - d[i + 1] - d[i + 2]; return s; };
          const off = await pic(false), on = await pic(true); return [off, on]; }""".replace('X0', str(X0)).replace('Y0', str(Y0)))
        check('pc: PDF plan picture: kept measures drawn only when "Kept measures" is ticked', diff[1] > diff[0], diff)
    # ── Remove kept ──
    bar_click(pg, phone, '#m2-unkeep')
    pg.wait_for_selector('.scrim .dialog'); pg.wait_for_timeout(200)
    bar_click(pg, phone, '.scrim:last-child .dialog .btn.danger')
    check(f'{tag}: Remove kept takes them off the plan and out of the house', pg.evaluate(KEPT) == 0 and 'measures' not in pg.evaluate("() => Object.keys(window.__hp.app.project)"))
    check(f'{tag}: no page errors', not pg.errors, pg.errors)
    b.close()


with sync_playwright() as p:
    run(p, False)
    run(p, True)
