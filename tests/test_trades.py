"""Sheets for a trade (task 0062): ⋯ → Sheets for a trade… makes one PDF per trade – the wall builder (the Changes
against the Original: plans, walls out / in, openings, rooms), the tiler (tiles per room with adhesive and grout, the
tiled floor and walls), the electrician and the plumber (plans with only their points, legend, heights per room,
connection points, floor heating), the kitchen fitter (top view, parts list, connections) and the painter / floor
layer (walls and ceilings by colour, floors, skirting) – each page with the house, the version, "planned – check on
site" and page n of N; the numbers are the app's own lists. A note and a task-board step marked for a trade go on his
sheet. Rooms picked by hand, another version, one PDF for all; Dutch words. PC light and phone dark.
# covers: menu:Sheets for a trade…, [data-act=trade-choice], [data-act=trade-file], #mi-trades, #btn-export-trades, #tr-share, #tr-make, #tr-ver, #f-note-trade, #tr-rooms, #tr-files, #tr-opt-walls, #tr-opt-photos
"""
from common import *
import re

def pdf_text(data):
    """the strings drawn on the pages, in order (octal escapes of the WinAnsi bytes undone)"""
    out = []
    for m in re.finditer(rb'\(((?:[^()\\]|\\.)*)\) Tj', data):
        s = re.sub(rb'\\([0-7]{3})', lambda q: bytes([int(q.group(1), 8)]), m.group(1))
        s = re.sub(rb'\\(.)', rb'\1', s)
        out.append(s.decode('cp1252', 'replace'))
    return out

def pages_of(data): return len(re.findall(rb'/Type /Page\b(?!s)', data))

def build(pg, o):
    """make the sheets in the page; [(trade, name, pages, texts)]"""
    res = pg.evaluate("""async (o) => { const a = window.__hp.app;
      const files = await a.buildTradeSheets({ verId: a.project.activeVersionId, rooms: 'work', pick: [], walls: true, photos: true, files: 'each', ...o });
      const out = [];
      for (const f of files) { const u = new Uint8Array(await f.blob.arrayBuffer()); let s = ''; for (let k = 0; k < u.length; k += 32768) s += String.fromCharCode.apply(null, u.subarray(k, k + 32768)); out.push([f.trade, f.name, f.pages, btoa(s)]); }
      return out; }""", o)
    import base64
    return [(t, n, k, base64.b64decode(d)) for t, n, k, d in res]

with sync_playwright() as p:
    b, pg = open_app(p)
    open_example(pg)
    pg.evaluate("() => window.__hp.app.setDisplay('plan')"); pg.wait_for_timeout(500)
    # the window, from the ⋯ menu
    pg.click('#btn-menu'); pg.wait_for_timeout(300)
    pg.click('.menu button:has-text("Sheets for a trade")'); pg.wait_for_timeout(600)
    rows = pg.evaluate("() => [...document.querySelectorAll('#tr-trades label')].map(l => l.textContent)")
    check('the window offers the six trades, each with its number of rooms', len(rows) == 6 and rows[0].startswith('Wall builder') and 'Tiler' in rows[1] and all('rooms' in r for r in rows), rows)
    work = pg.evaluate("() => { const a = window.__hp.app; const W = a.tradeWork(a.shownVersion()); return Object.fromEntries(Object.entries(W.work).map(([k, s]) => [k, [...s].map(id => W.rooms.find(x => x.r.id === id).r.name)])); }")
    check('the rooms where each trade has work: tiles, electrics, the kitchen, the changed rooms', 'Badkamer' in work['tiler'] and 'Keuken' in work['tiler'] and 'Woonkamer' not in work['tiler'] and work['kitchen'] == ['Keuken'] and 'Werkkamer' in work['walls'] and 'Woonkamer' in work['elec'], work)
    check('the planned version is chosen', pg.evaluate("() => document.querySelector('#tr-ver').value === window.__hp.app.project.activeVersionId"))
    # nothing picked: a word, no file
    pg.click('#tr-make'); pg.wait_for_timeout(300)
    check('without a trade: "Pick at least one trade"', 'Pick at least one trade' in pg.inner_text('#tr-status'))
    pg.click('#tr-tiler'); pg.click('#tr-elec')
    pg.click('#tr-opt-photos')   # (no photos in the example: the switch only)
    downloads = []
    pg.on('download', lambda d: downloads.append(d))
    pg.click('#tr-make')
    pg.wait_for_function("() => /Ready/.test(document.querySelector('#tr-status').textContent)", timeout=300000)
    pg.wait_for_timeout(1500)
    names = sorted(d.suggested_filename for d in downloads)
    check('two PDFs, one per trade, named after the house, the trade and the version', len(names) == 2 and any('_electrician_plan-study_' in n for n in names) and any('_tiler_plan-study_' in n for n in names) and all(n.endswith('.pdf') for n in names), names)
    check('the window says it is ready and has a button per file', 'Ready: 2 files' in pg.inner_text('#tr-status') and pg.locator('#tr-result .tr-file').count() == 2, pg.inner_text('#tr-status'))
    pg.screenshot(path=SHOTS + 'trades-pc.png')
    pg.click('.scrim:last-child .dialog .dlg-head button[aria-label="Close"]'); pg.wait_for_timeout(400)

    # every sheet, the numbers against the app's own lists
    pg.evaluate("() => { window.__hp.app.project.notes = window.__hp.app.project.notes || []; }")
    files = {t: (n, k, d) for t, n, k, d in build(pg, {'trades': ['walls', 'tiler', 'elec', 'plumb', 'kitchen', 'paint']})}
    check('six files', sorted(files) == sorted(['walls', 'tiler', 'elec', 'plumb', 'kitchen', 'paint']), list(files))
    for t, (n, k, d) in files.items():
        tx = pdf_text(d)
        footers = [x for x in tx if x.startswith('Planned – check on site · Page ')]
        check(f'{t}: a real PDF, every page with "planned – check on site" and page n of {k}', d[:5] == b'%PDF-' and pages_of(d) == k and len(footers) == k and footers[-1].endswith(f'Page {k} of {k}'), (k, footers[-1:]))
        check(f'{t}: the house and the version on every page', sum(1 for x in tx if x.startswith('Testhuis') and 'Plan – study' in x) >= k, k)
        check(f'{t}: no prices (no € on the sheet)', not any('€' in x for x in tx))
    q = pg.evaluate("""() => { const a = window.__hp.app, ver = a.shownVersion(), W = a.tradeWork(ver), plan = ver.plan;
      const pick = k => ({ ...plan, rooms: plan.rooms.filter(r => W.work[k].has(r.id)) });
      const Qt = window.__hp.houseQuantities(a.project, pick('tiler')), Qp = window.__hp.houseQuantities(a.project, pick('paint'));
      const diff = window.__hp.diffPlans(a.project.versions.find(v => v.kind === 'original').plan, plan, a.project);
      const lights = (plan.points || []).filter(pt => pt.kind === 'light').length;
      const kp = a.kitchenPartsData();
      return { wallTiles: Qt.materials.filter(m => m.key.startsWith('tiles|')).map(m => m.show), paint: Qp.materials.filter(m => m.group === 'paint' || m.group === 'ceil').map(m => m.show),
        skirt: (Qp.materials.find(m => m.key === 'skirt') || {}).show, newWalls: diff.newParts.map(x => Math.round((x.e - x.s) * 1000) + ' mm'), lights,
        top: kp.rows.filter(r => r.part === 'Worktop piece').map(r => String(r.w)), manifold: (plan.points || []).filter(pt => pt.kind === 'manifold').length }; }""")
    W_ = pdf_text(files['walls'][2])
    check('wall builder: a plan of the changes per storey that has some, the new walls with their lengths, the new door',
          'Changes · Begane grond' in W_ and 'New walls' in W_ and all(x in W_ for x in q['newWalls']) and 'Door' in W_ and 'Rooms affected' in W_, (q['newWalls'], [x for x in W_ if x.startswith('Changes')]))
    check('wall builder: rooms with only a new finish are not his (the kitchen: only a new floor)', 'Keuken' not in work['walls'] and 'Before a wall goes: is it load-bearing? Ask the builder or the constructor – the app does not know.' in ' '.join(W_))
    T_ = pdf_text(files['tiler'][2])
    check('tiler: tiles per room and the wall tiles to buy as the quantities count them', 'Tiles per room' in T_ and q['wallTiles'] and all(x in T_ for x in q['wallTiles']) and 'Badkamer (1e verdieping)' in T_, q['wallTiles'])
    check('tiler: adhesive and grout as estimates; the floor tile pages from the wall views', 'Tile adhesive (estimate)' in T_ and 'Grout (estimate)' in T_ and any(x.endswith('· Floor tiles') for x in T_) and any('· Wall ' in x for x in T_))
    E_ = pdf_text(files['elec'][2])
    check('electrician: plans with only electrics, the legend, every ceiling light point in the lists', 'Electrics · Begane grond' in E_ and 'Legend and totals' in E_ and E_.count('Ceiling light point') == q['lights'] and f"{q['lights']} × Light" in E_, (E_.count('Ceiling light point'), q['lights']))
    check('electrician: heights per point and the connection points, no water points in his legend', '1050 mm' in E_ and 'Connection points, own groups and units' in E_ and not any('× Water' in x for x in E_))
    check('electrician: a point outside every room is listed too (a wall moved past it)', 'Not in a room – check where it goes' in E_)
    P_ = pdf_text(files['plumb'][2])
    check('plumber: water, drains and heating plans, the manifold, the floor heating zones and the check', 'Water, drains and heating · Begane grond' in P_ and 'Floor heating zones and the check' in P_ and sum(1 for x in P_ if x.startswith('Floor heating manifold')) >= q['manifold'] >= 1 and not any('sockets in' in x for x in P_))
    K_ = pdf_text(files['kitchen'][2])
    check('kitchen fitter: the top view, the parts list (the worktop as long as in the app), the connections', 'Kitchen parts list' in K_ and 'Worktop piece' in K_ and all(w in K_ for w in q['top']) and 'Connection points in the kitchen' in K_, q['top'])
    A_ = pdf_text(files['paint'][2])
    check('painter: walls, ceilings and floors per room, paint and skirting as the quantities count them', 'Per room' in A_ and q['skirt'] in A_ and all(x in A_ for x in q['paint']) and not any(x.startswith('Wall tiles') for x in A_), (q['skirt'], q['paint'][:3]))

    # a note and a task-board step marked for a trade go on his sheet
    pg.evaluate("() => window.__hp.app.setMode('view')"); pg.wait_for_timeout(600)
    pg.evaluate("() => { const a = window.__hp.app; a.addRoomNote(a.shownVersion().plan.rooms.find(r => r.name === 'Badkamer')); }"); pg.wait_for_timeout(600)
    pg.fill('#f-note-text', 'Niche above the bath: tiles all round'); pg.wait_for_timeout(300)
    check('a note has "For a trade", "No trade" to start with', pg.is_visible('#f-note-trade') and pg.eval_on_selector('#f-note-trade', 'e => e.value') == '')
    pg.select_option('#f-note-trade', 'tiler'); pg.wait_for_timeout(400)
    n = pg.evaluate("() => window.__hp.app.project.notes.find(n => (n.text || '').startsWith('Niche'))")
    check('the note keeps its trade (an optional field)', n and n.get('trade') == 'tiler', n)
    pg.evaluate("() => { window.__hp.app.taskPhasesDialog(); }"); pg.wait_for_timeout(600)
    check('task board → Phases and steps: each step has a trade', pg.locator('.tp-trade').count() >= 10)
    pg.locator('.tp-trade').first.select_option('paint')
    pg.click('.scrim:last-child .dialog .btn.primary'); pg.wait_for_timeout(500)
    st = pg.evaluate("() => { const s = window.__hp.tasksOf(window.__hp.app.project).phases[0].steps[0]; return [s.name, s.trade]; }")
    check('the step keeps its trade', st[1] == 'paint', st)
    two = {t: d for t, n2, k, d in build(pg, {'trades': ['tiler', 'paint']})}
    check('the note is on the tiler\'s sheet, not on the painter\'s', any('Niche above the bath' in x for x in pdf_text(two['tiler'])) and not any('Niche above the bath' in x for x in pdf_text(two['paint'])))
    check('the step is on the painter\'s sheet', any(st[0] in x for x in pdf_text(two['paint'])) and 'Your steps on the task board' in pdf_text(two['paint']), st[0])
    # rooms picked by hand, one PDF for all, without wall views
    one = build(pg, {'trades': ['tiler', 'kitchen'], 'rooms': 'pick', 'pick': pg.evaluate("() => window.__hp.app.shownVersion().plan.rooms.filter(r => r.name === 'Keuken').map(r => r.id)"), 'files': 'one', 'walls': False})
    tx = pdf_text(one[0][3]) if one else []
    check('one PDF for two trades, only the room picked, no wall views', len(one) == 1 and one[0][0] == 'all' and '_trades_' in one[0][1] and 'Tiler' in tx and 'Kitchen fitter' in tx and 'Begane grond: Keuken' in tx and not any('· Wall ' in x for x in tx) and not any('Badkamer' in x for x in tx), one and (one[0][1], one[0][2]))
    # the Original: nothing for the wall builder
    o = build(pg, {'trades': ['walls'], 'verId': pg.evaluate("() => window.__hp.app.project.versions.find(v => v.kind === 'original').id")})
    check('the Original: "no changes to make"', 'This is the Original: there are no changes to make.' in pdf_text(o[0][3]) and o[0][2] == 2, o[0][2])
    # also from the top bar's Export window
    pg.evaluate("() => window.__hp.app.setMode('build')"); pg.wait_for_timeout(500)
    pg.click('#btn-share'); pg.wait_for_selector('#btn-export-trades')
    pg.click('#btn-export-trades'); pg.wait_for_timeout(800)
    check('Export → Sheets for a trade… opens the same window', pg.is_visible('#tr-make') and not pg.is_visible('#btn-export-trades'))
    pg.click('.scrim:last-child .dialog .dlg-head button[aria-label="Close"]'); pg.wait_for_timeout(400)
    check('no page errors', not pg.errors, pg.errors)
    b.close()

    # Dutch builder words on the sheet
    b, pg = open_app(p)
    pg.goto(BASE + '?lang=nl'); pg.wait_for_timeout(1500)
    open_example(pg)
    nl = build(pg, {'trades': ['tiler']})
    tx = pdf_text(nl[0][3])
    check('in Dutch: Tegelzetter, "Gepland – controleer op de bouw", Tegellijm', 'Tegelzetter' in tx and any(x.startswith('Gepland – controleer op de bouw') for x in tx) and 'Tegellijm (schatting)' in tx and '_tegelzetter_' in nl[0][1], nl[0][1])
    b.close()

    b, pg = open_app(p, phone=True, theme='dark', init=[os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'fake-share.js')])
    open_example(pg)
    pg.tap('#btn-menu'); pg.wait_for_timeout(400)
    pg.tap('.menu button:has-text("Sheets for a trade")'); pg.wait_for_timeout(600)
    check('phone: the window opens', pg.is_visible('#tr-make'))
    pg.tap('#tr-rooms button[data-k="pick"]'); pg.wait_for_timeout(300)
    check('phone: picking rooms shows the rooms', pg.locator('#tr-room-list input').count() >= 10)
    pg.tap('#tr-room-list label:has(span:text-is("Keuken"))'); pg.tap('#tr-kitchen')
    pg.tap('#tr-files button[data-k="one"]')
    vw = pg.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth, Math.max(...[...document.querySelectorAll('#trade-sheet *')].map(e => e.getBoundingClientRect().right))]")
    check('phone: nothing sticks out sideways', vw[0] <= vw[1] and vw[2] <= vw[1] + 1, vw)
    with pg.expect_download(timeout=300000) as dl:
        pg.tap('#tr-make')
    check('phone: one PDF for the kitchen fitter', dl.value.suggested_filename.endswith('.pdf') and '_trades_' in dl.value.suggested_filename, dl.value.suggested_filename)
    pg.wait_for_function("() => /Ready/.test(document.querySelector('#tr-status').textContent)")
    pg.screenshot(path=SHOTS + 'trades-phone-dark.png')
    pg.tap('#tr-share'); pg.wait_for_timeout(500)
    sh = pg.evaluate("() => window.__shared")
    check('phone: Share hands the PDF to the phone\'s share sheet', sh and len(sh) == 1 and sh[0][0].endswith('.pdf') and sh[0][1] == 'application/pdf' and sh[0][2] > 10000, sh)
    check('phone: no page errors', not pg.errors, pg.errors)
    b.close()

    # (found while testing this task on GitHub's slow runners: on a slow phone, closing a menu brings the bars back a
    # moment later, and their small shift of the plan cancelled the Home view glide – the plan stayed where it was)
    b, pg = open_app(p, phone=True, theme='dark')
    pg.context.new_cdp_session(pg).send('Emulation.setCPUThrottlingRate', {'rate': 4})
    open_example(pg); pg.wait_for_timeout(1500)
    v0 = pg.evaluate("() => { const v = window.__hp.app.panes[0].view; v.cam.ty += 300; v.applyCam(); return v.cam.ty; }")
    pg.tap('#btn-display'); pg.wait_for_selector('body > .menu .mi')
    pg.locator('body > .menu .mi:has-text("Home view")').first.tap()
    pg.wait_for_timeout(4000)   # (the glide and the bars coming back)
    # where the glide ended against where Home view puts the plan with the bars as they are now
    ty, want = pg.evaluate("() => { const v = window.__hp.app.panes[0].view, ty = v.cam.ty; v.fit(36, false); return [ty, v.cam.ty]; }")
    check('slow phone: Show → Home view brings the plan back, also when the bars come back meanwhile', abs(ty - v0) > 5 and abs(ty - want) < 2, (ty, want, v0))
    b.close()
sys.exit(summary())
