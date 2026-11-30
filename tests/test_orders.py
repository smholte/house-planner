"""Orders (task 0063): one list of everything to buy for the fit-out – from the quantities (rounded to buckets, rolls,
packs), the furniture shopping list and the kitchen parts list, plus the budget's own items – with shop, link, price,
to order → ordered → delivered → paid (one tap, with dates), the rooms and the task-board step each line is needed for
and so its "needed by" date; filters (to order this week, per shop, per room), an amount changed by hand that stays
when the quantities change (the difference shown), leave out, CSV and print; the state kept on the budget item and the
piece's shop (no second budget), in the house file, in a merge, and the viewer copy without prices; Dutch; phone dark."""
from common import *

LINES = "() => window.__hp.app.orderLines().map(L => ({ key: L.key, kind: L.kind, name: L.name, state: L.state, qty: L.qty, base: L.base, buy: L.buy, pack: L.pack, unit: L.unit, rids: L.rids, needBy: L.needBy, needFrom: L.needFrom, step: L.stepInfo ? L.stepInfo.s.id : null, store: L.store, total: L.total, hand: L.hand, was: L.was, dates: L.dates, item: L.it ? L.it.id : null }))"
LINE = "(k) => { const L = window.__hp.app.orderLines().find(x => x.key === k); return L ? { state: L.state, qty: L.qty, base: L.base, buy: L.buy, pack: L.pack, needBy: L.needBy, store: L.store, total: L.total, hand: L.hand, was: L.was, dates: L.dates, item: L.it ? L.it.id : null, price: L.price } : null; }"
ITEM = "(k) => { const b = window.__hp.app.project.budget; return b ? b.items.find(i => i.mat === k || i.src === k) || null : null; }"
TODAY = "() => { const d = new Date(), p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; }"
ROW = lambda k: f'.ord-line[data-key="{k}"]'

def open_orders(pg, tap=False):
    if pg.is_visible('#btn-orders'):
        (pg.tap if tap else pg.click)('#btn-orders')
    else:
        pg.evaluate("() => window.__hp.app.ordersSheet()")
    pg.wait_for_selector('#ord-list'); pg.wait_for_timeout(300)

def close_top(pg):
    pg.click('.scrim:last-child .dlg-head button[aria-label="Close"]')
    pg.wait_for_timeout(400)

def line_open(pg, sel):
    "open a line's dialog and wait for its first field to have the focus (the dialog gives it after 30 ms: typing before that lands in the wrong field on a slow runner)"
    pg.wait_for_function("() => { const d = document.querySelectorAll('#sheet-root .scrim'); const a = document.activeElement; return d.length && d[d.length - 1].contains(a) && /INPUT|TEXTAREA|SELECT/.test(a.tagName); }")

def save_line(pg):
    pg.click('.scrim:last-child .dialog .dlg-foot .btn.primary:has-text("Save")'); pg.wait_for_timeout(600)

with sync_playwright() as p:
    b, pg = open_app(p)
    open_example(pg)
    pg.click('#display-toggle button[data-mode="plan"]'); pg.wait_for_timeout(600)
    today = pg.evaluate(TODAY)
    # covers: #btn-orders
    open_orders(pg)
    L = pg.evaluate(LINES)
    kinds = {k: [x for x in L if x['kind'] == k] for k in ('mat', 'furn', 'kit', 'own')}
    nfurn = pg.evaluate("() => window.__hp.app.activeLayout().items.length")
    nmat = pg.evaluate("() => window.__hp.houseQuantities(window.__hp.app.project, window.__hp.app.shownVersion().plan).materials.length")
    check('one list: every material of the quantities, every piece of the shopping list, the kitchen parts', len(kinds['mat']) == nmat and len(kinds['furn']) == nfurn and len(kinds['kit']) >= 1, (len(kinds['mat']), nmat, len(kinds['furn']), nfurn, len(kinds['kit'])))
    check('a line per thing on screen', pg.evaluate("() => document.querySelectorAll('.ord-line').length") == len([x for x in L if x['state'] != 'out']))
    kparts = [x['name'] for x in kinds['kit']]
    check('kitchen: appliances, sink, tap and the worktop from the parts list', any(n.startswith('Sink') for n in kparts) and any(n.startswith('Worktop piece') for n in kparts) and any(n.startswith('Hob') for n in kparts), kparts)
    paint = next(x for x in kinds['mat'] if x['key'].startswith('m|paint|'))
    check('paint in buckets of 2.5 L, rounded up', paint['pack'] == 2.5 and paint['buy'] == -(-paint['qty'] // 2.5) and paint['buy'] * 2.5 >= paint['qty'], paint)
    check('paint: its rooms and the step "First topcoat" of the work schedule', len(paint['rids']) >= 1 and paint['step'] == 'ph4s1', paint)
    tiles = next((x for x in kinds['mat'] if x['key'].startswith('m|tiles|')), None)
    check('tiles counted whole (no pack on top)', tiles is None or (tiles['pack'] == 0 and tiles['buy'] == int(tiles['buy'])), tiles)
    # one tap: to order → ordered → delivered → paid, with the dates, on the budget item (made the first time)
    pk = paint['key'][2:]
    had_item = pg.evaluate(ITEM, pk) is not None
    n_ord = int(pg.inner_text('#ord-n-ordered'))
    pg.click(ROW(paint['key']) + ' .ord-state'); pg.wait_for_timeout(500)
    it = pg.evaluate(ITEM, pk)
    check('one tap: ordered, today\'s date, kept on a budget item with the material key', it and it['status'] == 'ordered' and it['dates'] == {'ordered': today} and it['mat'] == pk and it['pack'] == 2.5, (had_item, it))
    check('the button says Ordered', pg.inner_text(ROW(paint['key']) + ' .ord-state') == 'Ordered' and int(pg.inner_text('#ord-n-ordered')) == n_ord + 1)
    pg.click(ROW(paint['key']) + ' .ord-state'); pg.wait_for_timeout(400)
    pg.click(ROW(paint['key']) + ' .ord-state'); pg.wait_for_timeout(400)
    it = pg.evaluate(ITEM, pk)
    check('delivered, then paid: a date for each', it['status'] == 'paid' and set(it['dates']) == {'ordered', 'delivered', 'paid'}, it)
    pg.click(ROW(paint['key']) + ' .ord-state'); pg.wait_for_timeout(400)
    it = pg.evaluate(ITEM, pk)
    check('once more: back to "to order", the dates go', it['status'] == 'planned' and not it.get('dates'), it)
    # the line itself: shop, link, price per bucket, status and the dates by hand
    pg.click(ROW(paint['key']) + ' .ord-main'); line_open(pg, None); pg.wait_for_timeout(300)
    pg.fill('#ol-store', 'Verfwinkel'); pg.fill('#ol-link', 'https://example.com/sigma'); pg.fill('#ol-price', '64,50')
    # covers: [data-act=orders-line-status], [data-act=orders-status], [data-act=orders-line], [data-act=orders-figure]
    pg.click('#ol-status button[data-k="delivered"]')
    pg.fill('#ol-d-ordered', '2026-11-02')
    save_line(pg)
    it = pg.evaluate(ITEM, pk); ln = pg.evaluate(LINE, paint['key'])
    check('the line: shop, link, price per bucket, delivered, the dates', it['store'] == 'Verfwinkel' and it['link'].startswith('https://') and it['price'] == 64.5 and it['status'] == 'delivered' and it['dates'].get('ordered') == '2026-11-02' and it['dates'].get('delivered') == today, it)
    check('total = buckets × price', near(ln['total'], ln['buy'] * 64.5, 0.001), ln)
    B = pg.evaluate("(id) => { const a = window.__hp.app; const R = window.__hp.budgetFor(a.project, a.shownVersion()); for (const c of R.cats) for (const l of c.lines) if (l.it && l.it.id === id) return l; return null; }", it['id'])
    check('the budget has the same line and amount (no second budget)', B and near(B['total'], ln['total'], 0.001) and B['qty'] == ln['buy'], (B, ln))
    # an amount by hand stays when the quantities change, and the difference shows
    pg.click(ROW(paint['key']) + ' .ord-main'); line_open(pg, None)
    pg.fill('#ol-qty', '20'); save_line(pg)
    it = pg.evaluate(ITEM, pk)
    check('an amount by hand: kept with the quantities\' amount of that moment', it['qtyHand'] == 20 and near(it['qtyAt'], paint['qty'], 1e-6), it)
    pg.evaluate("() => { const a = window.__hp.app; a.mutate(p => { p.qty = { ...(p.qty || {}), wallCoats: 3 }; }, { project: true }); }"); pg.wait_for_timeout(300)
    ln = pg.evaluate(LINE, paint['key'])
    check('the quantities change (3 coats): the hand amount stays, the difference is known', ln['hand'] and ln['qty'] == 20 and ln['buy'] == 8 and ln['base'] > paint['qty'] + 0.5 and near(ln['was'], paint['qty'], 1e-6), ln)
    close_top(pg); open_orders(pg)
    check('… and shown on the line', 'the quantities now say' in pg.inner_text(ROW(paint['key'])))
    pg.click(ROW(paint['key']) + ' .ord-main'); line_open(pg, None)
    pg.click('#ol-qty-reset'); save_line(pg)
    ln = pg.evaluate(LINE, paint['key'])
    check('Use the quantities: follows them again', not ln['hand'] and near(ln['qty'], ln['base'], 1e-9), ln)
    # needed by: the task board's date of the step in the line's rooms
    primer = next(x for x in kinds['mat'] if x['key'].startswith('m|primer'))
    soon = pg.evaluate("(n) => { const d = new Date(); d.setDate(d.getDate() + n); const p = x => String(x).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; }", 3)
    later = pg.evaluate("(n) => { const d = new Date(); d.setDate(d.getDate() + n); const p = x => String(x).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; }", 30)
    pg.evaluate("([r1, r2, d1, d2]) => window.__hp.app.mutate(p => { const T = window.__hp.tasksOf(p); p.tasks = { phases: T.phases, cells: { ...T.cells, [r1 + '|ph3s1']: { s: 'todo', date: d2 }, [r2 + '|ph3s1']: { s: 'todo', date: d1 } } }; }, { project: true })", [primer['rids'][0], primer['rids'][-1], soon, later])
    close_top(pg); open_orders(pg)
    ln = pg.evaluate(LINE, primer['key'])
    check('needed by: the first date of "Wall primer" on the task board in its rooms', ln['needBy'] == min(soon, later) and pg.evaluate(LINES) and 'Needed by' in pg.inner_text(ROW(primer['key'])), ln)
    check('… marked as soon (this week)', pg.evaluate("(s) => document.querySelector(s).classList.contains('soon')", ROW(primer['key'])))
    pg.evaluate("([r, d]) => window.__hp.app.mutate(p => { p.tasks.cells[r + '|ph3s1'] = { s: 'done', date: '2020-01-01' }; }, { project: true })", [primer['rids'][1] if len(primer['rids']) > 2 else primer['rids'][0], ''])
    ln2 = pg.evaluate(LINE, primer['key'])
    check('a box ticked done does not make a line late (its date is the day it was done)', ln2['needBy'] != '2020-01-01' and ln2['needBy'] >= min(soon, later) if ln2['needBy'] else True, ln2)
    # a date of your own, and another step
    tiles_or = tiles or kinds['mat'][-1]
    pg.click(ROW(tiles_or['key']) + ' .ord-main'); line_open(pg, None)
    pg.select_option('#ol-step', 'ph1s2'); pg.fill('#ol-need', '2020-01-10'); save_line(pg)
    ln = pg.evaluate(LINE, tiles_or['key']); it = pg.evaluate(ITEM, tiles_or['key'][2:])
    check('a date of your own wins; the step is kept', ln['needBy'] == '2020-01-10' and it['step'] == 'ph1s2' and it['need'] == '2020-01-10', (ln, it))
    check('a date gone by: marked late', pg.evaluate("(s) => document.querySelector(s).classList.contains('late')", ROW(tiles_or['key'])) and 'Needed since' in pg.inner_text(ROW(tiles_or['key'])))
    # filter: to order this week
    pg.select_option('#ord-show', 'week'); pg.wait_for_timeout(400)
    keys = pg.evaluate("() => [...document.querySelectorAll('.ord-line')].map(e => e.dataset.key)")
    week = pg.evaluate("() => { const d = new Date(); d.setDate(d.getDate() + 7); const p = x => String(x).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; }")
    wk = pg.evaluate("(w) => window.__hp.app.orderLines().filter(L => L.state === 'todo' && L.needBy && L.needBy <= w).map(L => L.key)", week)
    check('filter "to order this week": the primer and the late tiles (and only lines to order, needed within 7 days)', primer['key'] in keys and tiles_or['key'] in keys and sorted(keys) == sorted(wk), (keys, wk))
    check('the "to order this week" note on top', pg.is_visible('#ord-soon') and str(len(keys)) in pg.inner_text('#ord-soon'))
    pg.select_option('#ord-show', 'all'); pg.wait_for_timeout(300)
    # furniture: shop + status on the piece's shopping list
    # (a sofa in the made-up house; on another house the first piece that stands in a room)
    sofa = next((x for x in kinds['furn'] if x['name'].startswith('Sofa')), None) or next(x for x in kinds['furn'] if x['rids'])
    pg.click(ROW(sofa['key']) + ' .ord-main'); line_open(pg, None)
    pg.fill('#ol-store', 'IKEA'); pg.fill('#ol-price', '899'); pg.fill('#ol-note', 'Delivery in 6 weeks'); pg.click('#ol-status button[data-k="ordered"]'); save_line(pg)
    f = pg.evaluate("(id) => window.__hp.app.activeLayout().items.find(f => f.id === id).shop", sofa['key'][2:])
    check('furniture: kept on the piece\'s shopping list (shop, price, a note, ordered + date)', f['store'] == 'IKEA' and f['price'] == 899 and f['note'] == 'Delivery in 6 weeks' and f['status'] == 'ordered' and f['dates'] == {'ordered': today}, f)
    pg.click(ROW(sofa['key']) + ' .ord-state'); pg.wait_for_timeout(400)
    f = pg.evaluate("(id) => window.__hp.app.activeLayout().items.find(f => f.id === id).shop", sofa['key'][2:])
    check('furniture delivered: the shopping list knows "Delivered"', f['status'] == 'delivered' and pg.evaluate("(id) => window.__hp.app.activeLayout().items.find(f => f.id === id).shop.status", sofa['key'][2:]) == 'delivered', f)
    # filters: per shop, per room
    pg.select_option('#ord-store', 'IKEA'); pg.wait_for_timeout(300)
    keys = pg.evaluate("() => [...document.querySelectorAll('.ord-line')].map(e => e.dataset.key)")
    check('filter per shop', keys == [sofa['key']], keys)
    pg.select_option('#ord-store', ''); pg.select_option('#ord-room', sofa['rids'][0]); pg.wait_for_timeout(300)
    keys = pg.evaluate("() => [...document.querySelectorAll('.ord-line')].map(e => e.dataset.key)")
    want = [x['key'] for x in L if sofa['rids'][0] in x['rids']]
    check('filter per room', sorted(keys) == sorted(want) and sofa['key'] in keys, (len(keys), len(want)))
    pg.select_option('#ord-room', ''); pg.wait_for_timeout(300)
    pg.click('#ord-list .ord-line .ord-main >> nth=0'); line_open(pg, None); close_top(pg)
    # a kitchen part: its own line, kept on a budget item
    kk = next(x for x in kinds['kit'] if x['name'].startswith('Hob'))
    pg.click(ROW(kk['key']) + ' .ord-state'); pg.wait_for_timeout(400)
    it = pg.evaluate(ITEM, kk['key'])
    check('kitchen part: ordered, on a budget item in Kitchen', it and it['status'] == 'ordered' and it['cat'] == 'kitchen' and it['src'] == kk['key'], it)
    # leave out and back
    sock = next(x for x in kinds['mat'] if x['key'].startswith('m|pt|'))
    pg.click(ROW(sock['key']) + ' .ord-main'); line_open(pg, None)
    pg.click('.scrim:last-child .dialog .dlg-foot button:has-text("Leave out")'); pg.wait_for_timeout(600)
    check('leave out: off the list, counted under "Left out"', not pg.is_visible(ROW(sock['key'])) and pg.evaluate(ITEM, sock['key'][2:])['out'] is True)
    sid = pg.evaluate(ITEM, sock['key'][2:])['id']
    nl = pg.evaluate("(id) => { const a = window.__hp.app; const R = window.__hp.budgetFor(a.project, a.shownVersion()); return R.cats.reduce((n, c) => n + c.lines.filter(l => l.it && l.it.id === id).length, 0); }", sid)
    check('… in the budget once, faded, not counted', nl == 1, nl)
    pg.select_option('#ord-show', 'out'); pg.wait_for_timeout(300)
    check('… shown with the filter "Left out"', pg.is_visible(ROW(sock['key'])))
    pg.click(ROW(sock['key']) + ' .ord-main'); line_open(pg, None); pg.fill('#ol-note', 'Have spares'); save_line(pg)
    check('… a note saved on a left-out line keeps it left out', pg.evaluate(ITEM, sock['key'][2:]).get('out') is True)
    pg.click(ROW(sock['key']) + ' .ord-main'); line_open(pg, None)
    pg.click('.scrim:last-child .dialog .dlg-foot button:has-text("Back on the list")'); pg.wait_for_timeout(600)
    pg.select_option('#ord-show', 'all'); pg.wait_for_timeout(300)
    check('… and back on the list', pg.is_visible(ROW(sock['key'])) and not pg.evaluate(ITEM, sock['key'][2:]).get('out'))
    # the figures on top are filters too
    pg.click('.ord-fig[data-show="ordered"]'); pg.wait_for_timeout(300)
    keys = pg.evaluate("() => [...document.querySelectorAll('.ord-line')].map(e => e.dataset.key)")
    check('tap "Ordered" on top: only what is ordered', kk['key'] in keys and len(keys) == n_ord + 1, keys)
    pg.click('.ord-fig[data-show="ordered"]'); pg.wait_for_timeout(300)
    # spreadsheet and print
    with pg.expect_download() as dl:
        pg.click('.scrim:last-child .dialog .dlg-foot button:has-text("Spreadsheet")')
    csv = open(dl.value.path(), encoding='utf-8-sig').read().splitlines()
    nlive = pg.evaluate("() => window.__hp.app.orderLines().filter(L => L.state !== 'out').length")
    check('spreadsheet: a line per thing, shop, status, dates, needed by', len(csv) == 1 + nlive and csv[0].startswith('"Category";"Item"') and any('IKEA' in l and 'Delivered' in l for l in csv) and any('Verfwinkel' in l and '2026-11-02' in l for l in csv) and any(soon in l or later in l for l in csv), csv[:2])
    html = pg.evaluate("() => window.__hp.app.ordersHtml()")
    check('print: per shop with a box to tick', '<h2>IKEA</h2>' in html and '<h2>Verfwinkel</h2>' in html and 'class="tick"' in html)
    pg.evaluate("() => { window.__printed = 0; const o = window.__hp.app.printHtml; window.__hp.app.printHtml = function (h, n) { window.__printed = h.length; }; }")
    open_orders(pg)
    pg.click('.scrim:last-child .dialog .dlg-foot button:has-text("Print")'); pg.wait_for_timeout(400)
    check('Print or save as PDF prints the list', pg.evaluate("() => window.__printed") > 500)
    # the budget: the delivered status, and Orders from the budget and back
    pg.click('#btn-budget'); pg.wait_for_selector('#bud-orders')
    check('budget: Delivered is a budget status too', pg.evaluate("() => window.__hp.app.project.budget.items.some(i => i.status === 'delivered')"))
    pg.click('#bud-orders'); pg.wait_for_selector('#ord-list')
    check('Budget → Orders', pg.is_visible('#ord-list'))
    pg.click('#ord-budget'); pg.wait_for_selector('.bud-list')
    check('Orders → Budget', pg.is_visible('.bud-list') and not pg.is_visible('#ord-list'))
    close_top(pg)
    # ⋯ → Orders…
    pg.click('#btn-menu'); pg.wait_for_timeout(400)
    # covers: #mi-orders
    pg.click('#mi-orders'); pg.wait_for_selector('#ord-list')
    check('⋯ → Orders… opens it', pg.is_visible('#ord-list'))
    close_top(pg)
    # kept in the house file; a merge brings the order state; the viewer copy has no prices
    text = pg.evaluate("async () => window.__hp.app.buildExport([window.__hp.app.project], false)")
    pr = json.loads(text)['projects'][0]['project']
    ib = next(i for i in pr['budget']['items'] if i.get('mat') == pk)
    fs = next(f for l in pr['furniture']['layouts'] for f in l['items'] if f['id'] == sofa['key'][2:])['shop']
    check('kept in the house file: dates, pack, step, need, shop status', ib['dates']['ordered'] == '2026-11-02' and ib['pack'] == 2.5 and fs['status'] == 'delivered' and fs['dates']['delivered'] == today, (ib, fs))
    mg = pg.evaluate("() => { const a = window.__hp.app, mine = JSON.parse(JSON.stringify(a.project)), theirs = JSON.parse(JSON.stringify(a.project)); const it = theirs.budget.items.find(i => i.dates); it.status = 'paid'; it.dates = { ...it.dates, paid: '2026-11-20' }; const f = theirs.furniture.layouts.flatMap(l => l.items).find(f => f.shop && f.shop.dates); f.shop.status = 'bought'; f.shop.dates.paid = '2026-11-21'; const ch = window.__hp.mergeChanges(mine, theirs); const m = JSON.parse(JSON.stringify(mine)); for (const c of ch) if (c.apply) c.apply(m); return { n: ch.length, groups: ch.map(c => c.group), paid: m.budget.items.find(i => i.id === it.id).dates.paid, fpaid: m.furniture.layouts.flatMap(l => l.items).find(x => x.id === f.id).shop.dates.paid }; }")
    check('merge: a copy where it was paid brings the paid state and dates', mg['paid'] == '2026-11-20' and mg['fpaid'] == '2026-11-21', mg)
    vd = pg.evaluate("async () => { const d = await window.__hp.app.buildViewerData(window.__hp.app.project, { version: '__all', layout: '__all', notes: false, drawings: false }); const pr = d.projects[0].project; return { budget: pr.budget || null, prices: pr.furniture.layouts.flatMap(l => l.items).filter(f => f.shop && f.shop.price != null).length, states: pr.furniture.layouts.flatMap(l => l.items).filter(f => f.shop && f.shop.status === 'delivered').length }; }")
    check('viewer copy: no budget, no furniture prices, the order states stay', vd['budget'] is None and vd['prices'] == 0 and vd['states'] >= 1, vd)
    pg.evaluate("() => { window.__hp.app.project.viewer = { sourceId: 'x', from: 'test' }; }")
    open_orders(pg)
    check('in a viewer copy: no prices, the status can not be changed', not pg.is_visible('.ord-line .bud-amt') and pg.evaluate("() => [...document.querySelectorAll('.ord-state')].every(b => b.disabled)") and not pg.is_visible('.ord-money'))
    close_top(pg)
    pg.evaluate("() => { delete window.__hp.app.project.viewer; }")
    # Dutch
    pg.evaluate("async () => { await window.__hp.loadLangs(); window.__hp.setLang('nl'); }"); pg.wait_for_timeout(500)
    open_orders(pg)
    check('Dutch: Bestellingen, Te bestellen, Geleverd', 'Bestellingen' in pg.inner_text('.scrim:last-child .dialog') and 'Te bestellen' in pg.inner_text('#ord-list') and 'Geleverd' in pg.inner_text('.ord-sum'), pg.inner_text('.ord-sum')[:200])
    close_top(pg)
    pg.evaluate("() => window.__hp.setLang('en')"); pg.wait_for_timeout(500)
    check('no page errors', not pg.errors, pg.errors)
    b.close()

    # phone, dark: readable, the status one tap
    b, pg = open_app(p, phone=True, theme='dark')
    open_example(pg)
    pg.tap('#btn-menu'); pg.wait_for_timeout(400)
    pg.tap('#mi-orders'); pg.wait_for_selector('#ord-list'); pg.wait_for_timeout(400)
    first = pg.evaluate("() => document.querySelector('.ord-line').dataset.key")
    box = pg.evaluate("() => { const b = document.querySelector('.ord-state').getBoundingClientRect(), m = document.querySelector('.ord-main').getBoundingClientRect(); return [b.height, b.width, m.right, window.innerWidth]; }")
    check('phone: the status button is a 44 px target, the line fits the screen', box[0] >= 44 and box[1] >= 80 and box[2] <= box[3] + 0.5, box)
    pg.tap(ROW(first) + ' .ord-state'); pg.wait_for_timeout(500)
    check('phone: one tap → Ordered', pg.inner_text(ROW(first) + ' .ord-state') == 'Ordered')
    vw = pg.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth, document.querySelector('.ord-body').scrollWidth <= document.querySelector('.ord-body').clientWidth + 1]")
    check('phone: nothing sticks out sideways', vw[0] <= vw[1] and vw[2], vw)
    pg.tap(ROW(first) + ' .ord-main'); line_open(pg, None); pg.wait_for_timeout(300)
    vw2 = pg.evaluate("() => { const d = document.querySelector('.scrim:last-child .dialog'); return d.scrollWidth <= d.clientWidth + 1; }")
    check('phone: the line\'s details fit', vw2)
    pg.screenshot(path=SHOTS + 'orders-line-phone.png')
    close_top(pg)
    pg.screenshot(path=SHOTS + 'orders-phone.png')
    check('phone: no page errors', not pg.errors, pg.errors)
    b.close()
sys.exit(summary())
