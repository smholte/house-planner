"""Task 0057 – gap tests, Site: the garden area's and the plant's name, the water-level slider, "Whole plot" (fit), the
overview's "Plot, levels and water" button, the "Garden tool" buttons and "Remove the plot?" (cancel, remove, undo).
PC light + phone dark, on the made-up example house.

    python3 tests/test_cover_site.py
"""
import sys
from common import *

# covers: #f-garea-name, #f-plant-name, #f-water-range, #g-fit, #g-plot-btn, btn:Garden tool, btn:Remove the plot?

SITE = "() => { const s = window.__hp.app.project.site; return s && { water: s.water && s.water.level, n: s.plot.length }; }"


def press(pg, phone, sel):
    loc = pg.locator(sel).first
    loc.scroll_into_view_if_needed()
    if phone and not loc.evaluate("e => { const r = e.getBoundingClientRect(); return r.top >= 0 && r.bottom <= window.innerHeight && r.width > 0; }"):
        loc.evaluate("e => e.click()")   # (the inspector's sheet is folded below the screen edge: the button's own click)
    else:
        (loc.tap if phone else loc.click)()
    pg.wait_for_timeout(500)


def run(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    pg.evaluate("() => { const a = window.__hp.app; a.setDisplay('plan'); a.select(null); }"); pg.wait_for_timeout(600)

    # ── the overview's "Plot, levels and water" ──
    check(f'{tag}: the example has a plot', pg.evaluate(SITE) is not None)
    press(pg, phone, '#g-plot-btn')
    sel = pg.evaluate("() => window.__hp.app.selection")
    check(f'{tag}: “Plot, levels and water” selects the plot', sel and sel['type'] == 'plot', sel)

    # ── the water-level slider moves the water and the number field with it ──
    check(f'{tag}: the plot panel has the water slider', pg.locator('#f-water-range').count() == 1)
    pg.evaluate("""() => { const r = document.querySelector('#f-water-range'); r.value = '700'; r.dispatchEvent(new Event('input', { bubbles: true })); }""")
    pg.wait_for_timeout(500)
    lvl = pg.evaluate(SITE)['water']
    check(f'{tag}: Water level slider: the water is 700 mm below the floor', near(lvl, -0.7, 0.001), lvl)
    check(f'{tag}: … and the number field follows', pg.input_value('#f-water-level') == '700', pg.input_value('#f-water-level'))

    # ── "Garden tool" in the plot panel switches the tool ──
    press(pg, phone, 'button.btn:has-text("Garden tool")')
    check(f'{tag}: “Garden tool” (plot panel) switches the Garden tool on', pg.evaluate("() => window.__hp.app.tool") == 'garden', pg.evaluate("() => window.__hp.app.tool"))

    # ── "Whole plot": fit the plot in the view ──
    pg.evaluate("() => { const v = window.__hp.app.panes[0].view; v.cam.s = 120; v.applyCam(); }"); pg.wait_for_timeout(300)
    s0 = pg.evaluate("() => window.__hp.app.panes[0].view.cam.s")
    press(pg, phone, '#g-fit')
    s1 = pg.evaluate("() => window.__hp.app.panes[0].view.cam.s")
    check(f'{tag}: Whole plot zooms out until the plot fits', s0 == 120 and s1 < 60, (s0, s1))

    # ── a garden area gets a name ──
    pg.evaluate("() => window.__hp.app.setTool('select')"); pg.wait_for_timeout(300)
    aid = pg.evaluate("() => window.__hp.app.shownVersion().plan.garden.areas[0].id")
    pg.evaluate("(id) => window.__hp.app.select({ type: 'garea', id })", aid); pg.wait_for_timeout(500)
    pg.locator('#f-garea-name').scroll_into_view_if_needed()
    pg.fill('#f-garea-name', 'Sunny terrace'); pg.wait_for_timeout(400)
    nm = pg.evaluate("(id) => window.__hp.app.shownVersion().plan.garden.areas.find(a => a.id === id).name", aid)
    check(f'{tag}: the garden area’s Name field is saved', nm == 'Sunny terrace', nm)

    # ── a plant gets a name ──
    plid = pg.evaluate("() => window.__hp.app.shownVersion().plan.garden.plants[0].id")
    pg.evaluate("(id) => window.__hp.app.select({ type: 'plant', id })", plid); pg.wait_for_timeout(500)
    if pg.locator('#f-plant-name').count() == 0:   # (the type name of a plant in the selection)
        sel = pg.evaluate("() => window.__hp.app.selection"); check(f'{tag}: a plant can be selected', False, sel)
    else:
        pg.locator('#f-plant-name').scroll_into_view_if_needed()
        pg.fill('#f-plant-name', 'Japanese maple'); pg.wait_for_timeout(400)
        nm = pg.evaluate("(id) => window.__hp.app.shownVersion().plan.garden.plants.find(a => a.id === id).name", plid)
        check(f'{tag}: the plant’s Name field is saved', nm == 'Japanese maple', nm)

    # ── Remove the plot: Cancel keeps it, Remove takes it, undo brings it back ──
    pg.evaluate("() => window.__hp.app.select({ type: 'plot', id: 'plot' })"); pg.wait_for_timeout(500)
    press(pg, phone, 'button.btn.danger:has-text("Remove the plot")')
    title = pg.evaluate("() => { const d = document.querySelectorAll('#sheet-root .scrim .dialog'); return d.length ? d[d.length - 1].getAttribute('aria-label') || d[d.length - 1].textContent : null; }")
    check(f'{tag}: “Remove the plot?” asks first', title and 'Remove the plot?' in title, title)
    press(pg, phone, '#sheet-root .scrim:last-child .dialog button:has-text("Cancel")')
    check(f'{tag}: … Cancel keeps the plot', pg.evaluate(SITE) is not None)
    press(pg, phone, 'button.btn.danger:has-text("Remove the plot")')
    press(pg, phone, '#sheet-root .scrim:last-child .dialog button.danger')
    pg.wait_for_timeout(500)
    check(f'{tag}: … Remove takes the plot and the garden away', pg.evaluate(SITE) is None and pg.evaluate("() => !window.__hp.app.shownVersion().plan.garden"))
    pg.keyboard.press('Control+z'); pg.wait_for_timeout(600)
    check(f'{tag}: … and undo brings the plot back', pg.evaluate(SITE) is not None)
    check(f'{tag}: nothing sticks out sideways', pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1"))
    check(f'{tag}: no page errors', not pg.errors, pg.errors)
    b.close()


with sync_playwright() as p:
    run(p, False, 'light')
    run(p, True, 'dark')
sys.exit(summary())
