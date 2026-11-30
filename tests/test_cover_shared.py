"""Task 0058 – gaps closed in the shared screens (app, panels, ui): each button pressed, and what it should do checked.
New project dialog (name and storeys), the inspector (room name, floor colour, notes, items, version note, a storey's
drawing from a document and its visibility slider), Copy into a new version, Photo render in ⋯, the view menu's
Rooms follow the walls and baked-light button, the Snap and Several chips of Furnish, Copy / Paste in Build, the
update bar's Later, Install, Settings (protect storage, walking look, remove the library), Export's save points box,
Send notes back (a copy for viewing). PC light and phone dark.

    python3 tests/test_cover_shared.py
"""
import io, gzip, json, base64, sys, tempfile, zipfile
from common import *

DLG = '#sheet-root .scrim:last-child .dialog'
TOASTS = "() => [...document.querySelectorAll('#toasts .toast')].map(t => t.textContent)"
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = json.load(open(os.path.join(APP, 'build', 'example.json'), encoding='utf-8'))['files']
PDF = base64.b64decode(EX['as_ex_plans_pdf']['b64'])
TH = base64.b64decode(EX['as_ex_plans_th']['b64'])


def press(pg, phone, sel):
    (pg.tap if phone else pg.click)(sel)


def menu_entry(pg, phone, label, anchor='#btn-menu'):
    press(pg, phone, anchor); pg.wait_for_selector('body > .menu button')
    press(pg, phone, f'body > .menu button:has-text("{label}")'); pg.wait_for_timeout(500)


def close_top(pg):
    n = pg.evaluate("() => document.querySelectorAll('#sheet-root .scrim').length")
    pg.keyboard.press('Escape')
    pg.wait_for_function(f"() => document.querySelectorAll('#sheet-root .scrim').length < {n}", timeout=90000)


def fits(pg):
    return pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")


def new_project(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    press(pg, phone, '#btn-new'); pg.wait_for_selector('#np-name')
    check(f'{tag}: New project: the dialog has a name and the storeys, one per line', pg.input_value('#np-name') != '' and len(pg.input_value('#np-storeys').split('\n')) == 3 and fits(pg))
    # covers: #np-name, #np-storeys
    for _ in range(5):      # the dialog may be drawn again once while the app settles (a slow runner): fill until it holds
        pg.wait_for_timeout(600)
        pg.fill(f'{DLG} #np-name', 'Cover house'); pg.fill(f'{DLG} #np-storeys', 'Kelder\nBegane grond')
        if pg.input_value(f'{DLG} #np-name') == 'Cover house' and pg.input_value(f'{DLG} #np-storeys') == 'Kelder\nBegane grond':
            break
    pg.wait_for_timeout(500)
    if phone:       # a tap right after typing missed the button on a slow runner: send the click itself
        pg.dispatch_event(f'{DLG} .btn.primary', 'click')
    else:
        pg.click(f'{DLG} .btn.primary')
    try: pg.wait_for_function("() => window.__hp.app.project && window.__hp.app.project.name === 'Cover house'", timeout=90000)
    except Exception: print('  new project state:', pg.evaluate("() => [window.__hp.app.project.name, document.querySelectorAll('#sheet-root .scrim').length, document.querySelectorAll('#np-name').length, window.__hp.sortedStoreys(window.__hp.app.project).map(s => s.name)]"))
    st = pg.evaluate("() => window.__hp.sortedStoreys(window.__hp.app.project).map(s => s.name)")
    check(f'{tag}: … the project is made with that name and exactly those storeys', st == ['Kelder', 'Begane grond'], st)
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def inspector(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    pg.evaluate("() => { const a = window.__hp.app; a.setMode('build'); a.setDim && a.setDim('2d'); a.setScope('storey'); }"); pg.wait_for_timeout(800)
    # the version note and the storey's drawing sit in the inspector with nothing picked
    sel_visible = lambda s: pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && e.getClientRects().length > 0; }", s)
    if phone:
        pg.tap('button[aria-label="Details"]'); pg.wait_for_timeout(800)
    # covers: #f-vnote
    pg.evaluate("""() => { const e = document.getElementById('f-vnote'); e.scrollIntoView && e.scrollIntoView(); }""")
    pg.fill('#f-vnote', 'Cover note of this version'); pg.wait_for_timeout(600)
    note = pg.evaluate("() => window.__hp.app.shownVersion().note")
    check(f'{tag}: the version note is typed into the version', note == 'Cover note of this version', note)
    # covers: #btn-draw-doc
    check(f'{tag}: a house with documents offers "From a document" for the storey\'s drawing', pg.locator('#btn-draw-doc').count() == 1)
    pg.locator('#btn-draw-doc').scroll_into_view_if_needed()
    press(pg, phone, '#btn-draw-doc'); pg.wait_for_selector('#f-ddoc-page', timeout=90000)
    # covers: #f-ddoc-page
    pg.fill('#f-ddoc-page', '2')
    press(pg, phone, f'{DLG} .btn.primary')
    pg.wait_for_function("() => { const a = window.__hp.app; return Object.keys(a.project.underlays || {}).length === 1; }", timeout=120000)
    u = pg.evaluate("() => { const U = Object.values(window.__hp.app.project.underlays)[0]; return { keys: Object.keys(U), mPerPx: U.mPerPx, op: U.opacity, has: !!(U.dataUrl || U.assetId) }; }")
    check(f'{tag}: From a document → page 2 → Use it: the page is the storey\'s drawing', u['has'] and (u['mPerPx'] or 0) > 0, u)
    # covers: #f-ul-op
    pg.wait_for_selector('#f-ul-op', state='attached', timeout=90000)
    pg.locator('#f-ul-op').scroll_into_view_if_needed()
    pg.evaluate("() => { const e = document.getElementById('f-ul-op'); e.value = '0.8'; e.dispatchEvent(new Event('input', { bubbles: true })); }"); pg.wait_for_timeout(300)
    op = pg.evaluate("() => Object.values(window.__hp.app.project.underlays)[0].opacity")
    check(f'{tag}: the Visibility slider changes how strong the drawing shows', abs(op - 0.8) < 1e-6, op)
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def room_fields(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    rn = by_house(pg, 'Keuken', 'Kamer')
    pg.evaluate("() => { const a = window.__hp.app; a.setMode('build'); a.setDim && a.setDim('2d'); a.setScope('storey'); }"); pg.wait_for_timeout(800)
    show_on_plan(pg, *room_pt(pg, rn))
    pg.mouse.click(*room_screen(pg, rn, 0.5, 0.5)) if not phone else pg.touchscreen.tap(*room_screen(pg, rn, 0.5, 0.5))
    pg.wait_for_selector('#f-room-name', timeout=90000)
    rid = pg.evaluate("() => window.__hp.app.selection.id || (window.__hp.app.selection.items && window.__hp.app.selection.items[0].id)")
    room = lambda: pg.evaluate("(id) => { const r = window.__hp.app.shownVersion().plan.rooms.find(x => x.id === id); return r && { name: r.name, floor: r.floor, notes: r.notes || '', items: (r.items || []).map(i => i.text) }; }", rid)
    # covers: #f-room-name
    pg.fill('#f-room-name', 'Cover room'); pg.wait_for_timeout(500)
    check(f'{tag}: the room name typed in the inspector is the room\'s name (and the heading)', room()['name'] == 'Cover room' and 'Cover room' in pg.inner_text('.insp-head h3'), room())
    # covers: #f-floor-col, btn:Floor colour
    pg.locator('#f-floor-col').scroll_into_view_if_needed()
    pg.fill('#f-floor-col', '#336699'); pg.wait_for_timeout(500)
    check(f'{tag}: the floor colour field changes the floor colour', room()['floor']['color'].lower() == '#336699', room()['floor'])
    pg.locator('button:has-text("Colour library")').first.scroll_into_view_if_needed()
    press(pg, phone, 'button:has-text("Colour library")'); pg.wait_for_timeout(700)
    check(f'{tag}: Colour library opens a picker titled Floor colour', 'Floor colour' in pg.inner_text(DLG), pg.inner_text(DLG)[:60])
    close_top(pg)
    sw = pg.locator('button.swatch[aria-label^="Floor colour #"]').first
    sw.scroll_into_view_if_needed(); sw.click() if not phone else sw.tap(); pg.wait_for_timeout(600)
    check(f'{tag}: a floor swatch sets its colour', room()['floor']['color'].lower() != '#336699', room()['floor'])
    # covers: #f-notes
    pg.wait_for_selector('#f-notes', state='attached'); pg.locator('#f-notes').scroll_into_view_if_needed()
    pg.fill('#f-notes', 'Notes for the cover test'); pg.wait_for_timeout(500)
    check(f'{tag}: the room\'s notes are kept', room()['notes'] == 'Notes for the cover test', room()['notes'])
    # covers: #f-item-add
    pg.locator('#f-item-add').scroll_into_view_if_needed()
    pg.fill('#f-item-add', 'Walk-in shower 120 x 90'); pg.keyboard.press('Enter'); pg.wait_for_timeout(700)
    check(f'{tag}: Add item (Enter) puts the item in the room\'s list', 'Walk-in shower 120 x 90' in room()['items'], room()['items'])
    pg.reload(); pg.wait_for_function("() => window.__hp && window.__hp.app.project", timeout=30000); pg.wait_for_timeout(2500)
    r2 = pg.evaluate("(id) => { const r = window.__hp.app.shownVersion().plan.rooms.find(x => x.id === id); return r && [r.name, r.notes, (r.items || []).length]; }", rid)
    check(f'{tag}: … all of it is saved (after reloading)', r2 == ['Cover room', 'Notes for the cover test', 1], r2)
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def versions_and_menus(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    n0 = pg.evaluate("() => window.__hp.app.project.versions.length")
    menu_entry(pg, phone, 'Versions')
    pg.wait_for_selector(f'{DLG} button[aria-label^="More for"]')
    more = f'{DLG} button[aria-label^="More for"]'
    press(pg, phone, more)
    # covers: menu:Copy into a new version
    pg.wait_for_selector('body > .menu button:has-text("Copy into a new version")')
    press(pg, phone, 'body > .menu button:has-text("Copy into a new version")'); pg.wait_for_selector('.dialog input', timeout=90000)
    pg.fill('.dialog input', 'Cover copy'); press(pg, phone, '.dialog .btn.primary'); pg.wait_for_timeout(1500)
    v = pg.evaluate("() => [window.__hp.app.project.versions.length, window.__hp.app.shownVersion().name]")
    check(f'{tag}: ⋯ Copy into a new version makes a version of that name and opens it', v == [n0 + 1, 'Cover copy'], v)
    # View menu: Rooms follow the walls
    pg.evaluate("() => window.__hp.app.setMode('build')"); pg.wait_for_timeout(300)
    press(pg, phone, '#btn-viewopts'); pg.wait_for_selector('#mi-follow')
    a0 = pg.evaluate("() => [window.__hp.app.settings.roomFollow !== false, document.getElementById('mi-follow').getAttribute('aria-pressed')]")
    # covers: #mi-follow
    press(pg, phone, '#mi-follow'); pg.wait_for_timeout(300)
    a1 = pg.evaluate("() => [window.__hp.app.settings.roomFollow !== false, document.getElementById('mi-follow').getAttribute('aria-pressed')]")
    check(f'{tag}: View → Rooms follow the walls: On → Off (setting and chip)', a0 == [True, 'true'] and a1 == [False, 'false'], (a0, a1))
    press(pg, phone, '#mi-follow'); pg.wait_for_timeout(300)
    check(f'{tag}: … and On again', pg.evaluate("() => window.__hp.app.settings.roomFollow !== false"))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    # Photo render… in ⋯
    # covers: #mi-render-more
    menu_entry(pg, phone, 'Photo render')
    try: pg.wait_for_selector('.rn-dialog', timeout=60000)
    except Exception: pass
    check(f'{tag}: ⋯ Photo render… opens the render window', pg.locator('.rn-dialog').count() == 1)
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def furnish_chips(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    pg.evaluate("() => { const a = window.__hp.app; a.setMode('furnish'); }"); pg.wait_for_timeout(900)
    # covers: btn:Pieces snap against walls and each other
    snap = 'button.chip[title="Pieces snap against walls and each other"]'
    s0 = pg.evaluate("() => window.__hp.app.settings.furnSnap !== false")
    press(pg, phone, snap); pg.wait_for_timeout(500)
    s1 = pg.evaluate("() => window.__hp.app.settings.furnSnap !== false")
    check(f'{tag}: Furnish → Snap: switches snapping off and on', s0 is True and s1 is False, (s0, s1))
    press(pg, phone, snap); pg.wait_for_timeout(400)
    check(f'{tag}: … and back on', pg.evaluate("() => window.__hp.app.settings.furnSnap !== false"))
    # covers: btn:Tap pieces to add them to the selection (or hold Shift)
    sev = 'button.chip[title="Tap pieces to add them to the selection (or hold Shift)"]'
    press(pg, phone, sev); pg.wait_for_timeout(400)
    check(f'{tag}: Furnish → Several: tapping pieces adds to the selection (on, shown pressed)', pg.evaluate("() => window.__hp.app.multiSel") is True and pg.get_attribute(sev, 'aria-pressed') == 'true')
    press(pg, phone, sev); pg.wait_for_timeout(400)
    check(f'{tag}: … and off', pg.evaluate("() => !window.__hp.app.multiSel"))
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def copy_paste(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    pg.evaluate("() => { const a = window.__hp.app; a.setMode('build'); a.setDim && a.setDim('2d'); a.setScope('storey'); a.setTool && a.setTool('select'); }"); pg.wait_for_timeout(800)
    walls0 = pg.evaluate("() => window.__hp.app.shownVersion().plan.walls.filter(w => w.storey === window.__hp.app.currentStorey().id).length")
    wid = pg.evaluate("() => window.__hp.app.shownVersion().plan.walls.find(w => w.storey === window.__hp.app.currentStorey().id && w.kind !== 'exterior').id")
    pg.evaluate("(id) => window.__hp.app.select({ type: 'wall', id })", wid); pg.wait_for_timeout(300)
    ok = pg.evaluate("() => window.__hp.app.copySelection()")
    pg.evaluate("() => window.__hp.app.renderStageOverlays && window.__hp.app.renderStageOverlays()"); pg.wait_for_timeout(500)
    check(f'{tag}: Copy: a wall is on the clipboard', ok is True)
    pg.wait_for_selector('#btn-paste', timeout=90000)
    # covers: #btn-paste
    press(pg, phone, '#btn-paste'); pg.wait_for_timeout(1000)
    walls1 = pg.evaluate("() => window.__hp.app.shownVersion().plan.walls.filter(w => w.storey === window.__hp.app.currentStorey().id).length")
    check(f'{tag}: the Paste button puts a copy of the wall into the plan (one wall more)', walls1 == walls0 + 1, (walls0, walls1))
    pg.keyboard.press('Control+z'); pg.wait_for_timeout(500)
    walls2 = pg.evaluate("() => window.__hp.app.shownVersion().plan.walls.filter(w => w.storey === window.__hp.app.currentStorey().id).length")
    check(f'{tag}: … undo takes it away again', walls2 == walls0, walls2)
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def install_update(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    # the update bar: Later takes it away, the page is not reloaded
    open_example(pg)
    pg.evaluate("() => { window.__reloadMark = 1; window.__hp.app.updateBar({ postMessage() {} }); }")
    pg.wait_for_selector('#update-bar')
    check(f'{tag}: update bar: "A new version is ready" with Restart and Later', 'new version' in pg.inner_text('#update-bar') and pg.is_visible('#update-restart') and pg.is_visible('#update-bar button[aria-label="Later"]') and fits(pg))
    # covers: btn:Later
    press(pg, phone, '#update-bar button[aria-label="Later"]'); pg.wait_for_timeout(300)
    check(f'{tag}: Later: the bar goes and the house stays open (no reload)', not pg.is_visible('#update-bar') and pg.evaluate("() => window.__reloadMark === 1 && !!window.__hp.app.project"))
    # Install: the browser's install prompt
    pg.evaluate("() => window.__hp.app.showHome()"); pg.wait_for_timeout(600)
    pg.evaluate("""() => { window.__prompted = 0; const e = new Event('beforeinstallprompt', { cancelable: true });
      e.prompt = () => { window.__prompted++; return Promise.resolve(); }; e.userChoice = Promise.resolve({ outcome: 'accepted' }); window.dispatchEvent(e); }""")
    pg.wait_for_selector('#btn-install', state='visible')
    # covers: #btn-install
    press(pg, phone, '#btn-install'); pg.wait_for_timeout(600)
    check(f'{tag}: Install app asks the browser to install it (once), and the button goes', pg.evaluate("() => window.__prompted") == 1 and not pg.is_visible('#btn-install'))
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def lib_zip(tmp):
    z = io.BytesIO()
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_STORED) as zf:
        zf.writestr('docs/t1.pdf', PDF); zf.writestr('docs/t1.jpg', TH)
        zf.writestr('library.json', json.dumps({'v': 1, 'kind': 'house-planner-library', 'name': 'testcover', 'items': [
            {'id': 'doc:t1', 'kind': 'doc', 'licence': 'test', 'files': [{'f': 'docs/t1.pdf', 'b': len(PDF)}, {'f': 'docs/t1.jpg', 'b': len(TH), 'thumb': True, 'w': 200, 'h': 283}]}]}))
    path = os.path.join(tmp, 'cover-lib.zip'); open(path, 'wb').write(z.getvalue())
    return path


def settings(p, phone, theme, tmp):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    # not protected yet: Ask to protect storage (the browser's answer is played here)
    pg.evaluate("""() => { let on = false; navigator.storage.persisted = async () => on; navigator.storage.persist = async () => { on = true; return true; }; }""")
    menu_entry(pg, phone, 'Settings'); pg.wait_for_selector('#set-walk-look')
    # covers: btn:Ask to protect storage
    ask = f'{DLG} button:has-text("Ask to protect storage")'
    check(f'{tag}: Settings → Storage offers "Ask to protect storage" while it is not protected', pg.locator(ask).count() == 1)
    pg.wait_for_timeout(800); press(pg, phone, ask); pg.wait_for_timeout(800)
    check(f'{tag}: … pressed, the browser is asked and the app says it is protected', any('now protected' in x for x in pg.evaluate(TOASTS)), pg.evaluate(TOASTS))
    # walking: mouse sensitivity
    # covers: #set-walk-look
    pg.wait_for_selector('#set-walk-look', state='attached')
    pg.evaluate("() => { const e = document.getElementById('set-walk-look'); e.value = '2.2'; e.dispatchEvent(new Event('input', { bubbles: true })); }"); pg.wait_for_timeout(300)
    check(f'{tag}: Walking sensitivity slider: the setting and the number beside it follow', pg.evaluate("() => window.__hp.app.settings.walkLook") == 2.2 and '2.2' in pg.inner_text('.set-walk-val'), pg.inner_text('.set-walk-val'))
    # the library: load a small one, then Remove it (asks first)
    pg.locator('#lib-file').set_input_files(lib_zip(tmp)); pg.wait_for_selector('.lib-row', timeout=60000); pg.wait_for_timeout(1500)
    check(f'{tag}: a library loaded from its zip is listed', 'items' in pg.inner_text('.lib-row'), pg.inner_text('.lib-row'))
    rm = '.lib-row button:has-text("Remove")'
    n_lib = pg.locator('.lib-row').count()
    # covers: btn:Remove the library from this device?
    press(pg, phone, rm)
    pg.wait_for_selector('.dialog:has-text("Remove the library from this device?")')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
    check(f'{tag}: Remove asks first; Cancel (Esc) keeps the library', pg.locator('.lib-row').count() == n_lib, (n_lib, pg.locator('.lib-row').count()))
    press(pg, phone, rm); pg.wait_for_selector('.dialog:has-text("Remove the library from this device?")')
    press(pg, phone, '.dialog:has-text("Remove the library from this device?") .btn.primary, .dialog:has-text("Remove the library from this device?") .btn.danger'); pg.wait_for_timeout(1200)
    check(f'{tag}: … confirmed: that library is gone from this device, the house is still open', pg.locator('.lib-row').count() == n_lib - 1 and pg.evaluate("() => !!window.__hp.app.project"), (n_lib, pg.locator('.lib-row').count()))
    check(f'{tag}: Settings fits the screen', fits(pg))
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def export_saves(p):
    "PC: Export → Include my save points: the file holds them, or not"
    b, pg = open_app(p)
    open_example(pg)
    pg.evaluate("() => window.__hp.app.addWall([0, 0], [3, 0], 0.3, 'exterior')"); pg.wait_for_timeout(800)
    menu_entry(pg, False, 'Make a save point'); pg.wait_for_selector('.dialog input'); pg.fill('.dialog input', 'Cover point'); pg.click('.dialog .btn.primary'); pg.wait_for_timeout(1200)
    menu_entry(pg, False, 'Export this house')
    pg.wait_for_selector('#ex-saves'); pg.click('#ex-zip'); pg.wait_for_timeout(500)

    def save():
        pg.wait_for_function("() => document.querySelector('.dialog .kv .num') && document.querySelector('.dialog .kv .num').textContent !== '…'", timeout=60000)
        with pg.expect_download(timeout=120000) as dl:
            pg.click('.dlg-foot button:has-text("Save file")')
        pg.wait_for_timeout(500)
        raw = open(dl.value.path(), 'rb').read()
        return json.loads(gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw)
    snaps = lambda d: json.dumps(d).count('Cover point')
    d1 = save()
    menu_entry(pg, False, 'Export this house'); pg.wait_for_selector('#ex-saves'); pg.click('#ex-zip'); pg.wait_for_timeout(400)
    # covers: #ex-saves
    pg.click('#ex-saves'); pg.wait_for_timeout(900)
    d2 = save()
    check('Export → Include my save points ticked: the file holds the save point', snaps(d1) >= 1, snaps(d1))
    check('… unticked: it does not', snaps(d2) == 0 and len(json.dumps(d2)) < len(json.dumps(d1)), (snaps(d2), len(json.dumps(d2)), len(json.dumps(d1))))
    check('no page errors', not pg.errors, pg.errors[:3])
    b.close()


def send_notes_back(p, phone, theme, tmp):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    vf = pg.evaluate("""async () => { const a = window.__hp.app; const r = await a.buildViewerFile(a.project, { from: 'Alex', version: '__orig', layout: '__none', notes: false, drawings: false }, 'json'); return await r.blob.text(); }""")
    jf = os.path.join(tmp, 'viewer-%d.house.json' % phone); open(jf, 'w').write(vf)
    with pg.expect_file_chooser() as fc:
        pg.evaluate("() => { window.__hp.app.importFlow(); }")
    fc.value.set_files(jf); pg.wait_for_function("() => window.__hp.app.project && !!window.__hp.app.project.viewer", timeout=60000); pg.wait_for_timeout(1500)
    # nothing to send yet: it says so
    menu_entry(pg, phone, 'Send notes back')
    check(f'{tag}: a copy for viewing, no notes of your own: Send notes back says there is nothing to send', 'not added any notes' in pg.inner_text(DLG), pg.inner_text(DLG)[:80])
    close_top(pg)
    pg.evaluate("""() => { const a = window.__hp.app; const st = window.__hp.sortedStoreys(a.project)[0];
      a.mutate(pr => { pr.notes = pr.notes || []; pr.notes.push({ id: 'n_mine1', type: 'todo', status: 'open', text: 'Can the sofa face the garden?', created: Date.now(), updated: Date.now(), photos: [], at: [1, 1], storey: st.id, mine: true }); }, { project: true }); }""")
    pg.wait_for_timeout(400)
    menu_entry(pg, phone, 'Send notes back')
    pg.wait_for_selector('#sn-name')
    check(f'{tag}: with a note of your own: the window asks for your name and fits', fits(pg))
    pg.fill('#sn-name', 'Anna')
    with pg.expect_download(timeout=60000) as dl:
        press(pg, phone, f'{DLG} .dlg-foot button:has-text("Save file")')
    d = json.load(open(dl.value.path(), encoding='utf-8'))
    check(f'{tag}: Send notes back: a small file with the note and the name', d['format'] == 'house-planner-notes' and d['from'] == 'Anna' and [n['text'] for n in d['notes']] == ['Can the sofa face the garden?'], d.get('from'))
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


tmp = tempfile.mkdtemp()
with sync_playwright() as p:
    for phone, theme in ((False, 'light'), (True, 'dark')):
        new_project(p, phone, theme)
        inspector(p, phone, theme)
        room_fields(p, phone, theme)
        versions_and_menus(p, phone, theme)
        furnish_chips(p, phone, theme)
        copy_paste(p, phone, theme)
        install_update(p, phone, theme)
        settings(p, phone, theme, tmp)
        send_notes_back(p, phone, theme, tmp)
    export_saves(p)
sys.exit(summary())
