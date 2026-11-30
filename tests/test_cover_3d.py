"""Task 0057 – gap tests, 3D: walking – the route buttons (Add a stop here, Play from here, Previous stop, Again, Earlier,
Later, Remove stop, New route, Delete route, Play and record as a video), the walking paths (Make / Delete all, Draw paths,
Start a new line, Connect to a point, Delete point) and Stop walking. PC light + phone dark, made-up example house.

    python3 tests/test_cover_3d.py
"""
import sys
from common import *

# covers: #btn-add-stop, btn:Play from here, btn:Previous stop, btn:Again, btn:Earlier, btn:Later, btn:Remove stop
# covers: btn:New route, btn:Delete route, btn:Play and record as a video, btn:Draw paths, btn:Start a new line
# covers: btn:Connect to a point, btn:Delete point, btn:Delete all paths, btn:Stop walking (Esc)

PUT = """([x, y, yaw]) => { const w = window.__hp.app.walker; w.x = x; w.y = y; w.yaw = yaw; w.feet = w.groundAt(x, y, w.feet + 1) ?? w.feet; w.updateCamera(); }"""
ROUTES = "() => (window.__hp.app.project.walk.routes || []).map(r => ({ id: r.id, n: r.stops.length, texts: r.stops.map(s => s.text) }))"
TOUR = "() => { const T = window.__hp.app.walker && window.__hp.app.walker.tour; return T && { i: T.i, phase: T.phase, playing: T.playing }; }"
WALKP = "() => { const w = window.__hp.app.project.walk; return [w.nodes.length, w.edges.length]; }"


def press(pg, phone, sel):
    for attempt in range(4):   # (the tour card is drawn again at every stop: a button can be replaced under the pointer)
        try:
            loc = pg.locator(sel).first
            loc.scroll_into_view_if_needed()
            if phone and not loc.evaluate("e => { const r = e.getBoundingClientRect(); return r.top >= 0 && r.bottom <= window.innerHeight && r.width > 0; }"):
                loc.evaluate("e => e.click()")   # (the inspector's sheet is folded below the screen edge: the button's own click)
            else:
                (loc.tap if phone else loc.click)()
            break
        except Exception as e:
            if attempt == 3 or 'not attached' not in str(e) and 'detached' not in str(e):
                raise
            pg.wait_for_timeout(300)
    pg.wait_for_timeout(450)


def add_stop(pg, phone, x, y, yaw, text):
    pg.evaluate(PUT, [x, y, yaw]); pg.wait_for_timeout(300)
    press(pg, phone, '#btn-add-stop')
    pg.wait_for_selector('#dlg-input')
    pg.fill('#dlg-input', text)
    press(pg, phone, '.dialog .btn.primary')
    pg.wait_for_timeout(400)


def to_end(pg):
    pg.evaluate("() => { const w = window.__hp.app.walker; for (let i = 0; i < 8000; i++) { const T = w.tour; if (!T || T.phase === 'end') break; w.tick(0.05); } }")
    pg.wait_for_timeout(300)


def run(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    # (fast quality: the software-drawn test browser records a video of the whole house far too slowly otherwise)
    pg.evaluate("() => window.__hp.Settings.set('quality', 'fast')")
    open_example(pg)
    pg.evaluate("() => { const a = window.__hp.app; a.setMode && a.setMode('view'); }"); pg.wait_for_timeout(500)
    pg.evaluate("() => window.__hp.app.startWalk({ mode: 'free' })"); pg.wait_for_timeout(3000)
    check(f'{tag}: walking', pg.evaluate("() => !!window.__hp.app.walker"))

    # ── Add a stop here (the button of the walking panel) ──
    add_stop(pg, phone, 3.0, 10.5, 0.0, 'Living room')
    add_stop(pg, phone, 11.0, 9.0, 1.57, 'Kitchen')
    add_stop(pg, phone, 12.4, 3.5, 3.14, 'Study')
    R = pg.evaluate(ROUTES)
    check(f'{tag}: “Add a stop here” – one route with three stops and their texts', len(R) == 1 and R[0]['texts'] == ['Living room', 'Kitchen', 'Study'], R)
    rid = R[0]['id']

    # ── Earlier / Later / Remove stop ──
    ROW = '.route-stops .stop-row'
    check(f'{tag}: the route’s stops are listed to edit', pg.locator(ROW).count() == 3)
    press(pg, phone, f'{ROW} >> nth=1 >> button[aria-label="Earlier"]')
    check(f'{tag}: Earlier: Kitchen moves before Living room', pg.evaluate(ROUTES)[0]['texts'] == ['Kitchen', 'Living room', 'Study'], pg.evaluate(ROUTES))
    press(pg, phone, f'{ROW} >> nth=0 >> button[aria-label="Later"]')
    check(f'{tag}: Later: and back again', pg.evaluate(ROUTES)[0]['texts'] == ['Living room', 'Kitchen', 'Study'], pg.evaluate(ROUTES))
    press(pg, phone, f'{ROW} >> nth=2 >> button[aria-label="Remove stop"]')
    check(f'{tag}: Remove stop: Study is gone', pg.evaluate(ROUTES)[0]['texts'] == ['Living room', 'Kitchen'], pg.evaluate(ROUTES))
    add_stop(pg, phone, 12.4, 3.5, 3.14, 'Study')   # (the third stop again)

    # ── Play from here, Previous stop, Again ──
    press(pg, phone, f'{ROW} >> nth=1 >> button[aria-label="Play from here"]')
    pg.wait_for_timeout(500)
    T = pg.evaluate(TOUR)
    check(f'{tag}: Play from here starts the tour at the second stop', T and T['i'] == 1, T)
    check(f'{tag}: the tour card is on the screen', pg.locator('.tour-card').count() == 1)
    press(pg, phone, '.tour-card button[aria-label="Previous stop"]')
    T = pg.evaluate(TOUR)
    check(f'{tag}: Previous stop: back at the first stop', T and T['i'] == 0, T)
    to_end(pg)
    check(f'{tag}: the tour ends and the card offers “Again”', (pg.evaluate(TOUR) or {}).get('phase') == 'end' and pg.locator('.tour-card button:has-text("Again")').count() == 1, pg.evaluate(TOUR))
    press(pg, phone, '.tour-card button:has-text("Again")')
    T = pg.evaluate(TOUR)
    check(f'{tag}: Again: the route starts over at stop 1', T and T['i'] == 0 and T['phase'] != 'end', T)
    press(pg, phone, '.tour-card button[aria-label="Stop the route"]')
    check(f'{tag}: the route is stopped', pg.evaluate(TOUR) is None)

    # ── Play and record as a video ──
    if pg.evaluate("() => window.__hp.app.canRecord()"):
        press(pg, phone, 'button[aria-label="Play and record as a video"]')
        pg.wait_for_timeout(800)
        rec = pg.evaluate("() => !!window.__hp.app.recorder")
        check(f'{tag}: Play and record as a video: the tour plays and a recording runs', rec and pg.evaluate(TOUR) is not None, (rec, pg.evaluate(TOUR)))
        if not phone:   # (the whole house in software: minutes – once, on the PC pass; the phone pass stops it)
            pg.evaluate(GPU_SYNC)
            try: pg.wait_for_function("() => { const r = window.__hp.app.recorder; return !!r && r.chunks.length > 0; }", timeout=120000)
            except Exception: pass
            try:
                with pg.expect_download(timeout=480000) as dl:
                    to_end(pg)
                size = os.path.getsize(dl.value.path())
                check(f'{tag}: … at the end the video is saved as a file', size > 1000 and dl.value.suggested_filename.split('.')[-1] in ('webm', 'mp4'), (dl.value.suggested_filename, size))
            except Exception as e:
                check(f'{tag}: … at the end the video is saved as a file', False, str(e)[:200])
        else:
            pg.evaluate("() => { const a = window.__hp.app; a.recorder && a.recorder.stop().catch(() => {}); a.recorder = null; }")
        pg.evaluate("() => { const a = window.__hp.app; a.stopTour(); }")
        pg.wait_for_timeout(500)
    else:
        check(f'{tag}: this browser cannot record – the button is not offered', pg.locator('button[aria-label="Play and record as a video"]').count() == 0)

    # ── New route, Delete route ──
    press(pg, phone, 'button.btn:has-text("New route")')
    add_stop(pg, phone, 3.0, 10.5, 0.0, 'Second route, stop 1')
    R = pg.evaluate(ROUTES)
    check(f'{tag}: New route: the next stop starts a second route', len(R) == 2 and R[1]['n'] == 1, R)
    press(pg, phone, 'button.btn.danger:has-text("Delete route")')
    R = pg.evaluate(ROUTES)
    check(f'{tag}: Delete route: the second route is gone, the first is kept', len(R) == 1 and R[0]['id'] == rid, R)

    # ── walking paths: made from the rooms, then all deleted ──
    press(pg, phone, '.inspector button:has-text("Make paths from rooms and doors")')
    n, e = pg.evaluate(WALKP)
    check(f'{tag}: paths made from the rooms and doors', n > 3 and e > 3, (n, e))
    press(pg, phone, 'button.btn.danger:has-text("Delete all paths")')
    check(f'{tag}: Delete all paths: nothing is left', pg.evaluate(WALKP) == [0, 0], pg.evaluate(WALKP))

    # ── Draw paths: the Paths tool in 2D ──
    press(pg, phone, 'button.btn:has-text("Draw paths")')
    pg.wait_for_timeout(800)
    check(f'{tag}: Draw paths: walking stops and the Paths tool is on', pg.evaluate("() => !window.__hp.app.walking && window.__hp.app.tool") == 'path', pg.evaluate("() => [!!window.__hp.app.walking, window.__hp.app.tool]"))
    pg.evaluate("() => { const a = window.__hp.app; if (a.view.dim !== '2d') a.setDim('2d'); if (a.view.scope !== 'storey') a.setScope('storey'); }"); pg.wait_for_timeout(900)
    bx = [x for x in pg.evaluate("() => Object.values(" + ROOMS_JS + ")") if x][0]
    cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2

    def tap(x, y):
        sp = to_screen(pg, x, y)
        (pg.touchscreen.tap if phone else pg.mouse.click)(*sp); pg.wait_for_timeout(450)

    tap(cx - 0.8, cy); tap(cx + 0.8, cy)
    check(f'{tag}: the Paths tool: two taps make two points and a line', pg.evaluate(WALKP) == [2, 1], pg.evaluate(WALKP))
    press(pg, phone, 'button.btn:has-text("Start a new line")')
    tap(cx, cy + 0.9)
    check(f'{tag}: Start a new line: the next tap is not joined to the last point', pg.evaluate(WALKP) == [3, 1], pg.evaluate(WALKP))
    press(pg, phone, 'button.btn:has-text("Connect to a point")')
    tap(cx + 0.8, cy)
    check(f'{tag}: Connect to a point: the lone point is joined to the one tapped', pg.evaluate(WALKP) == [3, 2], pg.evaluate(WALKP))
    press(pg, phone, 'button.btn.danger:has-text("Delete point")')
    n, e = pg.evaluate(WALKP)
    check(f'{tag}: Delete point: the selected point (the one tapped last) and both its lines go', n == 2 and e == 0, (n, e))
    pg.evaluate("() => window.__hp.app.setTool('select')")

    # ── Stop walking ──
    pg.evaluate("() => window.__hp.app.startWalk({ mode: 'free' })"); pg.wait_for_timeout(2500)
    press(pg, phone, '.walkbar button[title="Stop walking (Esc)"]')
    check(f'{tag}: Stop walking (Exit) ends the walk', pg.evaluate("() => !window.__hp.app.walking"))
    check(f'{tag}: no page errors', not pg.errors, pg.errors)
    b.close()


ROOMS_JS = "(() => { const a = window.__hp.app, sid = a.view.storeyId; return a.shownVersion().plan.rooms.filter(r => r.storey === sid).slice(0, 1).map(r => { const xs = r.poly.map(p => p[0]), ys = r.poly.map(p => p[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; }); })()"

with sync_playwright() as p:
    run(p, False, 'light')
    run(p, True, 'dark')
sys.exit(summary())
