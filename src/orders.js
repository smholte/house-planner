/* ───────────── orders.js — Orders (task 0063): one list of everything to buy for the fit-out, with where, what it
   costs, to order → ordered → delivered → paid, and when it is needed (from the task board) ─────────────

   Nothing is typed twice and there is no second budget. The lines come from:
   - the quantities of the version you look at (paint, primer, renovlies, wallpaper, tiles, floors, skirting, sealant,
     electrics) – their order state lives on the budget item with the same material key (budget.js `mat`), made the
     first time you change something on the line;
   - the budget's own items (tools, the bathroom …);
   - the furniture of the active layout (its shopping list: f.shop);
   - the kitchen parts list's appliances, sink, tap and worktop (kitchen.js) – their state on a budget item with `src`.
   New optional fields (old files open unchanged): on a budget item  status 'delivered', dates { ordered, delivered,
   paid } ('YYYY-MM-DD'), need ('YYYY-MM-DD'), step (a task-board step id; null = none), qtyHand + qtyAt (an amount
   changed by hand, and the quantities' amount when it was changed), pack (pack size in the line's unit), out (left
   out of the orders), src (a kitchen part); on a piece's shop  status 'delivered', dates, need, step, note. */

const ORD_STATES = [['todo', 'To order'], ['ordered', 'Ordered'], ['delivered', 'Delivered'], ['paid', 'Paid']];
const ORD_NEXT = { idea: 'todo', todo: 'ordered', ordered: 'delivered', delivered: 'paid', paid: 'todo', out: 'todo' };
const ORD_DATED = ['ordered', 'delivered', 'paid'];
/** the step of the work schedule a material is usually needed for (only when that step is on the board) */
const ORD_STEP = { paint: 'ph4s1', primer: 'ph3s1', pre: 'ph1s3', vlies: 'ph2s1', paper: 'ph2s1', mural: 'ph2s1', kit: 'ph2s2', ceil: 'ph3s2' };
/** paint is sold in buckets: the size a new line starts with (litres) */
const ORD_PACK = { L: 2.5 };
const ORD_KIT = new Set(['Appliances', 'Sink and tap']);

/** the order state of a budget item or a piece's shop: todo | idea | ordered | delivered | paid | out */
function ordStateOf(rec, furn) {
  if (!rec) return 'todo';
  if (furn) { const s = rec.status || 'tobuy'; return s === 'tobuy' ? 'todo' : s === 'bought' ? 'paid' : s === 'have' ? 'out' : s; }
  if (rec.out) return 'out';
  const s = rec.status || 'planned';
  return s === 'planned' ? 'todo' : s;
}
/** set an order state on a budget item or a piece's shop (the dates follow: today for a new state, later ones cleared) */
function ordSetState(rec, s, furn, today) {
  const was = ordStateOf(rec, furn);
  if (furn) rec.status = s === 'todo' ? 'tobuy' : s === 'paid' ? 'bought' : s === 'out' ? 'have' : s;
  else if (s === 'out') rec.out = true;
  else { delete rec.out; rec.status = s === 'todo' ? 'planned' : s; }
  if (s === 'out' || s === 'idea') return;
  if (!furn && was === 'paid' && s !== 'paid') rec.paid = null;  // (back from paid: a typed paid amount goes too)
  const d = { ...(rec.dates || {}) }, i = ORD_DATED.indexOf(s);
  ORD_DATED.forEach((k, j) => { if (j > i) delete d[k]; else if (!d[k]) d[k] = today; });
  if (Object.keys(d).length) rec.dates = d; else delete rec.dates;
}
const ordAddDays = (day, n) => { const d = new Date(day + 'T12:00:00'); d.setDate(d.getDate() + n); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
const ordDay = s => { if (!s) return ''; const [y, m, d] = s.split('-').map(Number); return fmtDate(new Date(y, m - 1, d).getTime(), false); };
/** how much to buy: an amount and the number of packs (pack: size in the unit) */
function ordBuy(qty, pack) { return pack > 0 ? { n: Math.ceil((qty || 0) / pack - 1e-9), pack } : { n: qty || 0, pack: 0 }; }
function ordAmountText(L) {
  if (L.furn) return '';
  if (L.kind === 'kit' && !L.hand) return L.qty === 1 ? '' : fmtQty(L.qty) + ' ' + t('pieces');
  if (L.pack > 0) return t(L.unit === 'L' ? '{n} buckets of {p} L' : '{n} packs of {p} {u}', { n: L.buy, p: String(L.pack).replace('.', I18N.lang === 'en' ? '.' : ','), u: L.unit });
  if (L.show && !L.hand) return L.show;
  return fmtQty(L.qty) + (L.unit ? ' ' + L.unit : '');
}

/** every line to buy for a version (p: the project, ver: the version, lay: the furniture layout, kit: kitchenPartsData) */
function ordersFor(p, ver, lay, kit) {
  const B = budgetOf(p), items = B.items.filter(it => !it.ver || !ver || it.ver === ver.id);
  const plan = ver.plan, out = [];
  const roomAt = (storey, x, y) => plan.rooms.find(r => r.storey === storey && r.poly.length >= 3 && pointInPolygon([x, y], r.poly));
  const used = new Set();
  const fromItem = (it, L) => {
    used.add(it);
    const s = ordStateOf(it);
    return { ...L, it, state: s, store: it.store || '', link: it.link || '', price: it.price, note: it.note || '', dates: it.dates || {}, need: it.need || '', step: it.step, paidAmt: it.paid };
  };
  // the quantities
  const mats = houseQuantities(p, plan).materials;
  for (const m of mats) {
    const it = items.find(x => x.mat === m.key && x.ver) || items.find(x => x.mat === m.key);
    const k0 = m.key.split('|')[0];
    const L = { key: 'm|' + m.key, kind: 'mat', cat: MAT_CAT[k0] || 'other', name: m.what, detail: m.detail, unit: m.unit, show: m.show, base: m.amount, rids: m.rids || [], dstep: ORD_STEP[k0] || null, color: m.color || null, mat: m };
    const r = it ? fromItem(it, L) : { ...L, it: null, state: 'todo', store: '', link: '', price: null, note: '', dates: {}, need: '', step: undefined };
    r.hand = !!(it && it.qtyHand != null);
    r.qty = r.hand ? it.qtyHand : m.amount;
    r.was = r.hand && it.qtyAt != null && Math.abs(it.qtyAt - m.amount) > 1e-6 ? it.qtyAt : null;
    r.pack = it ? (it.pack || 0) : (ORD_PACK[m.unit] || 0);
    out.push(r);
  }
  // the kitchen parts: appliances, sink, tap, the worktop
  if (kit && kit.rows) {
    const seen = new Map();
    for (const row of kit.rows) {
      if (!(ORD_KIT.has(row.sec) || (row.sec === 'Worktop' && row.part === 'Worktop piece')) || /^Niche/.test(row.part)) continue;
      const run = kit.list[row.run - 1];
      if (!run) continue;
      const k = run.id + '|' + row.part, n = (seen.get(k) || 0) + 1; seen.set(k, n);
      const src = 'k|' + k + '|' + n, it = items.find(x => x.src === src);
      const room = roomAt(run.storey, run.x, run.y);
      const size = [row.w, row.d, row.h].filter(v => v != null).join(' × ');
      const L = { key: src, kind: 'kit', cat: 'kitchen', name: t(row.part) + ' · ' + (isIsland(run) ? t('Island') : t('Run')) + ' ' + row.run, detail: [size ? size + ' mm' : '', row.note].filter(Boolean).join(' · '), unit: t('pieces'), base: row.qty || 1, rids: room ? [room.id] : [], dstep: null, src };
      const r = it ? fromItem(it, L) : { ...L, it: null, state: 'todo', store: '', link: '', price: null, note: '', dates: {}, need: '', step: undefined };
      r.hand = !!(it && it.qtyHand != null);
      r.qty = r.hand ? it.qtyHand : L.base;
      r.was = r.hand && it.qtyAt != null && Math.abs(it.qtyAt - L.base) > 1e-6 ? it.qtyAt : null;
      r.pack = 0;
      out.push(r);
    }
  }
  // the budget's own items (and lines whose material or kitchen part is gone)
  for (const it of items) {
    if (used.has(it)) continue;
    const gone = it.mat ? t('No longer in the quantities of this version') : it.src ? t('No longer in the kitchen') : '';
    const r = fromItem(it, { key: 'b|' + it.id, kind: it.mat || it.src ? 'gone' : 'own', cat: it.cat || 'other', name: it.name || t('Item'), detail: gone, unit: it.unit || '', base: it.qty ?? 1, rids: it.room ? [it.room] : [], dstep: null });
    r.hand = false; r.qty = it.mat ? (it.qtyHand ?? 0) : it.src ? (it.qtyHand ?? it.qty ?? 0) : (it.qty ?? 1); r.was = null; r.pack = it.mat ? (it.pack || 0) : 0;
    out.push(r);
  }
  // the furniture of the layout (its shopping list)
  for (const f of (lay && lay.items) || []) {
    const s = f.shop || {}, room = roomAt(f.storey, f.x, f.y);
    out.push({ key: 'f|' + f.id, kind: 'furn', furn: f, cat: 'furniture', name: typeof furnName === 'function' ? furnName(f) : (f.name || f.type), detail: `${Math.round(f.w * 100)} × ${Math.round(f.d * 100)} cm`, unit: '', base: 1, qty: 1, pack: 0, hand: false, was: null, rids: room ? [room.id] : [], dstep: null,
      state: ordStateOf(s, true), store: s.store || '', link: s.link || '', price: s.price != null && s.price !== '' ? parseFloat(s.price) : null, note: s.note || '', dates: s.dates || {}, need: s.need || '', step: s.step });
  }
  // amounts, money, rooms, the task-board step and the date it is needed by
  const T = tasksOf(p), steps = new Map();
  T.phases.forEach((ph, i) => ph.steps.forEach(s => steps.set(s.id, { s, ph, i })));
  const allRooms = taskRooms(p, plan).map(x => x.r.id);
  for (const L of out) {
    const b = ordBuy(L.qty, L.pack);
    L.buy = b.n;
    L.total = L.price ? (L.furn ? L.price : b.n * L.price) : 0;
    L.rooms = L.rids.map(id => plan.rooms.find(r => r.id === id)).filter(Boolean);
    const sid = L.step === undefined ? L.dstep : L.step;
    L.stepInfo = sid && steps.has(sid) ? steps.get(sid) : null;
    L.needBy = L.need || '';
    L.needFrom = L.need ? 'own' : '';
    if (!L.need && L.stepInfo) {
      const ids = L.rids.length ? L.rids : allRooms;
      // (only boxes still to do: a box ticked done gets the day it was done, which is not a day the material is needed)
      const ds = ids.map(id => cellOf(T, id, L.stepInfo.s.id) || {}).filter(c => c.date && !['done', 'skip'].includes(cellState(c))).map(c => c.date).sort();
      if (ds.length) { L.needBy = ds[0]; L.needFrom = 'step'; }
    }
    L.paid = L.state === 'paid' ? (L.paidAmt != null ? L.paidAmt : L.total) : (L.paidAmt || 0);
  }
  return out;
}

Object.assign(app, {
  /** the lines of the version you look at */
  orderLines() {
    const kit = typeof this.kitchenPartsData === 'function' ? this.kitchenPartsData() : null;
    return ordersFor(this.project, this.shownVersion(), this.activeLayout(), kit);
  },

  /** change a line's saved state: fn(rec) gets the budget item (made when there is none) or the piece's shop */
  orderWrite(L, fn) {
    if (this.isViewer()) { this.toast(t('This is a viewer copy: the orders can only be looked at.')); return; }
    if (L.furn) {
      this.furnMutate(lay => { const f = lay.items.find(x => x.id === L.furn.id); if (f) { f.shop = f.shop || {}; fn(f.shop); } }, { keepInspector: true });
      return;
    }
    this.setBudget(b => {
      let it = L.it && b.items.find(x => x.id === L.it.id);
      if (!it) {
        it = { id: uid('b_'), cat: L.cat, name: L.name, qty: L.kind === 'kit' ? L.base : null, unit: L.unit, price: null, paid: null, status: 'planned', store: '', link: '', photo: null, note: '', ver: null, room: L.kind === 'kit' && L.rids[0] || null };
        if (L.mat) { it.mat = L.mat.key; it.pack = L.pack || null; }
        if (L.src) it.src = L.src;
        b.items.push(it);
      }
      fn(it);
      if (it.src && L.kind === 'kit') it.qty = it.qtyHand ?? L.base;
    });
  },

  async ordersSheet() {
    const p = this.project, viewer = this.isViewer();
    const F = this._ordF = this._ordF || { show: 'all', store: '', room: '' };
    const body = h('div', { class: 'bud-body ord-body' });
    const today = todayStamp(), week = ordAddDays(today, 7);
    const paint = () => {
      const keep = body.scrollTop;
      const ver = this.shownVersion(), all = this.orderLines();
      body.textContent = '';
      const live = all.filter(L => L.state !== 'out');
      const cnt = s => live.filter(L => L.state === s).length;
      const soon = L => L.state === 'todo' && L.needBy && L.needBy <= week;
      const nSoon = live.filter(soon).length;
      const sum = live.filter(L => L.state !== 'idea').reduce((a, L) => a + L.total, 0), paid = live.reduce((a, L) => a + (L.paid || 0), 0);
      body.appendChild(h('div', { class: 'bud-sum ord-sum' },
        h('div', { class: 'bud-figs ord-figs' },
          ...ORD_STATES.map(([k, lab]) => h('button', { 'data-act': 'orders-figure', class: 'bud-fig ord-fig st-' + k + (F.show === k ? ' on' : ''), 'data-show': k, onclick: () => { F.show = F.show === k ? 'all' : k; paint(); } }, h('span', null, t(lab)), h('strong', { class: 'num', id: 'ord-n-' + k }, String(cnt(k)))))),
        nSoon ? h('button', { class: 'ord-soon', id: 'ord-soon', onclick: () => { F.show = 'week'; paint(); } }, icon('problem'), t('{n} to order this week', { n: nSoon })) : null,
        viewer ? null : h('div', { class: 'ord-money note-muted' }, t('Total {a} · paid {b}', { a: fmtEuro(sum), b: fmtEuro(paid) }))));
      // filters
      const stores = [...new Set(live.map(L => L.store.trim()).filter(Boolean))].sort((a, b) => a.localeCompare(b));
      const rooms = sortedStoreys(p).flatMap(st => ver.plan.rooms.filter(r => r.storey === st.id && r.poly.length >= 3).map(r => ({ r, st })));
      const show = h('select', { class: 'select sm', id: 'ord-show', 'aria-label': t('Show') },
        ...[['all', t('Everything to buy')], ['week', t('To order this week')], ...ORD_STATES.map(([k, lab]) => [k, t(lab)]), ['out', t('Left out ({n})', { n: all.length - live.length })]].map(([k, lab]) => h('option', { value: k, selected: F.show === k }, lab)));
      show.addEventListener('change', () => { F.show = show.value; paint(); });
      const store = h('select', { class: 'select sm', id: 'ord-store', 'aria-label': t('Shop') }, h('option', { value: '' }, t('Every shop')), h('option', { value: '-', selected: F.store === '-' }, t('No shop yet')), ...stores.map(s => h('option', { value: s, selected: F.store === s }, s)));
      store.addEventListener('change', () => { F.store = store.value; paint(); });
      const room = h('select', { class: 'select sm', id: 'ord-room', 'aria-label': t('Room') }, h('option', { value: '' }, t('Every room')), ...rooms.map(({ r, st }) => h('option', { value: r.id, selected: F.room === r.id }, `${r.name} · ${st.name}`)));
      room.addEventListener('change', () => { F.room = room.value; paint(); });
      body.appendChild(h('div', { class: 'ord-filters' }, show, store, room, h('span', { class: 'note-muted ord-ver' }, t('Version “{v}”', { v: ver.name }))));
      const shown = this.orderFilter(all, F, week);
      // the lines, per category, the one needed first on top
      const cats = budgetOf(p).cats, list = h('div', { class: 'bud-list ord-list', id: 'ord-list' });
      const catName = id => (cats.find(c => c.id === id) || cats.find(c => c.id === 'other') || { name: id }).name;
      const order = id => { const i = cats.findIndex(c => c.id === id); return i < 0 ? 99 : i; };
      shown.sort((a, b) => order(a.cat) - order(b.cat) || (a.needBy || '9999') .localeCompare(b.needBy || '9999') || a.name.localeCompare(b.name));
      let last = null;
      for (const L of shown) {
        if (L.cat !== last) { last = L.cat; list.appendChild(h('div', { class: 'bud-cat ord-cat' }, h('div', { class: 'bud-cat-name' }, catName(L.cat)))); }
        list.appendChild(this.orderRow(L, viewer, today, week, paint));
      }
      if (!shown.length) list.appendChild(h('p', { class: 'note-muted' }, all.length ? t('Nothing here with these filters.') : t('Nothing to buy yet: give the rooms a floor and the walls a finish, place furniture, or add items to the budget.')));
      body.appendChild(list);
      body.scrollTop = keep;
    };
    paint();
    const v = await UI.dialog({ title: t('Orders'), body, wide: true, enterKey: false, onOpen: (d, close) => {
      d.classList.add('ord-dialog');
      if (!viewer && this.budgetSheet) d.querySelector('.dlg-foot').prepend(h('button', { class: 'btn', id: 'ord-budget', onclick: () => { close('budget'); } }, icon('euro'), t('Budget')));
    }, actions: [
      { label: t('Spreadsheet (.csv)'), value: 'csv', icon: 'download' },
      { label: t('Print or save as PDF'), value: 'print', icon: 'print', kind: 'primary' },
    ] });
    if (v === 'csv') this.ordersCsv();
    if (v === 'print') this.printHtml(this.ordersHtml(), t('Orders'));
    if (v === 'budget') this.budgetSheet();
  },

  /** the lines a filter shows ({ show, store, room }) */
  orderFilter(all, F, week) {
    return all.filter(L => {
      if (F.show === 'out' ? L.state !== 'out' : L.state === 'out') return false;
      if (F.show === 'week' && !(L.state === 'todo' && L.needBy && L.needBy <= week)) return false;
      if (ORD_STATES.some(s => s[0] === F.show) && L.state !== F.show) return false;
      if (F.store === '-' && L.store.trim()) return false;
      if (F.store && F.store !== '-' && L.store.trim() !== F.store) return false;
      if (F.room && !L.rids.includes(F.room)) return false;
      return true;
    });
  },

  orderRow(L, viewer, today, week, paint) {
    const st = L.state, lab = st === 'idea' ? t('Idea') : st === 'out' ? t('Left out') : t((ORD_STATES.find(s => s[0] === st) || ORD_STATES[0])[1]);
    const late = (st === 'todo' || st === 'idea') && L.needBy ? (L.needBy < today ? 'late' : L.needBy <= week ? 'soon' : '') : '';
    const sub = [ordAmountText(L), L.store, L.rooms.map(r => r.name).join(', ')].filter(Boolean).join(' · ');
    const need = L.needBy ? h('small', { class: 'ord-need ' + late }, (late === 'late' ? t('Needed since {d}', { d: ordDay(L.needBy) }) : t('Needed by {d}', { d: ordDay(L.needBy) })) + (L.needFrom === 'step' ? ' · ' + L.stepInfo.s.name : '')) : null;
    const dates = ORD_DATED.filter(k => L.dates[k]).map(k => t((ORD_STATES.find(s => s[0] === k) || [])[1]) + ' ' + ordDay(L.dates[k]));
    const btn = h('button', { 'data-act': 'orders-status', class: 'ord-state st-' + st, 'data-k': st, disabled: viewer, 'aria-label': t('Status of {n}: {s}. Tap for the next.', { n: L.name, s: lab }), onclick: e => { e.stopPropagation(); this.orderWrite(L, rec => ordSetState(rec, ORD_NEXT[st], !!L.furn, today)); paint(); } }, lab);
    const main = h('button', { 'data-act': 'orders-line', class: 'ord-main', disabled: viewer, onclick: () => this.orderLineDialog(L).then(paint) },
      h('span', { class: 'bud-l1' }, h('strong', null, L.color ? h('i', { class: 'ord-sw', style: { background: L.color } }) : null, L.name),
        sub ? h('small', null, sub) : null,
        need,
        L.was != null ? h('small', { class: 'ord-diff' }, t('Changed by hand · the quantities now say {n} (were {w})', { n: fmtQty(L.base), w: fmtQty(L.was) })) : L.hand ? h('small', null, t('Amount changed by hand')) : null,
        dates.length ? h('small', null, dates.join(' · ')) : null),
      viewer ? null : h('span', { class: 'bud-amt num' }, L.total ? fmtEuro(L.total) : '—', L.price ? h('small', null, L.furn ? '' : t('{p} each', { p: fmtEuro(L.price) })) : null));
    return h('div', { class: 'ord-line' + (late ? ' ' + late : '') + (st === 'idea' || st === 'out' ? ' idea' : ''), 'data-key': L.key }, btn, main);
  },

  /** one line: amount, pack, shop, link, price, status with dates, the step and the date it is needed by */
  async orderLineDialog(L) {
    const p = this.project, T = tasksOf(p), furn = !!L.furn, today = todayStamp();
    const field = (label, node, id) => h('div', { class: 'field' }, h('label', { for: id }, label), node);
    const inp = (id, val, ph, mode, type) => h('input', { class: 'input' + (mode === 'decimal' ? ' num' : ''), id, type: type || 'text', value: val == null ? '' : String(val).replace(mode === 'decimal' ? '.' : '\0', ','), placeholder: ph || '', inputmode: mode || 'text', autocomplete: 'off' });
    let state = L.state === 'out' ? 'todo' : L.state;  // (a left-out line stays out when saved: only “Back on the list” brings it back)
    const dates = { ...L.dates };
    const body = h('div', { class: 'bud-edit ord-edit' }, h('p', { class: 'note-muted' }, [L.detail, L.rooms.map(r => r.name).join(', ')].filter(Boolean).join(' · ')));
    let qty = null, pack = null;
    if (!furn) {
      qty = inp('ol-qty', L.hand ? L.qty : '', fmtQty(L.base), 'decimal');
      const reset = h('button', { class: 'btn sm ghost', id: 'ol-qty-reset', onclick: () => { qty.value = ''; } }, icon('restore'), t('Use the quantities'));
      body.appendChild(h('div', { class: 'field-row' },
        field(t('Quantity ({u})', { u: L.unit || t('pieces') }), qty, 'ol-qty'),
        L.kind === 'mat' ? field(t('Pack size'), h('div', { class: 'input-unit' }, pack = inp('ol-pack', L.pack || '', t('none'), 'decimal'), h('span', { class: 'unit' }, L.unit)), 'ol-pack') : h('div')));
      if (L.kind === 'mat' || L.kind === 'kit') body.appendChild(h('p', { class: 'note-muted' }, t('Empty: the amount follows the quantities ({n}). A number you type stays, and the list shows when the quantities change.', { n: fmtQty(L.base) + ' ' + (L.unit || '') }), ' ', L.hand ? reset : null));
    }
    const store = inp('ol-store', L.store, t('e.g. Gamma, Praxis, Bol'));
    const link = inp('ol-link', L.link, 'https://…', 'url');
    const price = inp('ol-price', L.price, '0', 'decimal');
    body.append(h('div', { class: 'field-row' }, field(t('Shop'), store, 'ol-store'), field(t('Link'), link, 'ol-link')),
      h('div', { class: 'field-row' }, field(furn || !L.pack ? t('Price each') : t('Price per pack'), h('div', { class: 'input-unit' }, price, h('span', { class: 'unit' }, '€')), 'ol-price'), h('div')));
    const seg = h('div', { class: 'seg wrap', id: 'ol-status' });
    const dateRow = h('div', { class: 'field-row three ord-dates' });
    const paintState = () => {
      seg.textContent = ''; dateRow.textContent = '';
      for (const [k, lab] of ORD_STATES) seg.appendChild(h('button', { 'data-act': 'orders-line-status', 'aria-pressed': String(state === k), 'data-k': k, onclick: () => { const r = { status: '', dates }; ordSetState(r, k, false, today); Object.keys(dates).forEach(x => delete dates[x]); Object.assign(dates, r.dates || {}); state = k; paintState(); } }, t(lab)));
      for (const k of ORD_DATED) {
        const d = inp('ol-d-' + k, dates[k] || '', '', null, 'date');
        d.disabled = ORD_DATED.indexOf(k) > ORD_DATED.indexOf(state);
        d.addEventListener('change', () => { if (d.value) dates[k] = d.value; else delete dates[k]; });
        dateRow.appendChild(field(t((ORD_STATES.find(s => s[0] === k) || [])[1]), d, 'ol-d-' + k));
      }
    };
    paintState();
    body.append(h('div', { class: 'field' }, h('span', { class: 'flabel' }, t('Status')), seg), dateRow);
    // when it is needed: a step of the task board, or a date of your own
    const sid = L.step === undefined ? L.dstep : L.step;
    const step = h('select', { class: 'select', id: 'ol-step' }, h('option', { value: '' }, t('No step')),
      ...T.phases.flatMap((ph, i) => ph.steps.map(s => h('option', { value: s.id, selected: sid === s.id }, `${i + 1}. ${ph.name} · ${s.name}`))));
    const need = inp('ol-need', L.need || '', '', null, 'date');
    body.append(h('div', { class: 'field-row' }, field(t('Needed for (task board)'), step, 'ol-step'), field(t('Needed by (your own date)'), need, 'ol-need')),
      h('p', { class: 'note-muted' }, t('Without a date of your own, the list takes the first date of that step on the task board in these rooms.')));
    const note = h('textarea', { class: 'textarea', id: 'ol-note', placeholder: t('Order number, delivery time …') }); note.value = L.note || '';
    body.appendChild(field(t('Note'), note, 'ol-note'));
    const acts = [{ label: t('Cancel'), value: null }, { label: t('Save'), value: 'save', kind: 'primary' }];
    acts.unshift(L.state === 'out' ? { label: t('Back on the list'), value: 'in', icon: 'restore' } : { label: t('Leave out'), value: 'out', icon: 'close' });
    const res = await UI.dialog({ title: L.name, body, actions: acts });
    if (res === 'out' || res === 'in') { this.orderWrite(L, rec => ordSetState(rec, res === 'out' ? 'out' : 'todo', furn, today)); return; }
    if (res !== 'save') return;
    this.orderWrite(L, rec => {
      if (qty) {
        const q = parseMoney(qty.value);
        if (L.kind === 'own') rec.qty = q ?? 1;
        else if (q == null || Math.abs(q - L.base) < 1e-9) { delete rec.qtyHand; delete rec.qtyAt; }
        else { if (rec.qtyHand == null || Math.abs(rec.qtyHand - q) > 1e-9) rec.qtyAt = L.base; rec.qtyHand = q; }
      }
      if (pack) { const v = parseMoney(pack.value); rec.pack = v > 0 ? v : null; }
      rec.store = store.value.trim(); rec.link = link.value.trim();
      rec.price = parseMoney(price.value);
      if (L.state !== 'out' && state !== L.state) ordSetState(rec, state, furn, today);
      const d = {}; for (const k of ORD_DATED) if (dates[k] && ORD_DATED.indexOf(k) <= ORD_DATED.indexOf(state)) d[k] = dates[k];
      if (Object.keys(d).length) rec.dates = d; else delete rec.dates;
      const s = step.value || null;
      if (s === (L.dstep || null) && L.step === undefined) delete rec.step; else rec.step = s;
      if (need.value) rec.need = need.value; else delete rec.need;
      if (note.value.trim()) rec.note = note.value; else if (furn) delete rec.note; else rec.note = '';
    });
  },

  /** the rows of the spreadsheet and the printed list (the filters of the sheet) */
  orderTable() {
    const viewer = this.isViewer(), F = this._ordF || { show: 'all', store: '', room: '' };
    const lines = this.orderFilter(this.orderLines(), F, ordAddDays(todayStamp(), 7));
    const cats = budgetOf(this.project).cats, catName = id => (cats.find(c => c.id === id) || { name: id }).name;
    const stateName = L => L.state === 'idea' ? t('Idea') : L.state === 'out' ? t('Left out') : t((ORD_STATES.find(s => s[0] === L.state) || ORD_STATES[0])[1]);
    const cols = [t('Category'), t('Item'), t('Rooms'), t('Quantity'), t('Unit'), t('Shop'), t('Link'), ...(viewer ? [] : [t('Price each'), t('Total')]), t('Status'), t('Ordered'), t('Delivered'), t('Paid'), t('Needed by'), t('For'), t('Note')];
    const rows = lines.map(L => [catName(L.cat), L.name, L.rooms.map(r => r.name).join(', '), L.furn ? 1 : L.buy, L.furn ? t('pieces') : L.pack ? (L.unit === 'L' ? t('buckets of {p} L', { p: L.pack }) : t('packs of {p} {u}', { p: L.pack, u: L.unit })) : L.unit, L.store, L.link, ...(viewer ? [] : [L.price ?? '', L.total || '']), stateName(L), L.dates.ordered || '', L.dates.delivered || '', L.dates.paid || '', L.needBy || '', L.stepInfo ? L.stepInfo.s.name : '', (L.note || '').replace(/\s*\n\s*/g, ' / ')]);
    return { cols, rows, lines, viewer };
  },
  ordersCsv() {
    const { cols, rows } = this.orderTable();
    const comma = I18N.lang !== 'en';
    const q = x => typeof x === 'number' ? (comma ? String(+x.toFixed(2)).replace('.', ',') : String(+x.toFixed(2))) : '"' + String(x == null ? '' : x).replace(/"/g, '""') + '"';
    const text = [cols, ...rows].map(r => r.map(q).join(';')).join('\r\n');
    this.downloadBlob(`${slugify(this.project.name)}_${slugify(t('Orders'))}_${todayStamp()}.csv`, new Blob(['﻿' + text], { type: 'text/csv;charset=utf-8' }));
  },
  /** the printed list: per shop, with a box to tick */
  ordersHtml() {
    const { lines, viewer } = this.orderTable(), p = this.project;
    const esc = x => String(x == null ? '' : x).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const by = new Map();
    for (const L of lines) { const k = L.store.trim() || t('No shop yet'); if (!by.has(k)) by.set(k, []); by.get(k).push(L); }
    let out = '';
    for (const [shop, ls] of [...by.entries()].sort((a, b) => a[0].localeCompare(b[0]))) {
      out += `<h2>${esc(shop)}</h2><table><thead><tr><th>${esc(t('Item'))}</th><th class="r">${esc(t('Quantity'))}</th><th>${esc(t('Status'))}</th><th>${esc(t('Needed by'))}</th>${viewer ? '' : `<th class="r">${esc(t('Total'))}</th>`}<th>${esc(t('OK'))}</th></tr></thead><tbody>`;
      for (const L of ls) out += `<tr><td><b>${esc(L.name)}</b><div class="d">${esc([L.rooms.map(r => r.name).join(', '), L.link].filter(Boolean).join(' · '))}</div></td><td class="r">${esc(ordAmountText(L) || '1')}</td><td>${esc(L.state === 'idea' ? t('Idea') : t((ORD_STATES.find(s => s[0] === L.state) || ORD_STATES[0])[1]))}</td><td>${esc(L.needBy ? ordDay(L.needBy) : '')}</td>${viewer ? '' : `<td class="r">${esc(L.total ? fmtEuro(L.total) : '')}</td>`}<td class="tick"></td></tr>`;
      out += '</tbody></table>';
    }
    return `<!doctype html><html lang="${esc(I18N.lang || 'en')}"><head><meta charset="utf-8"><title>${esc(t('Orders'))} · ${esc(p.name)}</title><style>
      @page { size: A4; margin: 12mm; }
      body { font: 11.5px/1.35 system-ui, sans-serif; color: #1a2326; margin: 0; } h1 { font-size: 18px; margin: 0 0 2px; } h2 { font-size: 13px; margin: 14px 0 4px; }
      .sub { color: #5b6669; margin-bottom: 6px; } table { width: 100%; border-collapse: collapse; } th { text-align: left; font-size: 9px; text-transform: uppercase; letter-spacing: .05em; color: #5b6669; border-bottom: 1.5px solid #1a2326; padding: 3px 5px; }
      td { vertical-align: top; border-bottom: 1px solid #d5dbdb; padding: 4px 5px; } .r { text-align: right; white-space: nowrap; } .d { color: #5b6669; font-size: 10px; } tr { page-break-inside: avoid; }
      td.tick { width: 14px; } td.tick::after { content: ''; display: inline-block; width: 11px; height: 11px; border: 1.2px solid #1a2326; }
    </style></head><body><h1>${esc(t('Orders'))} · ${esc(p.name)}</h1><div class="sub">${esc(this.shownVersion().name)} · ${esc(fmtDate(Date.now()))}</div>${out || `<p>${esc(t('Nothing here with these filters.'))}</p>`}</body></html>`;
  },
});
