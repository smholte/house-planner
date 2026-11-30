"""Task 0057 – gap tests, Plan & edit: the multi-select bar (Copy, Paste, Mirror, Line up walls, Same height,
Take out of the selection), the furniture edit bar (Copy, Paste, Mirror, Spread), Delete stair and the drawings'
"All plans as PDF…". Each button is pressed by its id or text and what it does is checked. PC light + phone dark.

    python3 tests/test_cover_plan.py
"""
import sys
from common import *

# covers: #ms-copy, #ms-paste, #ms-mirror-y, #ms-lineup, #ms-height, btn:Take out of the selection
# covers: #fe-copy, #fe-paste, #fe-mirror-y, #fe-spread-x, btn:Delete stair, #draw-pdfset

A = "() => window.__hp.app"
WALLS = "() => window.__hp.app.shownVersion().plan.walls.filter(w => w.storey === window.__hp.app.currentStorey().id).map(w => ({ id: w.id, a: w.a, b: w.b }))"
WALL = "(id) => { const w = window.__hp.app.shownVersion().plan.walls.find(w => w.id === id); return w && { a: w.a, b: w.b }; }"


def press(pg, phone, sel):
    loc = pg.locator(sel).first
    loc.scroll_into_view_if_needed()
    # (a touch tap on the furniture bar's buttons is lost on the phone page while its sheet settles – measured: the
    # click on the same button works; the other bars take the tap)
    (loc.tap if phone and not sel.startswith('#fe-') else loc.click)()
    pg.wait_for_timeout(450)


def select(pg, items):
    pg.evaluate("(items) => window.__hp.app.select({ type: 'multi', items })", items)
    pg.wait_for_timeout(450)


def run(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    pg.click('#btn-new') if not phone else pg.tap('#btn-new')
    pg.wait_for_timeout(400)
    pg.click('.dialog .btn.primary') if not phone else pg.tap('.dialog .btn.primary')
    pg.wait_for_timeout(1500)
    # a house drawn by hand: a box, two parallel inner walls (1.5 m and 2.0 m from the front), two sockets
    pg.evaluate("""() => { const a = window.__hp.app; const P = [[0,0],[6,0],[6,4],[0,4]];
      for (let i = 0; i < 4; i++) a.addWall(P[i], P[(i+1)%4], 0.2, 'exterior');
      a.addWall([0.5, 1.5], [2.5, 1.5], 0.1, 'interior'); a.addWall([3.0, 2.0], [5.0, 2.0], 0.1, 'interior'); }""")
    pg.wait_for_timeout(500)
    ws = pg.evaluate(WALLS)
    inner = [w for w in ws if abs(w['a'][1] - w['b'][1]) < 1e-6 and 1.4 < w['a'][1] < 2.1]
    check(f'{tag}: set-up – two parallel inner walls', len(inner) == 2, ws)
    w1, w2 = inner[0]['id'], inner[1]['id']
    y1 = inner[0]['a'][1]

    # ── Take out of the selection ──
    side = [w for w in ws if w['id'] not in (w1, w2)][0]['id']
    select(pg, [{'type': 'wall', 'id': i} for i in (w1, w2, side)])
    n0 = pg.evaluate("() => window.__hp.app.selection.items.length")
    press(pg, phone, '[aria-label="Take out of the selection"]')
    sel = pg.evaluate("() => window.__hp.app.selection")
    check(f'{tag}: “Take out of the selection” drops the first thing', n0 == 3 and sel['type'] == 'multi' and len(sel['items']) == 2 and sel['items'][0]['id'] != w1, sel)

    # ── Copy + Paste ──
    select(pg, [{'type': 'wall', 'id': i} for i in (w1, w2)])
    check(f'{tag}: Paste is greyed out before anything is copied', pg.evaluate("() => document.querySelector('#ms-paste').disabled"))
    press(pg, phone, '#ms-copy')
    check(f'{tag}: Copy: two walls on the clipboard', pg.evaluate("() => { const c = window.__hp.app.clip; return !!c && c.kind === 'build' && c.walls.length === 2; }"))
    n_before = len(pg.evaluate(WALLS))
    press(pg, phone, '#ms-paste')
    n_after = len(pg.evaluate(WALLS))
    sel = pg.evaluate("() => window.__hp.app.selection")
    check(f'{tag}: Paste: two new walls, selected', n_after == n_before + 2 and sel['type'] == 'multi' and len(sel['items']) == 2 and not any(i['id'] in (w1, w2) for i in sel['items']), (n_before, n_after, sel))
    pasted = sel['items']
    # delete the pasted copies again (Delete all) so they do not disturb the next checks
    press(pg, phone, '#ms-delete')
    check(f'{tag}: … and Delete all takes the copies away', len(pg.evaluate(WALLS)) == n_before)

    # ── Mirror ↕ ──
    select(pg, [{'type': 'wall', 'id': i} for i in (w1, w2)])
    y_a = [pg.evaluate(WALL, i)['a'][1] for i in (w1, w2)]
    press(pg, phone, '#ms-mirror-y')
    y_b = [pg.evaluate(WALL, i)['a'][1] for i in (w1, w2)]
    c = (min(y_a) + max(y_a)) / 2
    check(f'{tag}: Mirror ↕: the two walls swap front and back about their middle', near(y_b[0], 2 * c - y_a[0], 0.002) and near(y_b[1], 2 * c - y_a[1], 0.002) and abs(y_b[0] - y_a[0]) > 0.4, (y_a, y_b))
    press(pg, phone, '#ms-mirror-y')   # and back
    y_c = [pg.evaluate(WALL, i)['a'][1] for i in (w1, w2)]
    check(f'{tag}: … mirrored twice they are where they were', near(y_c[0], y_a[0], 0.002) and near(y_c[1], y_a[1], 0.002), y_c)

    # ── Line up walls: the second wall moves onto the line of the first ──
    select(pg, [{'type': 'wall', 'id': i} for i in (w1, w2)])
    check(f'{tag}: “Line up walls” is offered for two parallel walls', pg.locator('#ms-lineup').count() == 1)
    press(pg, phone, '#ms-lineup')
    wa, wb = pg.evaluate(WALL, w1), pg.evaluate(WALL, w2)
    check(f'{tag}: Line up walls: both on the line of the first', near(wa['a'][1], y1, 0.002) and near(wb['a'][1], y1, 0.002) and near(wb['b'][1], y1, 0.002), (wa, wb))

    # ── Same height (two sockets at 0.3 m and 0.9 m) ──
    pg.evaluate("""() => { const a = window.__hp.app, st = a.currentStorey().id;
      a.mutate(plan => { (plan.points = plan.points || []).push(
        { id: 'pt_t1', storey: st, kind: 'socket', sub: '', n: 1, x: 1.0, y: 0.1, h: 0.3, wall: true, rot: 0 },
        { id: 'pt_t2', storey: st, kind: 'socket', sub: '', n: 1, x: 2.0, y: 0.1, h: 0.9, wall: true, rot: 0 }); }); }""")
    pg.wait_for_timeout(300)
    select(pg, [{'type': 'point', 'id': 'pt_t1'}, {'type': 'point', 'id': 'pt_t2'}])
    press(pg, phone, '#ms-height')
    hs = pg.evaluate("() => window.__hp.app.shownVersion().plan.points.filter(x => x.id.startsWith('pt_t')).map(x => x.h)")
    check(f'{tag}: Same height: both sockets at the height of the first (0.3 m)', len(hs) == 2 and near(hs[0], 0.3, 0.001) and near(hs[1], 0.3, 0.001), hs)

    # ── Delete stair (placed with the stair tool) ──
    pg.evaluate("() => window.__hp.app.select(null)")
    press(pg, phone, '#toolrail button[data-tool="stair"]')
    pg.mouse.click(*to_screen(pg, 1.0, 3.45)) if not phone else pg.touchscreen.tap(*to_screen(pg, 1.0, 3.45))
    pg.wait_for_timeout(400)
    pg.mouse.click(*to_screen(pg, 3.0, 3.45)) if not phone else pg.touchscreen.tap(*to_screen(pg, 3.0, 3.45))
    pg.wait_for_timeout(800)
    ns = pg.evaluate("() => (window.__hp.app.shownVersion().plan.stairs || []).length")
    sel = pg.evaluate("() => window.__hp.app.selection")
    check(f'{tag}: a stair was drawn and selected', ns == 1 and sel and sel['type'] == 'stair', (ns, sel))
    if ns == 1 and sel and sel['type'] == 'stair':
        press(pg, phone, 'button:has-text("Delete stair")')
        check(f'{tag}: Delete stair: the stair is gone', pg.evaluate("() => (window.__hp.app.shownVersion().plan.stairs || []).length") == 0)
    pg.evaluate("() => window.__hp.app.setTool && window.__hp.app.setTool('select')")

    # ── furniture: Copy, Paste, Mirror ↕, Spread left to right ──
    pg.evaluate("() => window.__hp.app.select(null)")
    press(pg, phone, '#mode-switch button[data-mode="furnish"]')
    pg.wait_for_timeout(600)
    ids = pg.evaluate("""() => { const a = window.__hp.app; const st = a.currentStorey().id;
      const made = [['armchair', 1.0, 3.0, 0], ['armchair', 2.0, 3.4, 0], ['armchair', 4.5, 3.1, 0]].map(([type, x, y, rot]) => ({ id: 'f_c' + Math.random().toString(36).slice(2, 7), type, x, y, rot, w: 0.8, d: 0.8, storey: st }));
      a.furnMutate(l => { l.items.push(...made); }); a.select({ type: 'furn', ids: made.map(f => f.id) }); return made.map(f => f.id); }""")
    pg.wait_for_timeout(600)
    F = "(ids) => window.__hp.app.activeLayout().items.filter(f => ids.includes(f.id)).map(f => ({ id: f.id, x: f.x, y: f.y, rot: f.rot, flip: !!f.flip }))"
    check(f'{tag}: set-up – three pieces selected, the furniture bar is there', len(ids) == 3 and pg.locator('#fe-copy').count() == 1)
    press(pg, phone, '#fe-copy')
    check(f'{tag}: furniture Copy: three pieces on the clipboard', pg.evaluate("() => { const c = window.__hp.app.clip; return !!c && c.kind === 'furn' && c.items.length === 3; }"))
    # (task 0057: the Paste button appears at once – the bar used to be drawn again only by something else)
    check(f'{tag}: furniture Paste shows up right after Copy', pg.locator('#fe-paste').count() == 1)
    n_f = pg.evaluate("() => window.__hp.app.activeLayout().items.length")
    press(pg, phone, '#fe-paste')
    n_f2 = pg.evaluate("() => window.__hp.app.activeLayout().items.length")
    sel = pg.evaluate("() => window.__hp.app.selection")
    check(f'{tag}: furniture Paste: three new pieces, selected', n_f2 == n_f + 3 and sel['type'] == 'furn' and len(sel['ids']) == 3 and not any(i in ids for i in sel['ids']), (n_f, n_f2, sel))
    # mirror the pasted three front ↔ back
    pids = sel['ids']
    f0 = pg.evaluate(F, pids)
    press(pg, phone, '#fe-mirror-y')
    f1 = pg.evaluate(F, pids)
    cy = (min(f['y'] for f in f0) + max(f['y'] for f in f0)) / 2   # (equal sizes: the middle of the boxes is the middle of the centres)
    ok = all(near(a1['y'], 2 * cy - a0['y'], 0.01) and a1['flip'] != a0['flip'] for a0, a1 in zip(f0, f1))
    check(f'{tag}: furniture Mirror ↕: front and back swap, the pieces are drawn mirrored', ok, (f0, f1))
    # spread left to right: the gaps between the three become equal
    BX = "(ids) => window.__hp.app.activeLayout().items.filter(f => ids.includes(f.id)).map(f => window.__hp.furnCorners(f).map(q => q[0])).map(xs => [Math.min(...xs), Math.max(...xs)]).sort((p, q) => p[0] - q[0])"
    press(pg, phone, '#fe-spread-x')
    bx = pg.evaluate(BX, pids)
    g1, g2 = bx[1][0] - bx[0][1], bx[2][0] - bx[1][1]
    check(f'{tag}: Spread left to right: equal gaps between the three', abs(g1 - g2) < 0.01, bx)

    # ── "All plans as PDF…" in the drawings window ──
    press(pg, phone, '#btn-menu')
    pg.wait_for_selector('body > .menu .mi')
    press(pg, phone, 'body > .menu .mi:has-text("Drawings: façades and sections")')
    pg.wait_for_selector('#draw-pdfset', timeout=60000)
    check(f'{tag}: the drawings window has “All plans as PDF…”', pg.locator('#draw-pdfset').count() == 1)
    press(pg, phone, '#draw-pdfset')
    pg.wait_for_selector('#pdf-make', timeout=60000)
    labels = pg.evaluate("() => [...document.querySelectorAll('.pdf-pages label')].map(l => l.textContent)")
    check(f'{tag}: … it opens the PDF window with the pages to choose', len(labels) >= 3 and any('Floor plan' in l for l in labels), labels)
    check(f'{tag}: … and it fits the screen', pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1"))
    n_dlg = pg.evaluate("() => document.querySelectorAll('#sheet-root .scrim').length")
    for _ in range(n_dlg):
        pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
    check(f'{tag}: the windows close again', pg.evaluate("() => document.querySelectorAll('#sheet-root .scrim').length") == 0)
    check(f'{tag}: no page errors', not pg.errors, pg.errors)
    b.close()


with sync_playwright() as p:
    run(p, False, 'light')
    run(p, True, 'dark')
sys.exit(summary())
