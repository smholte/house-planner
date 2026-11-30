"""Helpers shared by the gap tests of task 0056 (tests/test_cover_fitout*.py): press by mouse (PC) or touch (phone),
open the details sheet on a phone, dialogs."""
from common import *

N_DLG = "() => document.querySelectorAll('#sheet-root .scrim').length"


def press(pg, phone, sel, **kw):
    "click on the PC, tap on the phone; a button in the closed details sheet of a phone is opened first"
    loc = pg.locator(sel).first
    loc.scroll_into_view_if_needed()
    (loc.tap if phone else loc.click)(**kw)


def show_details(pg, phone):
    "the phone's details sheet open (the Details button of the tool bar); nothing to do on the PC"
    if phone and not pg.evaluate("() => window.__hp.app.inspOpen"):
        pg.evaluate("() => window.__hp.app.toggleInspector(true)"); pg.wait_for_timeout(500)


def mode(pg, m):
    pg.evaluate("(m) => window.__hp.app.setMode(m)", m); pg.wait_for_timeout(700)


def room_id(pg, name):
    return pg.evaluate("(n) => { const a = window.__hp.app; return a.shownVersion().plan.rooms.find(r => r.name === n && r.storey === a.view.storeyId).id; }", name)


def select_room(pg, phone, name):
    pg.evaluate("(n) => { const a = window.__hp.app; const r = a.shownVersion().plan.rooms.find(r => r.name === n && r.storey === a.view.storeyId); a.select({ type: 'room', id: r.id, storey: r.storey }); }", name)
    pg.wait_for_timeout(500); show_details(pg, phone)


def n_dialogs(pg):
    return pg.evaluate(N_DLG)


def wait_dialogs(pg, n):
    pg.wait_for_function(f"() => document.querySelectorAll('#sheet-root .scrim').length === {n}", timeout=20000)


def dlg_btn(pg, phone, text):
    "the button with this text in the topmost dialog"
    press(pg, phone, f'#sheet-root .scrim:last-child .dialog .dlg-foot button:has-text("{text}")')
    pg.wait_for_timeout(400)


def photo_file(path, w=1200, h=800, rgb=(200, 120, 80)):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (w, h), (180, 200, 220)); ImageDraw.Draw(im).rectangle([w // 4, h // 4, w * 3 // 4, h * 3 // 4], fill=rgb)
    im.save(path, quality=90)
    return path


def runs(fn):
    "run fn(p, phone, theme) for the PC (light) and the phone (dark)"
    with sync_playwright() as p:
        for phone, theme in ((False, 'light'), (True, 'dark')):
            fn(p, phone, theme)
