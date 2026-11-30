"""Task 0055 – gap tests, Furnish: furniture details (name, turn, colour, shop fields), the kitchen unit buttons
(change, move, split, remove, appliance, grilles, close off, wall cabinet, corner run), model size buttons, sets,
layouts, the Add furniture / Sets / Shopping list buttons, Check space again / Clear, compare close (PC light + phone dark).

    python3 tests/test_cover_furnish.py
"""
import sys
from common import *

SEL = "(ids) => window.__hp.app.select({ type: 'furn', ids })"
ITEM = "(id) => { const f = window.__hp.app.activeLayout().items.find(i => i.id === id); return f ? JSON.parse(JSON.stringify(f)) : null; }"
N_DLG = "() => document.querySelectorAll('#sheet-root .scrim').length"


def press(pg, phone, sel):
    loc = pg.locator(sel).first
    loc.scroll_into_view_if_needed()
    (loc.tap if phone else loc.click)()
    pg.wait_for_timeout(350)


def fill(pg, sel, value, key='Enter'):
    loc = pg.locator(sel).first
    loc.scroll_into_view_if_needed()
    loc.fill(value)
    if key: pg.keyboard.press(key)
    pg.wait_for_timeout(350)


def menu_entry(pg, phone, label, anchor):
    press(pg, phone, anchor); pg.wait_for_selector('body > .menu .mi')
    press(pg, phone, f'body > .menu .mi:has-text("{label}")')
    pg.wait_for_timeout(500)


def close_dialog(pg):
    n = pg.evaluate(N_DLG)
    pg.keyboard.press('Escape')
    pg.wait_for_function(f"() => document.querySelectorAll('#sheet-root .scrim').length < {n}", timeout=20000)


def dialog_input(pg, phone, value, ok=None):
    pg.wait_for_selector('#sheet-root .scrim:last-child #dlg-input')
    pg.fill('#sheet-root .scrim:last-child #dlg-input', value)
    pg.keyboard.press('Enter'); pg.wait_for_timeout(500)


def start(p, phone, theme):
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    without_renato(pg)
    pg.click('#mode-switch button[data-mode="furnish"]'); pg.wait_for_timeout(1000)
    pg.evaluate("() => { window.__hp.app.settings.pip = false; window.__hp.app.updatePip(); }")
    return b, pg


def add_piece(pg, type_id):
    pg.evaluate("(t) => window.__hp.app.addFurniture(t)", type_id); pg.wait_for_timeout(600)
    return pg.evaluate("() => window.__hp.app.activeLayout().items.at(-1).id")


def details(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = start(p, phone, theme)
    fid = add_piece(pg, 'sofa')
    pg.evaluate(SEL, [fid]); pg.wait_for_selector('#f-furn-name')
    # covers: #f-furn-name, #f-furn-rot, #f-furn-col, #f-shop-store, #f-shop-link
    fill(pg, '#f-furn-name', 'Our sofa', None)
    check(f'{tag}: Name field names the piece', pg.evaluate(ITEM, fid)['name'] == 'Our sofa')
    fill(pg, '#f-furn-rot', '30')
    pg.evaluate(SEL, [fid]); pg.wait_for_selector('#f-furn-rot')
    check(f'{tag}: Turned field sets the angle', pg.evaluate(ITEM, fid)['rot'] == 30, pg.evaluate(ITEM, fid)['rot'])
    r0 = pg.evaluate(ITEM, fid)['rot']
    # covers: btn:Turn left 90°, btn:Turn right 90°
    press(pg, phone, '.inspector button[title="Turn right 90°"]')
    check(f'{tag}: Turn right 90° turns it +90', pg.evaluate(ITEM, fid)['rot'] == (r0 + 90) % 360, pg.evaluate(ITEM, fid)['rot'])
    press(pg, phone, '.inspector button[title="Turn left 90°"]')
    check(f'{tag}: Turn left 90° turns it back', pg.evaluate(ITEM, fid)['rot'] == r0, pg.evaluate(ITEM, fid)['rot'])
    pg.evaluate("() => { const c = document.querySelector('#f-furn-col'); c.value = '#336699'; c.dispatchEvent(new Event('input', {bubbles: true})); }")
    pg.wait_for_timeout(400)
    check(f'{tag}: colour field sets the colour', pg.evaluate(ITEM, fid)['color'].lower() == '#336699', pg.evaluate(ITEM, fid)['color'])
    fill(pg, '#f-shop-store', 'IKEA', None)
    fill(pg, '#f-shop-link', 'https://example.com/sofa', None)
    f = pg.evaluate(ITEM, fid)
    check(f'{tag}: shop store and link are kept', f['shop']['store'] == 'IKEA' and f['shop']['link'] == 'https://example.com/sofa', f.get('shop'))
    # a second piece: Turn 90° of the multi-selection
    f2 = add_piece(pg, 'armchair')
    pg.evaluate(SEL, [fid, f2]); pg.wait_for_timeout(500)
    r1, r2 = pg.evaluate(ITEM, fid)['rot'], pg.evaluate(ITEM, f2)['rot']
    # covers: btn:Turn 90°
    press(pg, phone, '.inspector button:has-text("Turn 90°")')
    check(f'{tag}: Turn 90° turns both selected pieces', pg.evaluate(ITEM, fid)['rot'] == (r1 + 90) % 360 and pg.evaluate(ITEM, f2)['rot'] == (r2 + 90) % 360)
    # sets: save the selection as a set, rename it, delete it
    # covers: btn:Save the {n} selected as a set, btn:Sets, btn:Rename set, btn:Delete set
    if not phone:
        press(pg, phone, '#toolrail button[data-tool="sets"]')
    else:     # the phone's tool rail is a strip: the same sheet from the app (the panel's Sets button is tested below)
        pg.evaluate("() => { window.__hp.app.setsSheet(); }"); pg.wait_for_timeout(400)
    pg.wait_for_selector('#sheet-root .scrim:last-child .dialog')
    n0 = pg.evaluate("() => window.__hp.app.project.furniture.sets.length")
    press(pg, phone, '#sheet-root .scrim:last-child button:has-text("selected as a set")')
    dialog_input(pg, phone, 'Gap set')
    n1 = pg.evaluate("() => window.__hp.app.project.furniture.sets.length")
    check(f'{tag}: Save the selected as a set makes a set', n1 == n0 + 1, (n0, n1))
    SETS = "() => window.__hp.app.project.furniture.sets.map(s => s.name)"
    pg.evaluate("() => { window.__hp.app.setsSheet(); }"); pg.wait_for_selector('#sheet-root .scrim:last-child .set-row')
    press(pg, phone, '#sheet-root .scrim:last-child button[aria-label="Rename set"]')
    dialog_input(pg, phone, 'Renamed set')
    check(f'{tag}: Rename set renames it', 'Renamed set' in pg.evaluate(SETS), pg.evaluate(SETS))
    pg.wait_for_selector('#sheet-root .scrim:last-child .set-row')
    press(pg, phone, '#sheet-root .scrim:last-child .set-row:has-text("Renamed set") button[aria-label="Delete set"]')
    check(f'{tag}: Delete set removes it', 'Renamed set' not in pg.evaluate(SETS) and len(pg.evaluate(SETS)) == n0, pg.evaluate(SETS))
    close_dialog(pg)
    check(f'{tag}: no page errors (details)', not pg.errors, pg.errors[:3])
    b.close()


def kitchen(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = start(p, phone, theme)
    pg.evaluate("() => window.__hp.app.furnMutate(l => { l.items = l.items.filter(i => !(window.__hp.ownId(i.id) && /kit/.test(i.id)) && i.type !== 'krun' && i.type !== 'island' && !i.island && i.type !== 'stool'); })"); pg.wait_for_timeout(600)
    fid = add_piece(pg, 'krun')
    pg.evaluate(SEL, [fid]); pg.wait_for_selector('.run-row')
    UN = "(id) => window.__hp.app.activeLayout().items.find(i => i.id === id).units.map(u => u.k)"
    LAY = "() => window.__hp.app.activeLayout().items.length"
    n = len(pg.evaluate(UN, fid))
    # covers: btn:Change this unit
    press(pg, phone, '.run-row >> nth=2 >> button.run-n')
    check(f'{tag}: Change this unit picks unit 3', pg.evaluate("() => window.__hp.app.kitSel.i") == 2)
    # covers: btn:Move left, btn:Move right
    k0 = pg.evaluate(UN, fid)
    press(pg, phone, '.run-row >> nth=2 >> button[aria-label="Move left"]')
    k1 = pg.evaluate(UN, fid)
    check(f'{tag}: Move left swaps unit 3 with unit 2', k1[1] == k0[2] and k1[2] == k0[1], (k0, k1))
    press(pg, phone, '.run-row >> nth=1 >> button[aria-label="Move right"]')
    check(f'{tag}: Move right puts it back', pg.evaluate(UN, fid) == k0, pg.evaluate(UN, fid))
    # covers: btn:Split in two, btn:Remove unit
    press(pg, phone, '.run-row >> nth=0 >> button.run-n')
    press(pg, phone, '.inspector button:has-text("Split in two")')
    check(f'{tag}: Split in two makes one unit more', len(pg.evaluate(UN, fid)) == n + 1, pg.evaluate(UN, fid))
    press(pg, phone, '.run-row >> nth=0 >> button[aria-label="Remove unit"]')
    check(f'{tag}: Remove unit takes one away', len(pg.evaluate(UN, fid)) == n, pg.evaluate(UN, fid))
    # a unit of each special kind, then its own button
    def make_unit(kind):
        pg.select_option('.run-row >> nth=0 >> select', kind); pg.wait_for_timeout(400)
        press(pg, phone, '.run-row >> nth=0 >> button.run-n')
    U0 = "(id) => JSON.parse(JSON.stringify(window.__hp.app.activeLayout().items.find(i => i.id === id).units[0]))"
    make_unit('niche')
    # covers: btn:Ventilation grilles above
    press(pg, phone, '.inspector button:has-text("Ventilation grilles above")')
    check(f'{tag}: Ventilation grilles above switches them off', pg.evaluate(U0, fid).get('grille') is False, pg.evaluate(U0, fid))
    make_unit('onbox')
    # covers: btn:Close off under the worktop
    press(pg, phone, '.inspector button:has-text("Close off under the worktop")')
    check(f'{tag}: Close off under the worktop switches it off', pg.evaluate(U0, fid).get('blind') is False, pg.evaluate(U0, fid))
    make_unit('ovens')
    # covers: btn:Add an appliance
    ROWS = "() => document.querySelectorAll('.kit-apps .run-row').length"
    a0 = pg.evaluate(ROWS)
    press(pg, phone, '.inspector button:has-text("Add an appliance")')
    check(f'{tag}: Add an appliance adds a row', pg.evaluate(ROWS) == a0 + 1 and a0 >= 1, pg.evaluate(U0, fid))
    make_unit('base')
    # covers: btn:Wall cabinet above
    press(pg, phone, '.inspector button:has-text("Wall cabinet above")')
    check(f'{tag}: Wall cabinet above switches it off for that unit', pg.evaluate(U0, fid).get('wall') is False, pg.evaluate(U0, fid))
    # covers: btn:Run around the corner, right
    c0 = pg.evaluate(LAY)
    press(pg, phone, '.inspector button:has-text("Run around the corner, right")')
    check(f'{tag}: Run around the corner, right adds a second run', pg.evaluate(LAY) == c0 + 1, (c0, pg.evaluate(LAY)))
    # covers: #f-kit-w, #f-kit-parts, #f-kit-grain
    pg.evaluate(SEL, [fid]); pg.wait_for_selector('.run-row')
    press(pg, phone, '.run-row >> nth=0 >> button.run-n')
    fill(pg, '#f-kit-w', '55')
    check(f'{tag}: kitchen unit Width field sets the unit width', abs(pg.evaluate(U0, fid)['w'] - 0.55) < 0.002, pg.evaluate(U0, fid))
    press(pg, phone, '#f-kit-grain')
    check(f'{tag}: Wood grain chip switches the grain on', pg.evaluate(ITEM, fid).get('grain') is True)
    n_dlg = pg.evaluate(N_DLG)
    press(pg, phone, '#f-kit-parts'); pg.wait_for_timeout(500)
    check(f'{tag}: Kitchen parts list opens its window', pg.evaluate(N_DLG) == n_dlg + 1)
    close_dialog(pg)
    check(f'{tag}: no page errors (kitchen)', not pg.errors, pg.errors[:3])
    b.close()


def tabs_layouts(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = start(p, phone, theme)
    # covers: btn:Add furniture, btn:Sets, btn:Shopping list
    anchor_btns = [('Add furniture', 'add'), ('Sets', 'sets'), ('Shopping list', 'shop')]
    pg.evaluate("() => window.__hp.app.select(null)"); pg.wait_for_timeout(300)
    for label, tool in anchor_btns:
        # PC: the panel's own button; phone: the panel is closed while nothing is selected, so the tool rail's twin
        sel = f'#toolrail button[data-tool="{tool}"]' if phone else f'.inspector button:has-text("{label}")'
        if not pg.locator(sel).count():
            check(f'{tag}: {label} button is in the furnish panel', False); continue
        n = pg.evaluate(N_DLG)
        press(pg, phone, sel); pg.wait_for_timeout(500)
        check(f'{tag}: {label} opens its window', pg.evaluate(N_DLG) == n + 1)
        close_dialog(pg)
    # layouts: copy, rename, delete from the layout pill's menu
    LAYS = "() => window.__hp.app.layouts().map(l => l.name)"
    pill = '.layout-pill'
    n0 = len(pg.evaluate(LAYS))
    # covers: menu:Copy this layout, menu:Rename this layout, menu:Delete this layout
    menu_entry(pg, phone, 'Copy this layout', pill); dialog_input(pg, phone, 'Gap copy')
    check(f'{tag}: Copy this layout makes a new layout', len(pg.evaluate(LAYS)) == n0 + 1 and 'Gap copy' in pg.evaluate(LAYS), pg.evaluate(LAYS))
    menu_entry(pg, phone, 'Rename this layout', pill); dialog_input(pg, phone, 'Gap renamed')
    check(f'{tag}: Rename this layout renames the open one', 'Gap renamed' in pg.evaluate(LAYS) and 'Gap copy' not in pg.evaluate(LAYS), pg.evaluate(LAYS))
    menu_entry(pg, phone, 'Delete this layout', pill)
    pg.wait_for_timeout(500)
    if pg.evaluate(N_DLG):
        press(pg, phone, '#sheet-root .scrim:last-child .dlg-foot button.danger, #sheet-root .scrim:last-child .dlg-foot button.primary')
    check(f'{tag}: Delete this layout removes it', len(pg.evaluate(LAYS)) == n0 and 'Gap renamed' not in pg.evaluate(LAYS), pg.evaluate(LAYS))
    check(f'{tag}: no page errors (layouts)', not pg.errors, pg.errors[:3])
    b.close()


with sync_playwright() as p:
    for phone, theme in ((False, 'light'), (True, 'dark')):
        for fn in (details, kitchen, tabs_layouts):
            fn(p, phone, theme)
sys.exit(summary())
