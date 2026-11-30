"""Task 0056 – gap tests, Fit-out: the finish fields and buttons that no test pressed. Ceiling colour and name,
the floor product and its pack size, an electrics point's dimmer tick and note, the floor tiles' start fields
(#fs-dx / #fs-dy), Choose picture (wallpaper) and the wall photos' Next / Previous photo (PC light + phone dark).

    python3 tests/test_cover_fitout_finish.py
"""
import tempfile
from coverlib import *

tmp = tempfile.mkdtemp()
P1 = photo_file(os.path.join(tmp, 'wall1.jpg'), rgb=(200, 120, 80))
P2 = photo_file(os.path.join(tmp, 'wall2.jpg'), rgb=(80, 120, 200))
ROOM = "(n) => { const a = window.__hp.app; return a.shownVersion().plan.rooms.find(r => r.name === n && r.storey === a.view.storeyId); }"


def room(pg, name, key=None):
    return pg.evaluate("([n, k]) => { const r = (" + ROOM + ")(n); return JSON.parse(JSON.stringify(k ? r[k] ?? null : r)); }", [name, key])


def set_value(pg, phone, sel, value, key='Tab'):
    pg.locator(sel).first.scroll_into_view_if_needed()
    pg.fill(sel, value); pg.keyboard.press(key); pg.wait_for_timeout(500)


def finish(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    mode(pg, 'build')
    # the ceiling of the living room
    select_room(pg, phone, 'Woonkamer')
    # covers: #f-ceil-col, #f-ceil-name
    set_value(pg, phone, '#f-ceil-col', '#aabbcc')
    set_value(pg, phone, '#f-ceil-name', 'Sigmacryl Plafond, RAL 9010')
    check(f'{tag}: the ceiling colour and name are kept on the room',
          room(pg, 'Woonkamer', 'ceilingColor') == '#aabbcc' and room(pg, 'Woonkamer', 'ceilingName') == 'Sigmacryl Plafond, RAL 9010',
          (room(pg, 'Woonkamer', 'ceilingColor'), room(pg, 'Woonkamer', 'ceilingName')))
    # the floor as a product you buy
    pg.evaluate("(n) => { const a = window.__hp.app; a.mutate(pl => { pl.rooms.find(r => r.name === n && r.storey === a.view.storeyId).floor = { material: 'oak', color: '#C49A6C' }; }, { keepInspector: false }); }", 'Woonkamer')
    select_room(pg, phone, 'Woonkamer')
    pg.wait_for_selector('#f-floor-prod')
    # covers: #f-floor-prod, #f-floor-pack
    set_value(pg, phone, '#f-floor-prod', 'Quick-Step Impressive, IM1862')
    set_value(pg, phone, '#f-floor-pack', '1.835')
    prod = room(pg, 'Woonkamer', 'floor')['product']
    check(f'{tag}: the floor product keeps its name and its pack size (m² per pack)', prod.get('name', '').startswith('Quick-Step') and abs(prod.get('pack', 0) - 1.835) < 1e-9, prod)
    # an electrics point: the dimmer tick and the note
    pid = pg.evaluate("() => window.__hp.app.shownVersion().plan.points.find(p => p.kind === 'switch' && p.sub !== 'dimmer' && p.sub !== 'vent' && p.storey === window.__hp.app.view.storeyId).id")
    pg.evaluate("(id) => window.__hp.app.select({ type: 'point', id })", pid); pg.wait_for_timeout(500); show_details(pg, phone)
    pg.wait_for_selector('#f-pt-dim')
    # covers: #f-pt-dim
    pg.locator('#f-pt-dim').scroll_into_view_if_needed()
    (pg.locator('#f-pt-dim').tap if phone else pg.locator('#f-pt-dim').check)(); pg.wait_for_timeout(500)
    # covers: #f-pt-note
    set_value(pg, phone, '#f-pt-note', 'Group 3, switched with the hall light')
    pt = pg.evaluate("(id) => window.__hp.app.shownVersion().plan.points.find(p => p.id === id)", pid)
    check(f'{tag}: the switch gets a dimmer and a note for the electrician', pt.get('dim') is True and pt.get('note', '').startswith('Group 3'), pt)
    # the floor tiles' start: the nudge fields in the wall views
    select_room(pg, phone, 'Toilet')
    pg.locator('#f-floor-start').scroll_into_view_if_needed()
    press(pg, phone, '#f-floor-start'); pg.wait_for_selector('.wv-floor #fs-dx', timeout=30000)
    # covers: #fs-*
    pg.fill('#fs-dx', '100'); pg.press('#fs-dx', 'Enter'); pg.wait_for_timeout(600)
    pg.fill('#fs-dy', '-50'); pg.press('#fs-dy', 'Enter'); pg.wait_for_timeout(600)
    st = room(pg, 'Toilet', 'floor').get('start') or {}
    check(f'{tag}: the floor tiles shifted 100 mm and −50 mm', abs(st.get('dx', 0) - 0.1) < 1e-6 and abs(st.get('dy', 0) + 0.05) < 1e-6, st)
    dlg_btn(pg, phone, 'Close'); wait_dialogs(pg, 0)
    # wall photos: Next / Previous photo in the full-screen viewer
    select_room(pg, phone, 'Toilet')
    pg.locator('#f-wall-views').scroll_into_view_if_needed()
    press(pg, phone, '#f-wall-views'); pg.wait_for_selector('.wv-card .wp-strip', timeout=30000)
    card = pg.locator('.wv-card').first
    for f in (P1, P2):
        n = pg.locator('.wv-card').first.locator('.wp-th').count()
        with pg.expect_file_chooser() as fc:
            press(pg, phone, '.wv-card >> nth=0 >> ' + ('.wp-camera' if phone else '.wp-add'))
        fc.value.set_files(f)
        pg.wait_for_function(f"() => document.querySelectorAll('.wv-card')[0].querySelectorAll('.wp-th').length === {n + 1}", timeout=60000)
    press(pg, phone, '.wv-card >> nth=0 >> .wp-th >> nth=0'); pg.wait_for_selector('.wp-stage'); pg.wait_for_timeout(500)
    c0 = pg.inner_text('.wp-count')
    # covers: btn:Next photo
    press(pg, phone, '.wp-stage button[aria-label="Next photo"]'); pg.wait_for_timeout(600)
    c1 = pg.inner_text('.wp-count')
    # covers: btn:Previous photo
    press(pg, phone, '.wp-stage button[aria-label="Previous photo"]'); pg.wait_for_timeout(600)
    c2 = pg.inner_text('.wp-count')
    check(f'{tag}: Next photo goes from 1 to 2 and Previous photo back', c0.startswith('1') and c1.startswith('2') and c2.startswith('1'), (c0, c1, c2))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
    while n_dialogs(pg) > 1: pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    if n_dialogs(pg): dlg_btn(pg, phone, 'Close'); wait_dialogs(pg, 0)
    # wallpaper: Choose picture
    select_room(pg, phone, 'Woonkamer')
    wl = pg.evaluate("() => { const H = window.__hp, a = H.app, r = (" + ROOM.replace('(n) =>', '(n) =>') + ")('Woonkamer'); return H.roomFaces(a.shownVersion().plan, r)[0].wall.id; }")
    press(pg, phone, f'.face-row[data-face="{wl}"]'); pg.wait_for_timeout(500)
    press(pg, phone, '.face-mode button[data-k="own"]'); pg.wait_for_timeout(500)
    press(pg, phone, '.face-edit .cover-seg button[data-k="paper"]'); pg.wait_for_selector('.dialog .pic-grid')
    with pg.expect_file_chooser() as fc:
        press(pg, phone, '.dialog .btn.primary')
    fc.value.set_files(P1)
    pg.wait_for_selector('#ff-paper-pick', timeout=30000)
    # covers: btn:Choose picture
    press(pg, phone, '#ff-paper-pick'); pg.wait_for_selector('.dialog .pic-grid')
    check(f'{tag}: Choose picture opens the house\'s pictures', pg.locator('.dialog .pic-grid').count() == 1)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


runs(finish)
sys.exit(summary())
