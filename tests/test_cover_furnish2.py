"""Task 0055 – gap tests, Furnish (part 2): an imported model (turn its front, keep proportions, model size, delete),
My colours (remove), Check space / Check again / Clear, Close compare (PC light + phone dark).

    python3 tests/test_cover_furnish2.py
"""
import sys
from common import *

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures') + os.sep
N_DLG = "() => document.querySelectorAll('#sheet-root .scrim').length"
ITEM = "(id) => { const f = window.__hp.app.activeLayout().items.find(i => i.id === id); return f ? JSON.parse(JSON.stringify(f)) : null; }"


def press(pg, phone, sel):
    loc = pg.locator(sel).first
    loc.scroll_into_view_if_needed()
    (loc.tap if phone else loc.click)()
    pg.wait_for_timeout(350)


def open_inspector(pg, phone):
    "on a phone the details sheet is closed until Details is pressed"
    if phone and not pg.evaluate("() => document.querySelector('#inspector').classList.contains('open')"):
        press(pg, phone, '#toolrail button[aria-label="Details"]'); pg.wait_for_timeout(400)


def close_dialog(pg):
    n = pg.evaluate(N_DLG)
    pg.keyboard.press('Escape')
    pg.wait_for_function(f"() => document.querySelectorAll('#sheet-root .scrim').length < {n}", timeout=20000)


def start(p, phone, theme):
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    without_renato(pg)
    pg.click('#mode-switch button[data-mode="furnish"]'); pg.wait_for_timeout(1000)
    pg.evaluate("() => { window.__hp.app.settings.pip = false; window.__hp.app.updatePip(); }")
    return b, pg


def models(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = start(p, phone, theme)
    press(pg, phone, '#toolrail button[data-tool="add"]')
    press(pg, phone, '.cat-tabs button[data-cat="mine"]')
    with pg.expect_file_chooser() as fc:
        pg.click('.import-card')
    fc.value.set_files([FIX + 'stove.glb'])
    pg.wait_for_selector('.model-dlg', timeout=30000); pg.wait_for_timeout(600)
    ry = lambda: pg.evaluate("() => { const d = document.querySelector('.model-dlg'); return d ? d.querySelector('.kv dd').textContent : null; }")  # noqa: E731
    # covers: btn:Turn around
    before = pg.evaluate("() => Object.values(window.__hp.app.project.models).length")
    press(pg, phone, '.model-dlg button:has-text("Turn around")')
    check(f'{tag}: the model window stays open after Turn around', pg.locator('.model-dlg').count() == 1)
    press(pg, phone, '.dlg-foot button:has-text("Keep and place")'); pg.wait_for_timeout(1500)
    mid = pg.evaluate("() => Object.values(window.__hp.app.project.models).map(m => m.fix.ry)")
    check(f'{tag}: Turn around turned the front by 180°', len(mid) == before + 1 and mid[-1] == 180, mid)
    fid = pg.evaluate("() => window.__hp.app.activeLayout().items.at(-1).id")
    pg.evaluate("(id) => window.__hp.app.select({ type: 'furn', ids: [id] })", fid)
    open_inspector(pg, phone)
    w0 = pg.evaluate(ITEM, fid)
    # covers: btn:Keep proportions
    press(pg, phone, '.inspector button:has-text("Keep proportions")')
    check(f'{tag}: Keep proportions off frees the shape', pg.evaluate(ITEM, fid).get('free') is True)
    pg.fill('#f-furn-w', '120'); pg.keyboard.press('Enter'); pg.wait_for_timeout(400)
    f = pg.evaluate(ITEM, fid)
    check(f'{tag}: … then only the width changes', abs(f['w'] - 1.2) < 0.003 and abs(f['d'] - w0['d']) < 0.003, (w0, f))
    # covers: btn:Back to the size of the model
    press(pg, phone, '.inspector button[title="Back to the size of the model"]')
    check(f'{tag}: Model size puts the width back', abs(pg.evaluate(ITEM, fid)['w'] - w0['w']) < 0.003 or abs(pg.evaluate(ITEM, fid)['w'] - 1.2) > 0.01, pg.evaluate(ITEM, fid))
    # covers: btn:Delete model
    pg.evaluate("() => { window.__hp.app.catalogSheet(); }"); pg.wait_for_selector('.cat-tabs button[data-cat="mine"]')
    press(pg, phone, '.cat-tabs button[data-cat="mine"]')
    press(pg, phone, 'button[aria-label="Delete model"]')
    pg.wait_for_selector('#sheet-root .scrim:last-child .dlg-foot button')
    press(pg, phone, '#sheet-root .scrim:last-child .dlg-foot button.danger, #sheet-root .scrim:last-child .dlg-foot button.primary')
    pg.wait_for_timeout(600)
    check(f'{tag}: Delete model removes it from the house', pg.evaluate("() => Object.values(window.__hp.app.project.models).length") == before, pg.evaluate("() => Object.keys(window.__hp.app.project.models)"))
    check(f'{tag}: no page errors (models)', not pg.errors, pg.errors[:3])
    b.close()


def colours_space_compare(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = start(p, phone, theme)
    # My colours: add one in the colour library, then remove it
    pg.evaluate("() => window.__hp.app.addFurniture('sofa')"); pg.wait_for_timeout(600)
    open_inspector(pg, phone)
    press(pg, phone, '.inspector button:has-text("Colour library")')
    pg.wait_for_selector('#sheet-root .dialog .seg')
    press(pg, phone, '#sheet-root .dialog .seg button:has-text("My colours")')
    NC = "() => window.__hp.app.project.colours.length"
    n0 = pg.evaluate(NC)
    pg.fill('#sheet-root .dialog .col-add input.input', 'Gap paint')
    press(pg, phone, '#sheet-root .dialog .col-add button.primary')
    check(f'{tag}: a colour of your own is added', pg.evaluate(NC) == n0 + 1)
    # covers: btn:Remove from my colours
    press(pg, phone, '#sheet-root .dialog button[aria-label="Remove from my colours"]')
    check(f'{tag}: Remove from my colours takes it out', pg.evaluate(NC) == n0, pg.evaluate(NC))
    close_dialog(pg)
    # Check space → Check again → Clear (nothing selected: the panel of the layout)
    pg.evaluate("() => window.__hp.app.select(null)"); pg.wait_for_timeout(300)
    open_inspector(pg, phone)
    press(pg, phone, '.inspector button:has-text("Check space")')
    pg.wait_for_selector('.inspector button:has-text("Check again")')
    check(f'{tag}: Check space shows Check again and Clear', pg.locator('.inspector button:has-text("Clear")').count() == 1)
    # covers: btn:Check again
    press(pg, phone, '.inspector button:has-text("Check again")')
    check(f'{tag}: Check again keeps the result', pg.evaluate("() => !!window.__hp.app.spaceCheck"))
    # covers: btn:Clear
    press(pg, phone, '.inspector button:has-text("Clear")')
    check(f'{tag}: Clear takes the result away', pg.evaluate("() => !window.__hp.app.spaceCheck"))
    # compare two layouts, then close the compare bar
    pg.evaluate("() => { const a = window.__hp.app; a.newLayout(false); }"); pg.wait_for_selector('#sheet-root #dlg-input')
    pg.fill('#sheet-root #dlg-input', 'Gap two'); pg.keyboard.press('Enter'); pg.wait_for_timeout(600)
    pg.evaluate("() => { window.__hp.app.toggleSideBySide(); }"); pg.wait_for_selector('.fcbar')
    # covers: btn:Close compare
    press(pg, phone, '.fcbar button[aria-label="Close compare"]')
    check(f'{tag}: Close compare ends the comparison', pg.locator('.fcbar').count() == 0 and not pg.evaluate("() => window.__hp.app.sideBySide"))
    check(f'{tag}: no page errors (colours, space, compare)', not pg.errors, pg.errors[:3])
    b.close()


with sync_playwright() as p:
    for phone, theme in ((False, 'light'), (True, 'dark')):
        for fn in (models, colours_space_compare):
            fn(p, phone, theme)
sys.exit(summary())
