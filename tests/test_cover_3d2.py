"""Task 0057 – gap tests, 3D (part 2): AR fine-tuning ("◀ A" and the across-the-room shift – with the pretend AR phone of
fixtures/fake-xr.js; the test browser has no real AR), the speed check's "Try the other qualities too" and the sun bar's
"Location" button. PC light + phone dark, made-up example house.

    python3 tests/test_cover_3d2.py
"""
import sys, math
from common import *

# covers: #ar-along-m, #ar-across-m, #speed-all, #sun-place

FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'fake-xr.js')
SELROOM = "(n) => { const a = window.__hp.app; const r = a.shownVersion().plan.rooms.find(r => r.name === n && r.storey === a.view.storeyId); a.select({ type: 'room', id: r.id, storey: r.storey }); }"
AR = "() => { const A = window.__hp.app._ar; return A ? { taps: A.taps.length, fit: A.fit, cur: A.cur, hit: !!A.hit, nudge: Object.assign({}, A.nudge) } : null; }"
PLACE = "(q) => { const A = window.__hp.app._ar; return window.__hp.arPlace(A.cur, q); }"


def press(pg, phone, sel):
    loc = pg.locator(sel).first
    loc.scroll_into_view_if_needed()
    if phone and not loc.evaluate("e => { const r = e.getBoundingClientRect(); return r.top >= 0 && r.bottom <= window.innerHeight && r.width > 0; }"):
        loc.evaluate("e => e.click()")   # (the inspector's sheet is folded below the screen edge: the button's own click)
    else:
        (loc.tap if phone else loc.click)()
    pg.wait_for_timeout(450)


def hit(pg, w):
    pg.evaluate("(h) => { window.__fakeXR.hitAt = h; }", w); pg.wait_for_timeout(300)


def ar(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme, init=[FX])
    open_example(pg)
    pg.evaluate(SELROOM, 'Woonkamer'); pg.wait_for_timeout(800)
    press(pg, phone, '#btn-viewopts')
    press(pg, phone, '#mi-ar')
    pg.wait_for_timeout(1000)
    press(pg, phone, '.scrim:last-child .dialog button:has-text("Start AR")')
    pg.wait_for_timeout(4000)
    pa, pb = pg.evaluate("() => { const A = window.__hp.app._ar; return [A.cs.pts[A.cs.a], A.cs.pts[A.cs.b]]; }")
    rot = math.radians(30); co, si = math.cos(rot), math.sin(rot)
    W = lambda q: {'x': co * q[0] - si * q[1] + 2.0, 'y': -1.4, 'z': si * q[0] + co * q[1] - 5.0}
    hit(pg, W(pa)); press(pg, phone, '#ar-place')
    hit(pg, W(pb)); press(pg, phone, '#ar-place')
    pg.wait_for_timeout(1000)
    check(f'{tag}: the plan is laid over the (pretend) room', (pg.evaluate(AR) or {}).get('fit') is not None, pg.evaluate(AR))
    mid = [(pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2]

    def moved(btn):
        m0 = pg.evaluate(PLACE, mid)
        press(pg, phone, btn)
        m1 = pg.evaluate(PLACE, mid)
        return math.hypot(m1['x'] - m0['x'], m1['z'] - m0['z']), (m1['x'] - m0['x'], m1['z'] - m0['z'])

    # "◀ A": 1 cm towards corner A; "B ▶" takes it back
    d_m, v_m = moved('#ar-along-m')
    d_p, v_p = moved('#ar-along-p')
    check(f'{tag}: “◀ A” shifts the plan 1 cm, and “B ▶” the same way back', near(d_m, 0.01, 0.0006) and near(d_p, 0.01, 0.0006) and v_m[0] * v_p[0] + v_m[1] * v_p[1] < 0, (d_m, d_p, v_m, v_p))
    # towards A really is towards A: the plan's A corner lies where the dots were tapped, the shift goes along A→B backwards
    ab = (W(pb)['x'] - W(pa)['x'], W(pb)['z'] - W(pa)['z'])
    check(f'{tag}: … “◀ A” moves it against the A→B direction', v_m[0] * ab[0] + v_m[1] * ab[1] != 0 and abs(v_m[0] * ab[1] - v_m[1] * ab[0]) < 0.0015 * math.hypot(*ab), (v_m, ab))
    # across: 1 cm at a right angle to A–B, and back
    d_a, v_a = moved('#ar-across-m')
    d_b, v_b = moved('#ar-across-p')
    check(f'{tag}: the across-the-room “▲” shifts it 1 cm at a right angle to A–B, and “▼” back', near(d_a, 0.01, 0.0006) and near(d_b, 0.01, 0.0006) and abs(v_a[0] * ab[0] + v_a[1] * ab[1]) < 0.0015 * math.hypot(*ab) and v_a[0] * v_b[0] + v_a[1] * v_b[1] < 0, (d_a, d_b, v_a, v_b))
    n = pg.evaluate(AR)['nudge']
    check(f'{tag}: … and after the pairs the plan is where it was', near(n['along'], 0, 1e-9) and near(n['across'], 0, 1e-9), n)
    check(f'{tag}: AR – no page errors', not pg.errors, pg.errors)
    b.close()


def other(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    # ── the speed check: "Try the other qualities too" ──
    pg.evaluate("() => { window.__hp.app.settingsSheet(); }"); pg.wait_for_timeout(800)
    press(pg, phone, '#set-speed')
    pg.wait_for_selector('#speed-use', timeout=240000)
    n0 = pg.locator('#speed-table .speed-row').count()
    check(f'{tag}: the speed check measured the current quality first', n0 == 1, n0)
    if pg.locator('#speed-all').count():
        press(pg, phone, '#speed-all')
        pg.wait_for_function("() => document.querySelectorAll('#speed-table .speed-row').length >= 2 && !!document.querySelector('#speed-use')", timeout=480000)
        n1 = pg.locator('#speed-table .speed-row').count()
        check(f'{tag}: “Try the other qualities too” measures the others as well', n1 > n0, (n0, n1))
        check(f'{tag}: … and gives the verdict for this device', pg.locator('.speed-verdict').count() == 1 and pg.locator('#speed-all').count() == 0, pg.inner_text('#speed-body')[:200])
    else:
        check(f'{tag}: “Try the other qualities too” is offered after the first measurement', False)
    press(pg, phone, '.scrim:last-child .dialog button:has-text("Keep"), #speed-use')
    pg.wait_for_timeout(800)
    # ── the sun bar's "Location" ──
    pg.evaluate("() => { const a = window.__hp.app; a.setDisplay('plan'); a.settings.sunDay = 172; a.settings.sunTime = 12 * 60; a.setScope('house'); }"); pg.wait_for_timeout(3000)
    press(pg, phone, '#btn-viewopts')
    press(pg, phone, '.menu button:has-text("Sun")')
    pg.wait_for_timeout(2500)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    check(f'{tag}: the sun bar shows with its Location button', pg.locator('#sun-place').count() == 1)
    press(pg, phone, '#sun-place')
    pg.wait_for_selector('#place-sec', timeout=60000)
    title = pg.evaluate("() => { const d = document.querySelectorAll('#sheet-root .scrim .dialog'); return d.length ? d[d.length - 1].getAttribute('aria-label') || '' : null; }")
    check(f'{tag}: Location opens “Place of the house”', title and 'Place of the house' in title, title)
    pg.fill('#f-lat', '51.5'); pg.keyboard.press('Enter'); pg.wait_for_timeout(500)
    pg.fill('#f-lon', '4.2'); pg.keyboard.press('Enter'); pg.wait_for_timeout(500)
    pl = pg.evaluate("() => window.__hp.app.placeNow()")
    check(f'{tag}: … the place can be set (51.5, 4.2)', near(pl['lat'], 51.5, 1e-6) and near(pl['lon'], 4.2, 1e-6), pl)
    check(f'{tag}: … and it fits the screen', pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1"))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
    check(f'{tag}: … and closes again', pg.evaluate("() => document.querySelectorAll('#sheet-root .scrim').length") == 0)
    check(f'{tag}: no page errors', not pg.errors, pg.errors)
    b.close()


with sync_playwright() as p:
    ar(p, False, 'light')
    ar(p, True, 'dark')
    other(p, False, 'light')
    other(p, True, 'dark')
sys.exit(summary())
