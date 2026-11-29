"""Task 0065 (I30): the sample board of a room. Room details → Samples → Sample board: per finish (floor, walls,
tiles, ceiling, kitchen, other) the app's own colour / material beside the photos of the samples (name, code, shop,
link, price, note, chosen / maybe / no); Add sample (PC: a file picker; phone: Take photo with the camera, From the
gallery), edit, delete (asks first); full screen for the shop (arrows, swipe); a small 3D picture of the room made on
demand (≤ 640 px); the board as a picture and as a PDF; the overview of every room's board (Fit-out → Sample boards)
with a PDF of all; an older house opens without them; kept by export → import, merge and the viewer copy (without
prices, read-only). PC (light) and phone (dark)."""
# covers: #f-samples, #sb-add, #sb-camera, #sb-gallery, #sb-shop, #sb-pdf, #sb-share, #sb-pic-make, #btn-samples, #sb-all-pdf
# covers: #sb-f-pick, #sb-f-camera, #sb-f-gallery, #sb-f-nophoto, #sb-f-for, #sb-f-name, #sb-f-code, #sb-f-shop, #sb-f-link, #sb-f-price, #sb-f-note
# covers: btn:Add sample, btn:Sample board, btn:Sample boards, btn:PDF of all boards, btn:Picture to share, btn:Full screen (in the shop), btn:Make 3D picture
from common import *
import re, tempfile, json, base64

FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures') + os.sep
tmp = tempfile.mkdtemp()
SELROOM = "(n) => { const a = window.__hp.app; const r = a.shownVersion().plan.rooms.find(r => r.name === n); a.select({ type: 'room', id: r.id, storey: r.storey }); }"
SAMPLES = "() => JSON.parse(JSON.stringify(window.__hp.app.project.samples || []))"
TOP = "#sheet-root > .scrim:last-child .dialog"


def big_picture(pg, path, w=4000, h=3000):
    """a large photo (as from a phone camera), made in the page"""
    b64 = pg.evaluate("""([w, h]) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
      const gr = g.createLinearGradient(0, 0, w, h); gr.addColorStop(0, '#c96'); gr.addColorStop(1, '#69c'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
      return c.toDataURL('image/jpeg', 0.9).split(',')[1]; }""", [w, h])
    open(path, 'wb').write(base64.b64decode(b64))


BIG = os.path.join(tmp, 'sample-big.jpg')


def open_board(pg, room, phone=False):
    pg.evaluate(SELROOM, room); pg.wait_for_timeout(700)
    pg.locator('#f-samples').scroll_into_view_if_needed()
    (pg.tap if phone else pg.click)('#f-samples')
    pg.wait_for_selector('.sb-board .sb-group', timeout=10000); pg.wait_for_timeout(300)


def close_top(pg, phone=False):
    (pg.tap if phone else pg.click)(TOP + ' .dlg-foot button:has-text("Close")'); pg.wait_for_timeout(500)


def pick_photo(pg, sel, path, phone=False):
    with pg.expect_file_chooser() as fc:
        (pg.tap if phone else pg.click)(sel)
    fc.value.set_files(path)
    pg.wait_for_selector(TOP + ' .sb-f-photo img', timeout=30000)


def pdf_pages(path):
    data = open(path, 'rb').read()
    return len(re.findall(rb'/Type\s*/Page[^s]', data)), data.count(b'/Subtype /Image')


def pic_stats(pg, sel):
    """size and how much the picture varies (a blank picture: 0)"""
    return pg.evaluate("""(sel) => { const im = document.querySelector(sel); if (!im || !im.naturalWidth) return null; const c = document.createElement('canvas');
      c.width = im.naturalWidth; c.height = im.naturalHeight; const g = c.getContext('2d'); g.drawImage(im, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data;
      let s = 0, s2 = 0, n = 0; for (let i = 0; i < d.length; i += 16) { const v = (d[i] + d[i + 1] + d[i + 2]) / 3; s += v; s2 += v * v; n++; }
      const m = s / n; return { w: c.width, h: c.height, mean: m, sd: Math.sqrt(Math.max(0, s2 / n - m * m)) }; }""", sel)


with sync_playwright() as p:
    b, pg = open_app(p)
    open_example(pg)
    big_picture(pg, BIG)
    pg.click('#display-toggle button[data-mode="plan"]'); pg.wait_for_timeout(800)
    check('an older house has no samples at all (nothing added on opening)', pg.evaluate("() => { const p = window.__hp.app.project; return p.samples === undefined && p.samplePics === undefined; }"))
    # room details: the Samples group
    pg.evaluate(SELROOM, 'Keuken'); pg.wait_for_timeout(700)
    check('room details: a Samples group with its chip in the jump row', pg.locator('.jump-sec[data-jump="samples"]').count() == 1 and pg.locator('.jump-chip[data-jump="samples"]').count() == 1)
    check('… “No samples yet” and the Sample board button', 'No samples yet' in pg.inner_text('#sb-count') and pg.locator('#f-samples').count() == 1)
    open_board(pg, 'Keuken')
    groups = pg.evaluate("() => [...document.querySelectorAll('.sb-group')].map(g => g.dataset.for)")
    check('the board: floor, walls and ceiling always (the finishes the room has)', all(k in groups for k in ('floor', 'walls', 'ceiling')), groups)
    app_walls = pg.evaluate("() => { const a = window.__hp.app, r = a.shownVersion().plan.rooms.find(r => r.name === 'Keuken'); return window.__hp.appFinishOf(a, a.shownVersion().plan, r, 'walls')[0]; }")
    sw = pg.evaluate("() => getComputedStyle(document.querySelector('.sb-group[data-for=walls] .sb-app .mini-sw')).backgroundColor")
    check('… “In the app:” the walls’ own colour beside them', app_walls and sw.startswith('rgb') and pg.locator('.sb-group[data-for=walls] .sb-app').count() == 1, (app_walls, sw))
    kit = pg.evaluate("() => { const a = window.__hp.app, r = a.shownVersion().plan.rooms.find(r => r.name === 'Keuken'); return window.__hp.appFinishOf(a, a.shownVersion().plan, r, 'kitchen').length; }")
    check('… a kitchen in the room: the Kitchen group with its fronts and worktop', (kit == 2) == (pg.locator('.sb-group[data-for=kitchen] .sb-fin').count() == 2), kit)
    check('… no 3D picture yet; Make 3D picture, Add sample (PC)', pg.locator('#sb-pic-make').count() == 1 and pg.locator('#sb-add').count() == 1 and pg.locator('.sb-pic img').count() == 0)
    # add a sample with a photo: a paint card for the walls, chosen
    pg.click('#sb-add'); pg.wait_for_selector(TOP + ' #sb-f-name')
    check('Add sample: the form (photo, sample of, status, name, code, shop, link, price, note)', all(pg.locator(TOP + ' ' + s).count() == 1 for s in ('#sb-f-pick', '#sb-f-for', '#sb-f-status', '#sb-f-name', '#sb-f-code', '#sb-f-shop', '#sb-f-link', '#sb-f-price', '#sb-f-note')))
    with pg.expect_file_chooser() as fc:
        pg.click(TOP + ' #sb-f-pick')
    check('… the PC picker takes a picture, no camera', pg.evaluate("() => { const i = document.querySelector('input.wp-input'); return !!i && i.accept === 'image/*' && !i.hasAttribute('capture'); }"))
    fc.value.set_files(BIG)
    pg.wait_for_selector(TOP + ' .sb-f-photo img', timeout=30000)
    pg.select_option(TOP + ' #sb-f-for', 'walls')
    pg.click(TOP + ' #sb-f-status button[data-st="chosen"]')
    pg.fill(TOP + ' #sb-f-name', 'Flexa Strak in de Lak')
    pg.fill(TOP + ' #sb-f-code', 'RAL 9010')
    pg.fill(TOP + ' #sb-f-shop', 'Verfwinkel Centrum')
    pg.fill(TOP + ' #sb-f-link', 'https://example.com/ral9010')
    pg.fill(TOP + ' #sb-f-price', '24,95')
    pg.fill(TOP + ' #sb-f-note', 'matt, 2,5 l')
    pg.screenshot(path=SHOTS + 'samples-form-pc.png')
    pg.click(TOP + ' .dlg-foot .primary')
    pg.wait_for_function("() => (window.__hp.app.project.samples || []).length === 1", timeout=10000); pg.wait_for_timeout(600)
    s = pg.evaluate(SAMPLES)[0]
    room_id = pg.evaluate("() => window.__hp.app.shownVersion().plan.rooms.find(r => r.name === 'Keuken').id")
    check('saved with the house: room, walls, chosen, name, code, shop, link, price 24.95, note', s['room'] == room_id and s['for'] == 'walls' and s['status'] == 'chosen' and s['name'] == 'Flexa Strak in de Lak'
          and s['code'] == 'RAL 9010' and s['shop'] == 'Verfwinkel Centrum' and s['link'] == 'https://example.com/ral9010' and s['price'] == 24.95 and s['note'] == 'matt, 2,5 l', s)
    sz = pg.evaluate("(s) => { const a = window.__hp.Assets.get(s.photo), t = window.__hp.Assets.get(s.thumb); return [a.w, a.h, t.w, t.h, a.url.slice(0, 15)]; }", s)
    check('… the 4000 × 3000 photo made smaller (1600 × 1200 JPEG) with a thumbnail ≤ 320 px', sz[0] == 1600 and sz[1] == 1200 and max(sz[2], sz[3]) <= 320 and sz[4] == 'data:image/jpeg', sz)
    tile = pg.locator('.sb-group[data-for=walls] .sb-tile')
    check('the board: the sample under Walls with its photo, code, shop, price, link and “Chosen”', tile.count() == 1 and tile.locator('img').count() == 1 and 'RAL 9010' in tile.inner_text()
          and 'Verfwinkel' in tile.inner_text() and '24,95' in tile.inner_text() and 'Chosen' in tile.inner_text() and tile.locator('a.sb-link[target=_blank]').count() == 1)
    # a second one: a floor sample without a photo, "no"
    pg.click('#sb-add'); pg.wait_for_selector(TOP + ' #sb-f-name')
    check('… a new sample is for the floor to start with, “maybe”', pg.input_value(TOP + ' #sb-f-for') == 'floor' and pg.get_attribute(TOP + ' #sb-f-status button[data-st=maybe]', 'aria-checked') == 'true')
    pg.click(TOP + ' #sb-f-status button[data-st="no"]')
    pg.fill(TOP + ' #sb-f-name', 'Eiken visgraat')
    pg.fill(TOP + ' #sb-f-price', 'abc')
    pg.click(TOP + ' .dlg-foot .primary')
    pg.wait_for_function("() => (window.__hp.app.project.samples || []).length === 2", timeout=10000); pg.wait_for_timeout(500)
    s2 = [x for x in pg.evaluate(SAMPLES) if x['name'] == 'Eiken visgraat'][0]
    check('a sample without a photo; a price that is no number is left empty', s2['photo'] is None and s2['price'] is None and s2['status'] == 'no', s2)
    check('… shown under Floor, greyed (“No”)', pg.locator('.sb-group[data-for=floor] .sb-tile.st-no').count() == 1)
    # edit: no → maybe, add a photo, then take it away again
    pg.locator('.sb-group[data-for=floor] .sb-edit').click(); pg.wait_for_selector(TOP + ' #sb-f-name')
    check('Edit: the form with its values and Delete', pg.input_value(TOP + ' #sb-f-name') == 'Eiken visgraat' and pg.locator(TOP + ' .dlg-foot .danger').count() == 1)
    pg.click(TOP + ' #sb-f-status button[data-st="maybe"]')
    pick_photo(pg, TOP + ' #sb-f-pick', FX + 'sample-plank.jpg')
    pg.click(TOP + ' .dlg-foot .primary'); pg.wait_for_timeout(700)
    s2 = [x for x in pg.evaluate(SAMPLES) if x['name'] == 'Eiken visgraat'][0]
    check('… changed: maybe, with a photo now', s2['status'] == 'maybe' and s2['photo'] and pg.locator('.sb-group[data-for=floor] .sb-tile img').count() == 1, s2)
    # full screen (the shop)
    pg.locator('.sb-group[data-for=walls] .sb-photo').click(); pg.wait_for_selector('.sb-viewer .sb-big')
    pg.wait_for_function("() => document.querySelector('.sb-viewer .sb-big').naturalWidth > 0")
    check('tap a photo: full screen, the name and code big, “In the app:” the walls’ colour beside it', 'Flexa' in pg.inner_text('.sb-viewer .sb-vname') and 'RAL 9010' in pg.inner_text('.sb-viewer .sb-vcode')
          and pg.locator('.sb-viewer .sb-app .mini-sw').count() >= 1)
    check('… the big photo, not the thumbnail', pg.evaluate("() => document.querySelector('.sb-viewer .sb-big').naturalWidth") == 1600)
    n_ph = pg.evaluate("() => document.querySelector('.sb-vcount').textContent")
    pg.keyboard.press('ArrowLeft'); pg.wait_for_timeout(400)
    check('… arrows between the samples with photos (2: floor first, walls second)', n_ph == '2 / 2' and '1 / 2' in pg.inner_text('.sb-vcount') and 'Eiken' in pg.inner_text('.sb-vname'), n_ph)
    box = pg.locator('.sb-stage').bounding_box()
    pg.mouse.move(box['x'] + box['width'] * 0.8, box['y'] + box['height'] / 2); pg.mouse.down()
    pg.mouse.move(box['x'] + box['width'] * 0.2, box['y'] + box['height'] / 2, steps=5); pg.mouse.up(); pg.wait_for_timeout(400)
    check('… swipe to the left: the next one', '2 / 2' in pg.inner_text('.sb-vcount'))
    close_top(pg)
    pg.click('#sb-shop'); pg.wait_for_selector('.sb-viewer .sb-big')
    check('Full screen (in the shop): the samples with photos, from the first', '1 / 2' in pg.inner_text('.sb-vcount'))
    pg.screenshot(path=SHOTS + 'samples-viewer-pc.png')
    close_top(pg)
    # the 3D picture
    pg.click('#sb-pic-make')
    pg.wait_for_function("() => (window.__hp.app.project.samplePics || []).length === 1", timeout=90000)
    pg.wait_for_selector('.sb-pic img.sb-pic-img', timeout=10000)
    pg.wait_for_function("() => document.querySelector('.sb-pic img').naturalWidth > 0", timeout=10000)
    st = pic_stats(pg, '.sb-pic img')
    sp = pg.evaluate("() => window.__hp.app.project.samplePics[0]")
    check('Make 3D picture: one picture kept with the house (≤ 640 px, the version named)', st and st['w'] <= 640 and sp['room'] == room_id and sp['versionName'], (st, sp))
    check('… a real picture of the room (not blank, not black)', st and st['sd'] > 8 and 20 < st['mean'] < 245, st)
    pg.screenshot(path=SHOTS + 'samples-board-pc.png')
    pg.click('#sb-pic-make')
    pg.wait_for_function("(at) => { const s = window.__hp.app.project.samplePics || []; return s.length === 1 && s[0].at > at; }", arg=sp['at'], timeout=90000)
    check('Make it again: still one picture for the room', len(pg.evaluate("() => window.__hp.app.project.samplePics")) == 1)
    # the board as a picture and a PDF
    with pg.expect_download(timeout=60000) as dl:
        pg.click('#sb-share')
    path = os.path.join(SHOTS, 'samples-board.jpg'); dl.value.save_as(path)
    data = open(path, 'rb').read()
    check('Picture to share (PC: saved): a JPEG of the board', data[:2] == b'\xff\xd8' and len(data) > 30000 and dl.value.suggested_filename.endswith('.jpg'), (len(data), dl.value.suggested_filename))
    with pg.expect_download(timeout=60000) as dl:
        pg.click('#sb-pdf')
    path = os.path.join(SHOTS, 'samples-board.pdf'); dl.value.save_as(path)
    pages, imgs = pdf_pages(path)
    check('PDF: one A4 page for the room’s board', pages == 1 and imgs == 1, (pages, imgs))
    close_top(pg)
    # room details: the count and the thumbnails
    pg.wait_for_timeout(500)
    check('room details now: “Samples: 2 · chosen: 1” and two small photos', 'Samples: 2 · chosen: 1' in pg.inner_text('#sb-count') and pg.locator('.sb-sec .sb-mini-th').count() == 2, pg.inner_text('#sb-count'))
    # undo takes the last change back
    n_before = len(pg.evaluate(SAMPLES))
    # the overview: Fit-out → Sample boards
    pg.evaluate("() => window.__hp.app.select(null)"); pg.wait_for_timeout(600)
    pg.locator('#btn-samples').scroll_into_view_if_needed(); pg.click('#btn-samples'); pg.wait_for_selector('.sb-overview .sb-room')
    n_rooms = pg.evaluate("() => window.__hp.app.shownVersion().plan.rooms.filter(r => r.poly && r.poly.length >= 3).length")
    check('Sample boards: every room listed, the kitchen with its count and photos', pg.locator('.sb-room').count() == n_rooms and pg.locator(f'.sb-room[data-room="{room_id}"] img').count() == 2
          and 'chosen: 1' in pg.inner_text(f'.sb-room[data-room="{room_id}"]'), (pg.locator('.sb-room').count(), n_rooms))
    check('… rooms without samples say so', pg.locator('.sb-room.empty').count() == n_rooms - 1)
    pg.screenshot(path=SHOTS + 'samples-overview-pc.png')
    with pg.expect_download(timeout=60000) as dl:
        pg.click('#sb-all-pdf')
    path = os.path.join(SHOTS, 'samples-all.pdf'); dl.value.save_as(path)
    check('… PDF of all boards: a page per room with samples', pdf_pages(path)[0] == 1)
    pg.click(f'.sb-room[data-room="{room_id}"]'); pg.wait_for_selector('.sb-board .sb-group')
    check('… a room opens its board', pg.locator('.sb-board').get_attribute('data-room') == room_id)
    close_top(pg); close_top(pg)
    # delete (asks first)
    open_board(pg, 'Keuken')
    pg.locator('.sb-group[data-for=floor] .sb-edit').click(); pg.wait_for_selector(TOP + ' .dlg-foot .danger')
    pg.click(TOP + ' .dlg-foot .danger'); pg.wait_for_timeout(400)
    check('Delete asks first', 'Eiken visgraat' in pg.inner_text(TOP))
    pg.click(TOP + ' .dlg-foot button:has-text("Cancel")'); pg.wait_for_timeout(400)
    check('… Cancel: nothing deleted', len(pg.evaluate(SAMPLES)) == 2)
    pg.locator('.sb-group[data-for=floor] .sb-edit').click(); pg.wait_for_selector(TOP + ' .dlg-foot .danger')
    pg.click(TOP + ' .dlg-foot .danger'); pg.wait_for_timeout(400)
    pg.click(TOP + ' .dlg-foot .danger'); pg.wait_for_timeout(700)
    check('… confirmed: one sample left, gone from the board', len(pg.evaluate(SAMPLES)) == 1 and pg.locator('.sb-group[data-for=floor] .sb-tile').count() == 0)
    close_top(pg)
    pg.evaluate("() => window.__hp.app.undo()"); pg.wait_for_timeout(600)
    check('Undo brings the deleted sample back', len(pg.evaluate(SAMPLES)) == 2)
    # a new version and the Original show the same board (the samples belong to the house)
    pg.evaluate("() => { const a = window.__hp.app; a.createVersionFrom(a.shownVersion().id, 'Samples test'); }"); pg.wait_for_timeout(1000)
    open_board(pg, 'Keuken')
    check('a new version: the same samples on the kitchen’s board', pg.locator('.sb-tile').count() == 2)
    close_top(pg)
    # export → import
    exp = pg.evaluate("""async () => { const A = window.__hp.app; const d = JSON.parse(await A.buildExport([A.project], false)); const p = d.projects[0].project;
      const ids = (p.samples || []).flatMap(x => [x.photo, x.thumb]).filter(Boolean).concat((p.samplePics || []).map(x => x.asset));
      return { n: (p.samples || []).length, pics: (p.samplePics || []).length, ids: ids.length, assets: ids.every(id => d.assets[id] && d.assets[id].dataUrl) }; }""")
    check('export: the samples, the 3D picture and all their pictures are in the file', exp['n'] == 2 and exp['pics'] == 1 and exp['ids'] == 5 and exp['assets'], exp)
    imp = pg.evaluate("""async () => { const A = window.__hp.app; const d = JSON.parse(await A.buildExport([A.project], false));
      d.projects[0].project.id = 'p_samples_copy'; d.projects[0].project.name = 'Samples copy'; return JSON.stringify(d); }""")
    jf = os.path.join(tmp, 'copy.house.json'); open(jf, 'w').write(imp)
    with pg.expect_file_chooser() as fc:
        pg.evaluate("() => { window.__hp.app.importFlow(); }")
    fc.value.set_files(jf); pg.wait_for_timeout(3000)
    pg.evaluate("async () => { const A = window.__hp.app; if (A.project.id !== 'p_samples_copy') await A.openProject('p_samples_copy'); }"); pg.wait_for_timeout(2500)
    got = pg.evaluate("""() => { const p = window.__hp.app.project, A = window.__hp.Assets; return [p.id, (p.samples || []).length,
      (p.samples || []).every(x => !x.photo || (A.get(x.photo) && A.get(x.thumb))), (p.samplePics || []).every(x => A.get(x.asset))]; }""")
    check('import: the copy has the samples with their photos and the 3D picture', got == ['p_samples_copy', 2, True, True], got)
    # merge: their copy has one more sample and a changed one
    mc = pg.evaluate("""async () => { const A = window.__hp.app; const mine = JSON.parse(JSON.stringify(A.project)); const theirs = JSON.parse(JSON.stringify(A.project));
      theirs.samples.push({ ...theirs.samples[0], id: 'sm_theirs', name: 'Their tile', code: 'MOSA 216', created: Date.now() });
      theirs.samples[0].status = 'no';
      const ch = window.__hp.mergeChanges(mine, theirs); return ch.filter(c => c.group === window.__hp.t('Samples')).map(c => [c.label, c.tag, c.on]); }""")
    check('merge: a sample only in their copy (new, ticked) and one they changed', len(mc) == 2 and any(c[1] == 'new' and c[2] and 'Their tile' in c[0] for c in mc) and any(c[1] == 'changed' for c in mc), mc)
    odd = pg.evaluate("""async () => { const A = window.__hp.app, r = A.shownVersion().plan.rooms.find(r => r.name === 'Keuken');
      const p = JSON.parse(JSON.stringify(A.project)); p.samples.push({ id: 'sm_odd', room: r.id, for: 'later', status: 'odd', name: 'Odd' });
      return window.__hp.samplesOf(p, r.id).map(x => x.id).pop(); }""")
    check('a sample with a group this app does not know is listed last (shown under Other)', odd == 'sm_odd', odd)
    # the viewer copy: the samples come along, without prices; read-only there
    vc = pg.evaluate("""async () => { const A = window.__hp.app; A.project.samples.push({ id: 'sm_gone', room: 'r_gone', for: 'later', status: 'odd', name: 'Gone room' });
      const d = await A.buildViewerData(A.project, { from: 'Test', version: '__all', layout: '__all', notes: true, drawings: true });
      A.project.samples = A.project.samples.filter(x => x.id !== 'sm_gone');
      const p = d.projects[0].project; return [(p.samples || []).length, (p.samples || []).some(x => 'price' in x), (p.samples || []).every(x => !x.photo || d.assets[x.photo]), (p.samplePics || []).every(x => d.assets[x.asset]),
        (A.project.samples || []).some(x => x.price === 24.95)]; }""")
    check('viewer copy: the samples and pictures go along, without prices (yours keep theirs), not those of rooms outside the copy', vc == [2, False, True, True, True], vc)
    pg.evaluate("() => { window.__hp.app.project.viewer = { sourceId: 'x', from: 'Test' }; }")
    open_board(pg, 'Keuken')
    check('… in a viewer copy: the board to look at, no Add / Edit / Make 3D picture', pg.locator('.sb-tile').count() == 2 and pg.locator('#sb-add, #sb-camera, .sb-edit, #sb-pic-make').count() == 0 and pg.locator('#sb-shop').count() == 1)
    close_top(pg)
    pg.evaluate("() => { delete window.__hp.app.project.viewer; }")
    check('no page errors (PC)', not pg.errors, pg.errors[:3])
    b.close()

    # ───────── phone, dark ─────────
    b, pg = open_app(p, phone=True, theme='dark')
    open_example(pg)
    open_board(pg, 'Toilet', phone=True)
    check('phone: Take photo (camera) first, From the gallery second', pg.locator('#sb-camera').count() == 1 and pg.locator('#sb-gallery').count() == 1 and pg.locator('#sb-add').count() == 0)
    hb = pg.evaluate("() => [...document.querySelectorAll('.sb-acts .btn')].map(b => b.getBoundingClientRect().height)")
    check('… buttons big enough to tap', all(x >= 36 for x in hb), hb)
    pg.locator('#sb-camera').scroll_into_view_if_needed()
    with pg.expect_file_chooser() as fc:
        pg.tap('#sb-camera')
    cam = pg.evaluate("() => { const i = document.querySelector('input.wp-input'); return i && [i.getAttribute('capture'), i.multiple]; }")
    check('… Take photo opens the camera directly (capture = environment, one photo)', cam == ['environment', False], cam)
    fc.value.set_files(FX + 'sample-tile.jpg')
    pg.wait_for_selector(TOP + ' .sb-f-photo img', timeout=30000)
    check('… then the form with the photo in it, camera and gallery to take another', pg.locator(TOP + ' #sb-f-camera').count() == 1 and pg.locator(TOP + ' #sb-f-gallery').count() == 1 and pg.locator(TOP + ' #sb-f-nophoto').count() == 1)
    fit = pg.evaluate("(sel) => { const d = document.querySelector(sel).getBoundingClientRect(); return [d.left >= 0, d.right <= innerWidth + 1, document.documentElement.scrollWidth <= innerWidth + 1]; }", TOP)
    check('phone: the form fits the screen', all(fit), fit)
    pg.select_option(TOP + ' #sb-f-for', 'tiles')
    pg.fill(TOP + ' #sb-f-name', 'Wandtegel wit glans 20 × 25')
    pg.fill(TOP + ' #sb-f-code', 'Art. 1234567')
    pg.screenshot(path=SHOTS + 'samples-form-phone.png')
    pg.tap(TOP + ' .dlg-foot .primary')
    pg.wait_for_function("() => (window.__hp.app.project.samples || []).length === 1", timeout=10000); pg.wait_for_timeout(600)
    check('phone: the sample on the board, under Tiles', pg.locator('.sb-group[data-for=tiles] .sb-tile img').count() == 1)
    fit = pg.evaluate("(sel) => { const d = document.querySelector(sel).getBoundingClientRect(), t = [...document.querySelectorAll('.sb-tile')].map(x => x.getBoundingClientRect()); return [d.left >= 0, d.right <= innerWidth + 1, document.documentElement.scrollWidth <= innerWidth + 1, t.every(r => r.right <= innerWidth + 1)]; }", TOP)
    check('phone: the board fits the screen', all(fit), fit)
    pg.locator('.sb-group[data-for=tiles]').scroll_into_view_if_needed()
    pg.screenshot(path=SHOTS + 'samples-board-phone.png')
    # the gallery button also works: a second sample
    with pg.expect_file_chooser() as fc:
        pg.tap('#sb-gallery')
    check('… From the gallery: no camera', pg.evaluate("() => { const i = document.querySelector('input.wp-input'); return !!i && !i.hasAttribute('capture'); }"))
    fc.value.set_files(FX + 'sample-worktop.jpg')
    pg.wait_for_selector(TOP + ' .sb-f-photo img', timeout=30000)
    pg.fill(TOP + ' #sb-f-name', 'Kraan chroom')
    pg.select_option(TOP + ' #sb-f-for', 'other')
    pg.tap(TOP + ' .dlg-foot .primary')
    pg.wait_for_function("() => (window.__hp.app.project.samples || []).length === 2", timeout=10000); pg.wait_for_timeout(600)
    pg.locator('#sb-shop').scroll_into_view_if_needed(); pg.tap('#sb-shop'); pg.wait_for_selector('.sb-viewer .sb-big')
    pg.wait_for_function("() => document.querySelector('.sb-viewer .sb-big').naturalWidth > 0")
    fit = pg.evaluate("() => { const d = document.querySelector('#sheet-root > .scrim:last-child .dialog').getBoundingClientRect(), i = document.querySelector('.sb-big').getBoundingClientRect(); return [d.left >= 0, d.right <= innerWidth + 1, i.width > 250, i.bottom <= innerHeight + 1]; }")
    check('phone: full screen in the shop – the photo wide and on the screen', all(fit), fit)
    check('… the code big under it', 'Art. 1234567' in pg.inner_text('.sb-viewer') or 'Kraan' in pg.inner_text('.sb-viewer'))
    pg.screenshot(path=SHOTS + 'samples-shop-phone.png')
    close_top(pg, True); close_top(pg, True)
    # Dutch words on the phone
    pg.evaluate("async () => { await window.__hp.loadLangs(); window.__hp.setLang('nl'); }")
    pg.evaluate(SELROOM, 'Toilet'); pg.evaluate("() => window.__hp.app.renderInspector()"); pg.wait_for_timeout(700)
    check('phone in Dutch: “Stalenbord” and the count', 'Stalenbord' in pg.inner_text('#f-samples') and 'Stalen: 2' in pg.inner_text('#sb-count'), pg.inner_text('#sb-count'))
    check('phone: no page errors', not pg.errors, pg.errors[:3])
    b.close()
sys.exit(summary())
