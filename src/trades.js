/* ───────────── trades.js — sheets for a trade (task 0062, I13): one PDF per trade with only his part ─────────────
   ⋯ → Lists → "Sheets for a trade…": the wall builder, the tiler, the electrician, the plumber / heating fitter, the
   kitchen fitter and the painter / floor layer each get the plans, wall views, sizes, quantities, notes and task-board
   steps of their work, from one version (the planned one by default), in the app's language. Nothing new is drawn
   here: the pages come from the PDF plans (pdfplans.js: planPicture, PdfWriter), the wall views (wallviews.js:
   wallViewPages), the quantities, the electrics counts, the floor-heating check, the kitchen parts list and the
   Changes against the Original (diffPlans). No prices ever – those are the owner's.

   Notes and task-board steps can be marked for a trade: note.trade and step.trade = one of the keys of TRADES
   (an optional field; without it nothing changes). Every page says "planned – check on site": the app warns, it never
   decides. */

const TRADES = [
  { k: 'walls', name: 'Wall builder / carpenter', file: 'wall builder' },
  { k: 'tiler', name: 'Tiler', file: 'tiler' },
  { k: 'elec', name: 'Electrician', file: 'electrician' },
  { k: 'plumb', name: 'Plumber / heating', file: 'plumber' },
  { k: 'kitchen', name: 'Kitchen fitter', file: 'kitchen fitter' },
  { k: 'paint', name: 'Painter / floor layer', file: 'painter' },
];
/** the changes of a room that are the wall builder's (finishes are other trades') */
const WALL_FIELDS = new Set(['Name', 'Area']);
const tradeOf = k => TRADES.find(x => x.k === k) || null;
const tradeName = k => { const T = tradeOf(k); return T ? t(T.name) : ''; };

/** which installation points belong to which trade (a unit by its kind) */
const ELEC_KINDS = new Set(['socket', 'switch', 'light', 'walllight', 'data', 'tv', 'conduit', 'connect', 'smoke', 'bell']);
const PLUMB_KINDS = new Set(['water', 'manifold', 'thermostat', 'vent', 'wallvent']);
const ELEC_UNITS = new Set(['board', 'inverter', 'heater']), PLUMB_UNITS = new Set(['heatpump', 'wtw', 'vessel']);
const isElecPt = pt => ELEC_KINDS.has(pt.kind) || (pt.kind === 'unit' && ELEC_UNITS.has(pt.sub));
const isPlumbPt = pt => PLUMB_KINDS.has(pt.kind) || (pt.kind === 'unit' && PLUMB_UNITS.has(pt.sub));
/** hidden pipes and cables (diary.js) per trade */
const ELEC_RUNS = new Set(['electric', 'data']), PLUMB_RUNS = new Set(['water', 'drain', 'heating', 'vent', 'gas']);

/** tile adhesive and grout: estimates only (the bag's own figures count). Adhesive kg per m²; grout by the usual rule
 *  kg/m² = (L + W) / (L × W) × joint × depth × 1.6 (all in mm), the depth taken as the tile's usual thickness */
const TILE_GLUE = { wall: 3, floor: 4, big: 5 };
const TILE_DEPTH = { wall: 8, floor: 10 };
function groutKg(area, L, W, joint, depth) {
  const l = L * 1000, w = W * 1000, j = Math.max(joint * 1000, 1);
  return area > 0 && l > 0 && w > 0 ? area * (l + w) / (l * w) * j * depth * 1.6 : 0;
}
const fmtKg = kg => (kg < 10 ? fmtDec((Math.ceil(kg * 10) / 10).toFixed(1)) : String(Math.ceil(kg))) + ' kg';

/** a text in lines that fit maxMM (Helvetica at sizePt) */
function wrapMM(str, maxMM, sizePt, bold) {
  const out = [];
  for (const para of String(str == null ? '' : str).split('\n')) {
    let line = '';
    for (let word of para.split(/\s+/).filter(Boolean)) {
      while (textWidthMM(word, sizePt, bold) > maxMM && word.length > 1) {
        // a word longer than the line: cut it
        let n = word.length - 1;
        while (n > 1 && textWidthMM(word.slice(0, n), sizePt, bold) > maxMM) n--;
        if (line) { out.push(line); line = ''; }
        out.push(word.slice(0, n)); word = word.slice(n);
      }
      const tryL = line ? line + ' ' + word : word;
      if (textWidthMM(tryL, sizePt, bold) <= maxMM) line = tryL; else { if (line) out.push(line); line = word; }
    }
    out.push(line);
  }
  return out;
}

/** pages of text, tables and pictures on A4 landscape, a new page when one is full */
class TradeDoc {
  constructor(pdf, head) { this.pdf = pdf; this.head = head; this.c = null; this.y = 0; this.W = 297; this.H = 210; this.M = 12; }
  get w() { return this.W - 2 * this.M; }
  page() {
    this.c = this.pdf.page(this.W, this.H);
    this.c.text(this.head, this.M, 9, 7.5, { color: [0.35, 0.38, 0.4] });
    this.c.line(this.M, 11, this.W - this.M, 11, 0.2, [0.6, 0.6, 0.6]);
    this.y = 18;
    return this.c;
  }
  /** room for mm more on this page, else a new page; true when a new page was started */
  need(mm) { if (!this.c || this.y + mm > this.H - 13) { this.page(); return true; } return false; }
  /** the next thing starts on a new page (after pages made by someone else) */
  break() { this.c = null; }
  h1(text) { this.need(14); this.c.text(text, this.M, this.y + 4, 16, { bold: true }); this.y += 10; }
  h2(text) { this.need(16); this.y += 2; this.c.text(text, this.M, this.y + 3, 12, { bold: true }); this.y += 7; }
  para(text, opt = {}) {
    const sz = opt.size || 9, lh = sz * 0.45;
    for (const line of wrapMM(text, this.w - (opt.indent || 0), sz, opt.bold)) { this.need(lh); this.c.text(line, this.M + (opt.indent || 0), this.y + lh * 0.8, sz, { bold: opt.bold, color: opt.color }); this.y += lh; }
    this.y += opt.after ?? 1.5;
  }
  /** a framed note (the "planned – check on site" warning) */
  box(title, text) {
    const lines = wrapMM(text, this.w - 8, 9);
    const hh = 9 + lines.length * 4.1;
    this.need(hh + 2);
    this.c.rect(this.M, this.y, this.w, hh, { fill: [1, 0.96, 0.86], color: [0.85, 0.6, 0.1], w: 0.4 });
    this.c.text(title, this.M + 4, this.y + 5.5, 10.5, { bold: true });
    lines.forEach((l, i) => this.c.text(l, this.M + 4, this.y + 10 + i * 4.1, 9));
    this.y += hh + 4;
  }
  /** a table: cols [{ label, w (share of the width), align: 'right' }], rows of texts; long cells wrap */
  table(cols, rows, opt = {}) {
    const sz = opt.size || 8.5, lh = sz * 0.43, total = cols.reduce((a, c) => a + (c.w || 1), 0);
    const ws = cols.map(c => (c.w || 1) / total * this.w);
    const xs = ws.map((_, i) => this.M + ws.slice(0, i).reduce((a, b) => a + b, 0));
    const head = () => {
      cols.forEach((c, i) => this.c.text(c.label, c.align === 'right' ? xs[i] + ws[i] - 1.5 : xs[i] + 1, this.y + 3.2, 7.5, { bold: true, align: c.align === 'right' ? 'right' : undefined, color: [0.3, 0.35, 0.37] }));
      this.y += 4.6; this.c.line(this.M, this.y, this.M + this.w, this.y, 0.35);
    };
    this.need(12); head();
    for (const row of rows) {
      const cells = row.map((v, i) => wrapMM(v == null ? '' : String(v), ws[i] - 2.5, sz, row.bold).slice(0, opt.maxLines || 4));
      const hh = Math.max(1, ...cells.map(c => c.length)) * lh + 1.8;
      if (this.need(hh)) head();
      cells.forEach((ls, i) => ls.forEach((l, k) => this.c.text(l, cols[i].align === 'right' ? xs[i] + ws[i] - 1.5 : xs[i] + 1, this.y + 1 + (k + 0.8) * lh, sz, { align: cols[i].align === 'right' ? 'right' : undefined, bold: row.bold })));
      this.y += hh;
      this.c.line(this.M, this.y, this.M + this.w, this.y, 0.1, [0.75, 0.78, 0.78]);
    }
    this.y += 4;
  }
  /** a picture as wide as it may be, at most maxH mm high (a new page when less than minH is left) */
  image(img, maxH = 150, minH = 50) {
    const k0 = Math.min(this.w / img.w, maxH / img.h);
    let w = img.w * k0, hh = img.h * k0;
    if (!this.c || this.H - 13 - this.y < Math.min(hh, minH)) this.page();
    const room = this.H - 13 - this.y;
    if (hh > room) { const k = room / hh; w *= k; hh *= k; }
    this.c.image(img.data, img.pxW, img.pxH, this.M + (this.w - w) / 2, this.y, w, hh);
    this.y += hh + 4;
  }
}

Object.assign(app, {
  /** the rooms of a version with their storey, in storey order */
  tradeRooms(plan) {
    const p = this.project, out = [];
    for (const st of sortedStoreys(p)) for (const r of plan.rooms) if (r.storey === st.id && r.poly && r.poly.length >= 3) out.push({ r, st });
    return out;
  },
  /** what each trade has to do in a version: { rooms: Set of room ids where it has work, … } */
  tradeWork(ver) {
    const p = this.project, plan = ver.plan, rooms = this.tradeRooms(plan), S = qtySettings(p);
    const W = {};
    for (const T of TRADES) W[T.k] = new Set();
    // the wall builder: the Changes against the Original – the rooms changed or added, and those beside a wall or an
    // opening that went or came
    const orig = getOriginal(p);
    const diff = orig && orig.id !== ver.id ? diffPlans(orig.plan, plan, p) : null;
    if (diff) {
      for (const r of diff.rooms.added) W.walls.add(r.id);
      for (const c of diff.rooms.changed) if (c.changes.some(x => WALL_FIELDS.has(x.field))) W.walls.add(c.room.id);
      const touch = (wall, u) => { for (const r of roomsBeside(plan, wall, u)) W.walls.add(r.id); };
      for (const q of [...diff.newParts, ...diff.demoParts]) touch(q.wall, (q.s + q.e) / 2);
      for (const o of [...diff.newOpenings, ...diff.removedOpenings]) touch(o.wall, o.op.pos ?? wallLen(o.wall) / 2);
    }
    const lay = this.activeLayout();
    const kruns = lay ? lay.items.filter(it => furnType(it).kind === 'krun') : [];
    for (const { r, st } of rooms) {
      const q = roomQuantities(plan, r, st, S);
      if (q.tiles.length || floorSpec(r.floor).kind === 'tile') W.tiler.add(r.id);
      const pts = pointsOfRoom(plan, r);
      if (pts.some(isElecPt)) W.elec.add(r.id);
      if (pts.some(isPlumbPt) || (r.heat && r.heat.on)) W.plumb.add(r.id);
      if (kruns.some(it => it.storey === r.storey && pointInPolygon([it.x, it.y], r.poly))) W.kitchen.add(r.id);
      if (q.counted && (q.painted > 0 || q.byBase.paper > 0 || q.ceilPainted > 0 || (q.floorMat !== 'screed' && q.floorMat !== 'casco' && floorSpec(r.floor).kind !== 'tile'))) W.paint.add(r.id);
    }
    // notes and steps marked for a trade bring their rooms in too
    for (const n of p.notes || []) if (n.trade && W[n.trade] && n.room && rooms.some(x => x.r.id === n.room)) W[n.trade].add(n.room);
    return { work: W, diff, orig, rooms, kruns };
  },

  /** ⋯ → Lists → Sheets for a trade… */
  async tradeSheetsSheet() {
    const p = this.project;
    const st = this._tradeSt || (this._tradeSt = { trades: [], verId: null, rooms: 'work', pick: [], walls: true, photos: true, files: 'each' });
    if (!st.verId || !getVersion(p, st.verId)) st.verId = (getVersion(p, p.activeVersionId) || getOriginal(p)).id;
    const body = h('div', { class: 'trades', id: 'trade-sheet' });
    const tradeBox = h('div', { class: 'trade-list', id: 'tr-trades' });
    const roomBox = h('div', { class: 'trade-rooms', id: 'tr-room-list' });
    const status = h('p', { class: 'note-muted', id: 'tr-status' }, t('Each trade gets only his part: plans, wall views, sizes, quantities and the notes marked for him.'));
    const result = h('div', { class: 'actions trade-result', id: 'tr-result' });
    let W = null;
    const paint = () => {
      const ver = getVersion(p, st.verId);
      W = this.tradeWork(ver);
      tradeBox.textContent = '';
      for (const T of TRADES) {
        const n = W.work[T.k].size;
        const cb = h('input', { type: 'checkbox', id: 'tr-' + T.k, 'data-k': T.k, checked: st.trades.includes(T.k) });
        cb.addEventListener('change', () => { st.trades = TRADES.map(x => x.k).filter(k => k === T.k ? cb.checked : st.trades.includes(k)); });
        tradeBox.appendChild(h('label', { class: 'check trade-row' }, cb, h('span', null, h('b', null, t(T.name)), h('small', { class: 'note-muted' }, ' · ' + (n ? t('{n} rooms', { n }) : t('no work found in this version'))))));
      }
      roomBox.textContent = '';
      roomBox.hidden = st.rooms !== 'pick';
      if (st.rooms === 'pick') {
        let last = null;
        for (const { r, st: s2 } of W.rooms) {
          if (s2 !== last) { last = s2; roomBox.appendChild(h('div', { class: 'eyebrow' }, s2.name)); }
          const cb = h('input', { type: 'checkbox', 'data-room': r.id, checked: st.pick.includes(r.id) });
          cb.addEventListener('change', () => { st.pick = st.pick.filter(x => x !== r.id); if (cb.checked) st.pick.push(r.id); });
          roomBox.appendChild(h('label', { class: 'check' }, cb, h('span', null, r.name)));
        }
      }
    };
    const seg = (id, items, key, after) => h('div', { class: 'seg wrap', id }, ...items.map(([k, l]) => { const b = h('button', { type: 'button', 'data-act': 'trade-choice', 'data-k': String(k), 'aria-pressed': String(String(st[key]) === String(k)), onclick: () => { st[key] = k; for (const x of b.parentNode.children) x.setAttribute('aria-pressed', String(x === b)); if (after) after(); } }, l); return b; }));
    const opt = (key, label) => { const cb = h('input', { type: 'checkbox', id: 'tr-opt-' + key, checked: !!st[key] }); cb.addEventListener('change', () => { st[key] = cb.checked; }); return h('label', { class: 'check' }, cb, h('span', null, label)); };
    const verSel = h('select', { class: 'select', id: 'tr-ver' }, ...p.versions.map(v => h('option', { value: v.id, selected: v.id === st.verId }, v.name)));
    verSel.addEventListener('change', () => { st.verId = verSel.value; paint(); });
    const make = h('button', { class: 'btn primary', id: 'tr-make', type: 'button' }, icon('download'), t('Make the sheets'));
    make.onclick = async () => {
      const keys = TRADES.map(x => x.k).filter(k => st.trades.includes(k));
      if (!keys.length) { status.textContent = t('Pick at least one trade.'); return; }
      if (st.rooms === 'pick' && !st.pick.length) { status.textContent = t('Pick at least one room.'); return; }
      make.disabled = true; result.textContent = '';
      try {
        const files = await this.buildTradeSheets({ ...st, trades: keys }, (i, nn, lab) => { status.textContent = t('{a} of {b}: {l} …', { a: i, b: nn, l: lab }); });
        this._lastTradeFiles = files;
        for (const f of files) this.downloadBlob(f.name, f.blob);
        const pages = files.reduce((a, f) => a + f.pages, 0), mb = files.reduce((a, f) => a + f.blob.size, 0) / 1048576;
        status.textContent = t('Ready: {f} files, {n} pages, {s}.', { f: files.length, n: pages, s: mb.toFixed(1).replace('.', ',') + ' MB' });
        // on a phone: share them (a tap of its own – the browser asks for one)
        const can = files.length && window.File && navigator.canShare && navigator.canShare({ files: files.map(f => new File([f.blob], f.name, { type: 'application/pdf' })) });
        for (const f of files) result.appendChild(h('button', { class: 'btn sm tr-file', type: 'button', 'data-act': 'trade-file', 'data-file': f.trade, onclick: () => this.downloadBlob(f.name, f.blob) }, icon('download'), f.label));
        if (can) result.appendChild(h('button', { class: 'btn sm primary', id: 'tr-share', type: 'button', onclick: async () => {
          try { await navigator.share({ files: files.map(f => new File([f.blob], f.name, { type: 'application/pdf' })), title: p.name }); } catch (e) { if (!e || e.name !== 'AbortError') console.error(e); }
        } }, icon('share'), t('Share')));
      } catch (e) { console.error(e); status.textContent = t('The PDF could not be made.'); }
      finally { make.disabled = false; this.dropDrawingView(); }
    };
    body.append(
      h('div', { class: 'field' }, h('span', { class: 'flabel' }, t('For whom')), tradeBox),
      h('div', { class: 'field' }, h('label', { for: 'tr-ver' }, t('House version')), verSel),
      h('div', { class: 'field' }, h('span', { class: 'flabel' }, t('Rooms')), seg('tr-rooms', [['work', t('Where the trade has work')], ['pick', t('Pick rooms')]], 'rooms', paint), roomBox),
      h('div', { class: 'pdf-opts' }, opt('walls', t('Wall views')), opt('photos', t('Photos of the bare walls'))),
      h('div', { class: 'field' }, h('span', { class: 'flabel' }, t('Files')), seg('tr-files', [['each', t('One PDF per trade')], ['one', t('One PDF with a part per trade')]], 'files')),
      h('p', { class: 'note-muted' }, t('No prices on these sheets. Mark a note or a task-board step for a trade and it goes on his sheet.')),
      status, result, h('div', { class: 'actions' }, make));
    paint();
    await UI.dialog({ title: t('Sheets for a trade'), body, wide: true, enterKey: false, actions: [] });
    this.dropDrawingView();
    this.refreshViews(false);
  },

  /** make the sheets: o = { trades, verId, rooms: 'work' | 'pick', pick, walls, photos, files: 'each' | 'one' } →
   *  [{ trade, label, name, blob, pages }] */
  async buildTradeSheets(o, onProgress) {
    const p = this.project, ver = getVersion(p, o.verId) || this.shownVersion();
    const W = this.tradeWork(ver);
    const files = [];
    let pdf = null, nTrade = 0;
    // the sheets read the version through the app's own functions (wall views, photos): show it while they are made
    const hadOwn = Object.prototype.hasOwnProperty.call(this, 'shownVersion');
    const own = this.shownVersion;
    this.shownVersion = () => ver;
    try {
      for (const k of o.trades) {
        const T = tradeOf(k);
        if (!T) continue;
        nTrade++;
        if (onProgress) onProgress(nTrade, o.trades.length, t(T.name));
        if (!pdf || o.files !== 'one') pdf = new PdfWriter();
        const first = pdf.pages.length;
        const rooms = W.rooms.filter(x => (o.rooms === 'pick' ? o.pick.includes(x.r.id) : W.work[k].has(x.r.id)));
        const doc = new TradeDoc(pdf, `${p.name} · ${t(T.name)} · ${ver.name}`);
        await this.tradeCover(doc, T, ver, rooms);
        await this['trade_' + k](doc, { ver, W, rooms, o });
        doc.break();
        this.tradeForYou(doc, T, ver, rooms);
        for (let i = first; i < pdf.pages.length; i++) pdf.pages[i].trade = t(T.name);
        if (o.files !== 'one' || nTrade === o.trades.length) {
          this.tradeFooters(pdf, ver);
          const label = o.files === 'one' ? t('All trades') : t(T.name);
          const name = `${slugify(p.name)}_${slugify(o.files === 'one' ? t('trades') : t(T.file))}_${slugify(ver.name)}_${todayStamp()}.pdf`;
          files.push({ trade: o.files === 'one' ? 'all' : k, label, name, blob: pdf.blob(), pages: pdf.pages.length });
        }
        await new Promise(res => setTimeout(res, 0));
      }
    } finally {
      if (hadOwn) this.shownVersion = own; else delete this.shownVersion;
    }
    return files;
  },

  /** every page: the house, the trade, the version, "planned – check on site", page n of N */
  tradeFooters(pdf, ver) {
    const N = pdf.pages.length, p = this.project;
    pdf.pages.forEach((pg, i) => {
      if (!pg.ctx) return;
      const y = pg.h - 4.5;
      pg.ctx.text(`${p.name} · ${pg.trade || ''} · ${ver.name} · ${fmtDate(Date.now(), false)}`, 12, y, 7, { color: [0.35, 0.38, 0.4] });
      pg.ctx.text(t('Planned – check on site') + ' · ' + t('Page {a} of {b}', { a: i + 1, b: N }), pg.w - 12, y, 7, { align: 'right', bold: true, color: [0.55, 0.35, 0.05] });
    });
  },

  async tradeCover(doc, T, ver, rooms) {
    const p = this.project;
    doc.page();
    doc.c.text(t(T.name), doc.M, doc.y + 6, 22, { bold: true });
    doc.y += 12;
    doc.para(`${p.name} · ${ver.name} · ${fmtDate(Date.now(), false)}`, { size: 11, color: [0.3, 0.35, 0.37], after: 4 });
    doc.box(t('Planned – check on site'), t('These sheets show the plan as drawn in House Planner, not the house as built. Measure on site before you order, cut or drill. Load-bearing walls, permits and the builder\'s details: ask the builder – the app warns, it never decides.'));
    doc.h2(t('Rooms'));
    if (rooms.length) {
      const by = new Map();
      for (const x of rooms) { if (!by.has(x.st)) by.set(x.st, []); by.get(x.st).push(x.r.name); }
      for (const [st, names] of by) doc.para(st.name + ': ' + names.join(', '));
    } else doc.para(t('No rooms with work for this trade in this version.'), { color: [0.35, 0.38, 0.4] });
  },

  /** a floor plan of one storey on a page of its own, to scale, with a scale bar */
  async tradePlanPage(doc, st, title, opt = {}) {
    const p = this.project, ver = opt.version;
    const c = doc.page();
    const DW = doc.w, DH = doc.H - 13 - 30 - 10;
    let bb = this.storeyBBox([opt.plan || ver.plan], st, false) || { minX: 0, minY: 0, maxX: 10, maxY: 10 };
    const pad = 1.6, wm = bb.maxX - bb.minX + pad * 2, hm = bb.maxY - bb.minY + pad * 2;
    let scale = 500;
    for (const sc of [50, 100, 200, 500]) if (wm * 1000 / sc <= DW && hm * 1000 / sc <= DH) { scale = sc; break; }
    c.text(title, doc.M, doc.y + 4, 14, { bold: true });
    c.text(t('Scale') + ' 1:' + scale + ' (A4) · ' + t('Print at 100 %, not "fit to page".'), doc.M, doc.y + 10, 8, { color: [0.3, 0.35, 0.37] });
    const top = doc.y + 14;
    const cv = await this.planPicture(st, DW, DH, scale, { version: ver, plan: opt.plan, bbox: bb, dims: opt.dims !== false, installs: !!opt.installs, diff: opt.diff, basePlan: opt.basePlan });
    c.image(await canvasJpeg(cv), cv.width, cv.height, doc.M, top, DW, DH);
    // scale bar: 5 m (10 m at 1:200 and smaller)
    const L = scale >= 200 ? 10 : 5, step = L / 5, mmPerM = 1000 / scale;
    const sx = doc.W - doc.M - 6 - L * mmPerM, sy = top + DH + 4;
    for (let i = 0; i < 5; i++) c.rect(sx + i * step * mmPerM, sy, step * mmPerM, 1.6, { fill: i % 2 ? [1, 1, 1] : [0.1, 0.1, 0.1], w: 0.2 });
    for (let i = 0; i <= 5; i++) c.text(String(+(i * step).toFixed(1)), sx + i * step * mmPerM, sy - 1.2, 6.5, { align: 'center' });
    c.text('m', sx + L * mmPerM + 2.5, sy + 1.6, 6.5);
    if (opt.legend) c.text(opt.legend, doc.M, sy + 1.6, 7.5, { color: [0.3, 0.35, 0.37] });
    void p;
    doc.break();
  },

  /* ───────── the wall builder / carpenter: the Changes against the Original ───────── */
  async trade_walls(doc, { ver, W, rooms }) {
    const p = this.project, diff = W.diff, plan = ver.plan;
    if (!diff || !diff.count) { doc.h2(t('Changes against the Original')); doc.para(ver.kind === 'original' ? t('This is the Original: there are no changes to make.') : t('This version has no changes against the Original.')); return; }
    const sts = new Set(rooms.map(x => x.st.id));
    const onSt = sid => sts.has(sid);
    const roomNames = (wall, u) => roomsBeside(plan, wall, u).map(r => r.name).join(' / ') || t('outside');
    const roomNamesA = (wall, u) => roomsBeside(W.orig.plan, wall, u).map(r => r.name).join(' / ') || t('outside');
    const stName = sid => (getStorey(p, sid) || {}).name || '';
    for (const st of sortedStoreys(p)) {
      if (!onSt(st.id)) continue;
      const bs = diff.byStorey[st.id];
      if (!bs || !(bs.newLen + bs.demoLen + bs.newDoors + bs.removedDoors + bs.newWindows + bs.removedWindows > 0 || diff.rooms.added.some(r => r.storey === st.id) || diff.rooms.removed.some(r => r.storey === st.id))) continue;
      await this.tradePlanPage(doc, st, t('Changes') + ' · ' + st.name, { version: ver, diff, basePlan: W.orig.plan, legend: t('Red: new walls, doors and windows. Yellow, dashed: walls that go (slopen).') });
    }
    const out = diff.demoParts.filter(q => onSt(q.wall.storey)), inn = diff.newParts.filter(q => onSt(q.wall.storey));
    const wallRows = (list, names) => list.map(q => [stName(q.wall.storey), fmtMM(q.e - q.s) + ' mm', fmtMM(q.wall.t) + ' mm', t(wallKindLabel(q.wall.kind)), names(q.wall, (q.s + q.e) / 2)]);
    const cols = [{ label: t('Storey'), w: 1.2 }, { label: t('Length'), w: 0.8, align: 'right' }, { label: t('Thickness'), w: 0.8, align: 'right' }, { label: t('Kind'), w: 1.2 }, { label: t('Between'), w: 3 }];
    doc.h2(t('Walls that go (slopen)'));
    if (out.length) doc.table(cols, wallRows(out, roomNamesA)); else doc.para(t('None.'));
    doc.h2(t('New walls'));
    if (inn.length) doc.table(cols, wallRows(inn, roomNames)); else doc.para(t('None.'));
    const opRows = (list, names) => list.filter(x => !x.op.leaf && onSt(x.wall.storey)).map(x => [stName(x.wall.storey), x.op.kind === 'window' ? t('Window') : x.op.kind === 'door' ? t('Door') : t('Opening'), `${fmtMM(x.op.w)} × ${fmtMM(x.op.h)} mm` + (x.op.kind === 'window' && x.op.sill ? ' · ' + t('sill {h} mm', { h: fmtMM(x.op.sill) }) : ''), names(x.wall, x.op.pos ?? 0)]);
    const ocols = [{ label: t('Storey'), w: 1.2 }, { label: t('What'), w: 1 }, { label: t('Size (w × h)'), w: 1.8 }, { label: t('In the wall between'), w: 3 }];
    const nOps = opRows(diff.newOpenings, roomNames), gOps = opRows(diff.removedOpenings, roomNamesA);
    doc.h2(t('New doors, windows and openings'));
    if (nOps.length) doc.table(ocols, nOps); else doc.para(t('None.'));
    doc.h2(t('Doors and openings to fill in (dichtzetten)'));
    if (gOps.length) doc.table(ocols, gOps); else doc.para(t('None.'));
    const ids = new Set(rooms.map(x => x.r.id));
    const rr = [
      ...diff.rooms.added.filter(r => ids.has(r.id)).map(r => [stName(r.storey), r.name, t('New room'), fmtArea(roomArea(r))]),
      ...diff.rooms.removed.filter(r => onSt(r.storey)).map(r => [stName(r.storey), r.name, t('Room goes'), fmtArea(roomArea(r))]),
      ...diff.rooms.changed.filter(c => ids.has(c.room.id) && c.changes.some(x => WALL_FIELDS.has(x.field))).map(c => [stName(c.room.storey), c.room.name, c.changes.filter(x => WALL_FIELDS.has(x.field)).map(x => t(x.field) + ': ' + (x.from || '—') + ' → ' + (x.to || '—')).join('; '), fmtArea(roomArea(c.room))]),
    ];
    doc.h2(t('Rooms affected'));
    if (rr.length) doc.table([{ label: t('Storey'), w: 1.2 }, { label: t('Room'), w: 1.5 }, { label: t('What changes'), w: 5 }, { label: t('Area'), w: 0.8, align: 'right' }], rr); else doc.para(t('None.'));
    doc.para(t('Before a wall goes: is it load-bearing? Ask the builder or the constructor – the app does not know.'), { bold: true, color: [0.55, 0.35, 0.05] });
  },

  /* ───────── the tiler ───────── */
  async trade_tiler(doc, { ver, rooms, o }) {
    const p = this.project, plan = ver.plan, S = qtySettings(p);
    const sum = new Map(), add = (key, what, n, unit) => { const g = sum.get(key) || { what, n: 0, unit }; g.n += n; sum.set(key, g); };
    const perRoom = [];
    for (const { r, st } of rooms) {
      const q = roomQuantities(plan, r, st, S), F = floorSpec(r.floor);
      const rows = [];
      for (const k of q.tiles) {
        const T = k.T, glue = k.area * (Math.max(T.w, T.h) >= 0.6 ? TILE_GLUE.big : TILE_GLUE.wall), gr = groutKg(k.area, T.w, T.h, T.joint || 0, TILE_DEPTH.wall);
        rows.push([t('Wall tiles') + ' · ' + tileLabel(T) + (T.to > 0 ? ' · ' + t('to {h}', { h: fmtMM(T.to) + ' mm' }) : ' · ' + t('full height')), fmtArea(k.area), k.grid ? t('{w} whole, {c} cut', { w: k.whole, c: k.cut }) : '', t('{n} tiles', { n: k.tiles }) + (T.waste ? ' (+' + T.waste + ' %)' : ''), fmtKg(glue), fmtKg(gr)]);
        add('w|' + tileKey(T), t('Wall tiles') + ' · ' + tileLabel(T), k.tiles, t('tiles'));
        add('glue', t('Tile adhesive (estimate)'), glue, 'kg'); add('grout', t('Grout (estimate)'), gr, 'kg');
      }
      if (F.kind === 'tile') {
        const big = Math.max(F.l || 0, F.w || 0) >= 0.6, glue = q.floor * (big ? TILE_GLUE.big : TILE_GLUE.floor), gr = groutKg(q.floor, F.l || 0.3, F.w || 0.3, FLOOR_JOINT, TILE_DEPTH.floor);
        const ft = q.floorTiles;
        const lab = t('Floor tiles') + (F.l ? ` · ${fmtMM(F.l)} × ${fmtMM(F.w)} mm` : '') + (q.floorPat ? ' · ' + q.floorPat : '');
        rows.push([lab, fmtArea(q.floor), ft ? t('{w} whole, {c} cut', { w: ft.whole, c: ft.cut }) : '', ft ? t('{n} tiles', { n: ft.tiles }) + ' (+' + q.floorWaste + ' %)' : fmtArea(q.floorBuy) + ' (+' + q.floorWaste + ' %)', fmtKg(glue), fmtKg(gr)]);
        if (ft) add('f|' + lab, lab, ft.tiles, t('tiles')); else add('fa|' + lab, lab, q.floorBuy, 'm²');
        add('glue', t('Tile adhesive (estimate)'), glue, 'kg'); add('grout', t('Grout (estimate)'), gr, 'kg');
      }
      perRoom.push({ r, st, rows });
    }
    doc.h2(t('Tiles per room'));
    const cols = [{ label: t('What'), w: 3.6 }, { label: t('Area'), w: 0.9, align: 'right' }, { label: t('Pieces in the grid'), w: 1.4 }, { label: t('To buy'), w: 1.3 }, { label: t('Adhesive'), w: 0.8, align: 'right' }, { label: t('Grout'), w: 0.8, align: 'right' }];
    const rowsAll = [];
    for (const x of perRoom) { if (!x.rows.length) continue; rowsAll.push(Object.assign([`${x.r.name} (${x.st.name})`, '', '', '', '', ''], { bold: true })); rowsAll.push(...x.rows); }
    if (rowsAll.length) doc.table(cols, rowsAll); else doc.para(t('No tiles in these rooms.'));
    if (sum.size) {
      // the tiles as the quantities list adds them up (all pieces first, the extra once), then adhesive and grout
      const ids = new Set(rooms.map(x => x.r.id));
      const Q = houseQuantities(p, { ...plan, rooms: plan.rooms.filter(r => ids.has(r.id)) });
      const tq = Q.materials.filter(m => String(m.key).startsWith('tiles|') || (m.group === 'floor' && /^floor\|/.test(m.key) && floorSpec({ material: m.key.split('|')[1] }).kind === 'tile'));
      doc.h2(t('Together'));
      doc.table([{ label: t('What'), w: 2.6 }, { label: t('Details'), w: 4 }, { label: t('Amount'), w: 1, align: 'right' }], [...tq.map(m => [m.what, m.detail || '', m.show]), ...['glue', 'grout'].filter(k => sum.has(k)).map(k => [sum.get(k).what, '', fmtKg(sum.get(k).n)])]);
    }
    doc.para(t('Adhesive and grout are estimates: adhesive {a} kg/m² on walls, {b} kg/m² on floors ({c} for tiles of 60 cm and more); grout by the joint, {d} mm deep on walls and {e} mm on floors. The bag\'s own figures count.', { a: TILE_GLUE.wall, b: TILE_GLUE.floor, c: TILE_GLUE.big, d: TILE_DEPTH.wall, e: TILE_DEPTH.floor }), { size: 8, color: [0.35, 0.38, 0.4] });
    // per room: the tiled floor from its start, each tiled wall with the grid and the cuts, the photos of the bare walls
    if (o.walls) for (const { r } of rooms) await this.wallViewPages(doc.pdf, r, { only: D => !!D.tiles, photos: o.photos });
    doc.break();
  },

  /* ───────── the electrician and the plumber / heating fitter: plans with only their points ───────── */
  async tradePoints(doc, { ver, rooms, o }, isMine, kind) {
    const p = this.project, plan = ver.plan, ids = new Set(rooms.map(x => x.r.id));
    const mine = (plan.points || []).filter(pt => { if (!isMine(pt)) return false; const r = pointRoom(plan, pt); return r ? ids.has(r.id) : rooms.some(x => x.st.id === pt.storey); });
    const only = { ...plan, points: mine };
    if (kind === 'elec') doc.para(t('Switches and sockets in this version: {c}', { c: t(elecColor(plan)[1]) }));
    // the legend: every kind on these sheets, with its count
    const counts = pointCounts(mine);
    doc.h2(t('Legend and totals'));
    if (counts.length) doc.table([{ label: t('What'), w: 4 }, { label: t('Number'), w: 1, align: 'right' }], counts.map(c => [countLabel(c), c.kind === 'socket' ? t('{n} outlets', { n: c.outlets }) : String(c.boxes)]));
    else doc.para(t('None in these rooms.'));
    for (const st of sortedStoreys(p)) {
      if (!mine.some(pt => pt.storey === st.id)) continue;
      await this.tradePlanPage(doc, st, (kind === 'elec' ? t('Electrics') : t('Water, drains and heating')) + ' · ' + st.name, { version: ver, plan: only, installs: true, dims: false, legend: t('Heights in the lists: from the finished floor to the middle of the box (a unit: its underside).') });
    }
    // per room: the counts and every point with its height
    doc.h2(t('Per room'));
    const cols = [{ label: t('What'), w: 3.2 }, { label: t('Height'), w: 1, align: 'right' }, { label: t('Label'), w: 1.4 }, { label: t('Note'), w: 2.4 }];
    for (const { r, st } of rooms) {
      const pts = mine.filter(pt => pointRoom(plan, pt) === r);
      const heat = kind === 'plumb' && r.heat && r.heat.on;
      if (!pts.length && !heat) continue;
      doc.need(20);
      doc.para(`${r.name} (${st.name})`, { bold: true, size: 10, after: 0.5 });
      if (pts.length) {
        doc.para(pointCounts(pts).map(countLabel).join(' · '), { size: 8.5, color: [0.3, 0.35, 0.37], after: 1 });
        doc.table(cols, pts.map(pt => [ptName(pt), ptKind(pt).ceil ? t('ceiling') : fmtMM(ptHeight(pt, plan, st)) + ' mm', pt.label || '', pt.note || '']));
      }
      if (heat) { const R = floorHeatR(r.floor || {}); doc.para(t('Floor heating') + (r.heat.zone ? ' · ' + r.heat.zone : '') + ' · ' + t(floorLabel((r.floor || {}).material || 'screed')) + (R.verdict !== 'none' ? ' · R ' + fmtR(R.r) + ' m²K/W · ' + (R.verdict === 'bad' ? t('too insulating for floor heating') : R.verdict === 'good' ? t('good') : t('acceptable')) : ''), { size: 8.5 }); }
    }
    // points that lie in no room (a wall moved past them, or outside): listed too, never dropped
    const loose = mine.filter(pt => !pointRoom(plan, pt));
    if (loose.length) {
      doc.need(20);
      doc.para(t('Not in a room – check where it goes'), { bold: true, size: 10, after: 0.5 });
      doc.table([{ label: t('What'), w: 3.2 }, { label: t('Storey'), w: 1 }, { label: t('Height'), w: 1, align: 'right' }, { label: t('Label'), w: 1.4 }, { label: t('Note'), w: 2.4 }], loose.map(pt => { const st = getStorey(p, pt.storey); return [ptName(pt), st ? st.name : '', ptKind(pt).ceil ? t('ceiling') : fmtMM(ptHeight(pt, plan, st)) + ' mm', pt.label || '', pt.note || '']; }));
    }
    // connection points, own groups, units
    const conn = mine.filter(pt => pt.kind === 'connect' || pt.kind === 'unit' || pt.kind === 'manifold' || (pt.kind === 'socket' && (pt.sub === 'perilex' || pt.sub === 'group')) || (pt.kind === 'water' && pt.sub));
    if (conn.length) {
      doc.h2(kind === 'elec' ? t('Connection points, own groups and units') : t('Connection points and units'));
      doc.table([{ label: t('What'), w: 3 }, { label: t('Room'), w: 2 }, { label: t('Height'), w: 1, align: 'right' }, { label: t('Label'), w: 2 }], conn.map(pt => { const r = pointRoom(plan, pt); const st = getStorey(p, pt.storey); return [ptName(pt), r ? r.name : st ? st.name : '', ptKind(pt).ceil ? t('ceiling') : fmtMM(ptHeight(pt, plan, st)) + ' mm', [pt.label, pt.note].filter(Boolean).join(' · ')]; }));
    }
    if (kind === 'plumb') {
      const heated = rooms.filter(x => x.r.heat && x.r.heat.on);
      if (heated.length) {
        doc.h2(t('Floor heating zones and the check'));
        doc.table([{ label: t('Room'), w: 2 }, { label: t('Heating zone'), w: 2 }, { label: t('Floor'), w: 1.6 }, { label: 'R (m²K/W)', w: 0.9, align: 'right' }, { label: t('Check'), w: 2 }],
          heated.map(({ r }) => { const R = floorHeatR(r.floor || {}); return [r.name, r.heat.zone || '—', t(floorLabel((r.floor || {}).material || 'screed')), R.verdict === 'none' ? '—' : fmtR(R.r), R.verdict === 'none' ? t('the screed as it is') : R.verdict === 'bad' ? t('too insulating for floor heating') : R.verdict === 'good' ? t('good') : t('acceptable')]; }));
        doc.para(t('ISSO 49: at most 0.15 m²K/W, advised 0.10 or less.'), { size: 8, color: [0.35, 0.38, 0.4] });
      }
    }
    // the walls with their points: heights and distances from the corner
    if (o.walls) for (const { r } of rooms) await this.wallViewPages(doc.pdf, r, { only: D => D.pts.some(P => isMine(P.pt)), floor: false, photos: o.photos });
    doc.break();
  },
  async trade_elec(doc, a) { await this.tradePoints(doc, a, isElecPt, 'elec'); },
  async trade_plumb(doc, a) { await this.tradePoints(doc, a, isPlumbPt, 'plumb'); },

  /* ───────── the kitchen fitter ───────── */
  async trade_kitchen(doc, { ver, W, rooms, o }) {
    const plan = ver.plan, lay = this.activeLayout(), ids = new Set(rooms.map(x => x.r.id));
    const list = W.kruns.filter(it => rooms.some(x => x.r.storey === it.storey && pointInPolygon([it.x, it.y], x.r.poly)));
    if (!list.length) { doc.h2(t('Kitchen parts list')); doc.para(t('There is no kitchen in these rooms in the furniture layout {l}.', { l: lay ? lay.name : '' })); return; }
    const p = this.project, ceil = it => { const st = getStorey(p, it.storey); return st ? (st.wallHeight || DEFAULTS.wallHeight) : DEFAULTS.wallHeight; };
    const D = { list, ...kitchenParts(list, ceil) };
    doc.h2(t('Top view') + ' · ' + t('Furniture layout') + ': ' + (lay ? lay.name : ''));
    const svg = this.kitchenTopSvg(D);
    if (svg) {
      const host = h('div', { style: { position: 'fixed', left: '-9000px', top: '0', width: '1600px' } });
      host.innerHTML = svg; document.body.appendChild(host);
      try { doc.image(await svgJpeg(host.firstElementChild, 2000), 110, 60); } finally { host.remove(); }
    }
    doc.para(t('The numbers (run.unit) are the same in the top view and the list.'), { size: 8, color: [0.35, 0.38, 0.4] });
    doc.h2(t('Kitchen parts list'));
    let last = null;
    const rows = [];
    for (const r of D.rows) {
      if (r.sec !== last) { last = r.sec; rows.push(Object.assign([t(r.sec), '', '', '', '', '', '', ''], { bold: true })); }
      rows.push(Object.assign([this.kitchenPartsCell(r.no), t(r.part), t(r.type), this.kitchenPartsCell(r.w), this.kitchenPartsCell(r.d), this.kitchenPartsCell(r.h), this.kitchenPartsCell(r.qty), r.note], { bold: r.type === 'Total' }));
    }
    doc.table([{ label: t('No.'), w: 0.7 }, { label: t('Part'), w: 2 }, { label: t('Type'), w: 1.4 }, { label: t('Width mm'), w: 0.8, align: 'right' }, { label: t('Depth mm'), w: 0.8, align: 'right' }, { label: t('Height mm'), w: 0.8, align: 'right' }, { label: t('Number'), w: 0.7, align: 'right' }, { label: t('Details'), w: 3 }], rows, { size: 8 });
    doc.para(t('Not in the app') + ': ' + t('shelves, hinges of pairs of doors, drilling, joints of the worktop, tap hole size, colours by name') + '. ' + t('Sizes are as drawn in the app, without gaps between fronts.'), { size: 8, color: [0.35, 0.38, 0.4] });
    // the connections in the kitchen: water, drains, own groups, hood
    const pts = (plan.points || []).filter(pt => { const r = pointRoom(plan, pt); return r && ids.has(r.id); });
    doc.h2(t('Connection points in the kitchen'));
    if (pts.length) doc.table([{ label: t('What'), w: 3 }, { label: t('Room'), w: 1.6 }, { label: t('Height'), w: 1, align: 'right' }, { label: t('Label'), w: 2 }], pts.map(pt => { const r = pointRoom(plan, pt), st = getStorey(p, pt.storey); return [ptName(pt), r.name, ptKind(pt).ceil ? t('ceiling') : fmtMM(ptHeight(pt, plan, st)) + ' mm', [pt.label, pt.note].filter(Boolean).join(' · ')]; }));
    else doc.para(t('None in these rooms.'));
    if (o.walls) for (const { r } of rooms) await this.wallViewPages(doc.pdf, r, { floor: false, photos: o.photos });
    doc.break();
  },

  /* ───────── the painter / floor layer ───────── */
  async trade_paint(doc, { ver, rooms }) {
    const p = this.project, plan = ver.plan, S = qtySettings(p);
    const colLabel = (name, color) => name ? name + (color && !String(name).includes(color) ? ' (' + color + ')' : '') : (color || t('Paint'));
    const rows = [];
    for (const { r, st } of rooms) {
      const q = roomQuantities(plan, r, st, S);
      const walls = q.colours.filter(c => c.area > 0.05).map(c => colLabel(c.name, c.color) + ': ' + fmtArea(c.area));
      if (q.byBase.renovlies > 0.05) walls.push(t('Renovlies') + ': ' + fmtArea(q.byBase.renovlies));
      for (const e of q.papers) walls.push((e.fill ? t('Photo wallpaper') : t('Wallpaper')) + (e.P.name ? ' · ' + e.P.name : '') + ': ' + fmtArea(e.area));
      const ceil = q.ceilPainted > 0 ? colLabel(q.ceilName, q.ceilColor) + ': ' + fmtArea(q.ceilPainted) : '—';
      const F = floorSpec(r.floor);
      const fl = q.floorMat === 'screed' || q.floorMat === 'casco' ? t(floorLabel(q.floorMat)) : F.kind === 'tile' ? t('Tiles (the tiler)') : (q.floorProd ? q.floorProd.name.trim() : t(floorLabel(q.floorMat)) + (q.floorPat ? ' · ' + q.floorPat : '')) + ': ' + fmtArea(q.floor) + ' → ' + fmtArea(q.floorBuy) + (q.floorProd && q.floorProd.pack > 0 ? ' · ' + t('{n} packs', { n: Math.ceil(q.floorBuy / q.floorProd.pack - 1e-9) }) : '');
      rows.push([`${r.name} (${st.name})`, walls.join('; ') || '—', ceil, fl, q.skirting > 0.05 ? fmtM(q.skirting) : '—']);
    }
    doc.h2(t('Per room'));
    if (rows.length) doc.table([{ label: t('Room'), w: 1.6 }, { label: t('Walls'), w: 3 }, { label: t('Ceiling'), w: 1.8 }, { label: t('Floor'), w: 2.6 }, { label: t('Skirting'), w: 0.8, align: 'right' }], rows);
    else doc.para(t('No paint or floors in these rooms.'));
    // the materials of these rooms, added up as the quantities list does it (without tiles and installations)
    const ids = new Set(rooms.map(x => x.r.id));
    const Q = houseQuantities(p, { ...plan, rooms: plan.rooms.filter(r => ids.has(r.id)) });
    const M = Q.materials.filter(m => ['paint', 'ceil', 'floor'].includes(m.group) || (m.group === 'wall' && !String(m.key).startsWith('tiles|')))
      .filter(m => !(m.group === 'floor' && /^floor\|/.test(m.key) && floorSpec({ material: m.key.split('|')[1] }).kind === 'tile'));
    if (M.length) {
      doc.h2(t('Materials for these rooms'));
      doc.table([{ label: t('What'), w: 2.6 }, { label: t('Details'), w: 4 }, { label: t('Amount'), w: 1, align: 'right' }], M.map(m => [m.what, m.detail || '', m.show]));
      doc.para(t('Paint for {n} coats; the rates are in Quantities and materials.', { n: S.wallCoats }), { size: 8, color: [0.35, 0.38, 0.4] });
    }
  },

  /** the notes and task-board steps marked for this trade, and the hidden pipes and cables he should know about */
  tradeForYou(doc, T, ver, rooms) {
    const p = this.project, ids = new Set(rooms.map(x => x.r.id));
    const inRooms = n => !n.room || ids.has(n.room);
    const notes = (p.notes || []).filter(n => n.trade === T.k && !DIARY_TYPES.has(n.type) && n.status !== 'done' && (!n.versionId || n.versionId === ver.id) && inRooms(n));
    doc.h2(t('Notes for you'));
    if (notes.length) doc.table([{ label: t('Kind'), w: 1 }, { label: t('Note'), w: 5 }, { label: t('Where'), w: 1.8 }, { label: t('Photos'), w: 0.7, align: 'right' }],
      notes.map(n => [noteTypeLabel(n.type) + (n.type === 'snag' && n.no ? ' #' + n.no : ''), n.text || '', this.noteWhere(n) || '', (n.photos || []).length ? String(n.photos.length) : '']), { maxLines: 8 });
    else doc.para(t('No notes marked for this trade. (In a note: For a trade.)'), { color: [0.35, 0.38, 0.4] });
    const runs = T.k === 'elec' ? ELEC_RUNS : T.k === 'plumb' ? PLUMB_RUNS : null;
    const hidden = runs ? (p.notes || []).filter(n => n.type === 'hidden' && (n.runs || []).some(k => runs.has(k)) && inRooms(n)) : [];
    if (hidden.length) {
      doc.h2(t('Hidden pipes and cables (building diary)'));
      doc.table([{ label: t('Date'), w: 1 }, { label: t('What'), w: 2.4 }, { label: t('Note'), w: 4 }, { label: t('Where'), w: 1.6 }],
        hidden.map(n => [n.date || '', [t((HIDDEN_IN.find(x => x[0] === n.inside) || HIDDEN_IN[0])[1]), ...(n.runs || []).map(k => t((HIDDEN_RUNS.find(x => x[0] === k) || ['', k])[1]))].join(' · '), n.text || '', this.noteWhere(n) || '']));
    }
    const TB = tasksOf(p), rows = [];
    for (const ph of TB.phases) for (const s of ph.steps) {
      if (s.trade !== T.k) continue;
      const left = [], done = [];
      for (const { r } of rooms) { const c = cellOf(TB, r.id, s.id), stt = cellState(c); if (stt === 'skip') continue; (stt === 'done' ? done : left).push(r.name + (stt === 'doing' ? ' (' + t('busy') + ')' : '')); }
      rows.push([s.name, ph.name, s.who || '', left.join(', ') || '—', done.join(', ') || '—']);
    }
    doc.h2(t('Your steps on the task board'));
    if (rows.length) doc.table([{ label: t('Step'), w: 2.2 }, { label: t('Phase'), w: 1.6 }, { label: t('Who'), w: 1.2 }, { label: t('Still to do'), w: 2.6 }, { label: t('Done'), w: 2 }], rows);
    else doc.para(t('No task-board steps marked for this trade. (Task board → Phases and steps.)'), { color: [0.35, 0.38, 0.4] });
  },
});

/** the rooms either side of a wall at u metres along it */
function roomsBeside(plan, wall, u) {
  const L = wallLen(wall);
  if (!(L > 0.01)) return [];
  const d = wallDir(wall), n = V.perp(d), m = V.add(wall.a, V.mul(d, clamp(u, 0, L)));
  const out = [];
  for (const side of [1, -1]) {
    const q = V.add(m, V.mul(n, side * (wall.t / 2 + 0.12)));
    let best = null;
    for (const r of plan.rooms) if (r.storey === wall.storey && r.poly && pointInPolygon(q, r.poly) && (!best || roomArea(r) < roomArea(best))) best = r;
    if (best && !out.includes(best)) out.push(best);
  }
  return out;
}
const wallKindLabel = k => ({ exterior: 'Outside wall', interior: 'Inside wall', partition: 'Partition wall', insulation: 'Insulation' })[k] || 'Wall';

/* a note can be marked for a trade: its details get a "For a trade" field (an optional note.trade) */
{
  const notePanel0 = app.notePanel;
  app.notePanel = function (el, n) {
    notePanel0.call(this, el, n);
    if (DIARY_TYPES.has(n.type)) return;
    const ro = this.noteLocked(n);
    const sel = h('select', { class: 'select', id: 'f-note-trade', disabled: ro }, h('option', { value: '' }, t('No trade')), ...TRADES.map(T => h('option', { value: T.k, selected: n.trade === T.k }, t(T.name))));
    sel.onchange = () => this.updateNote(n.id, x => { if (sel.value) x.trade = sel.value; else delete x.trade; });
    const sec = h('div', { class: 'insp-sec note-trade' }, h('div', { class: 'field' }, h('label', { for: 'f-note-trade' }, t('For a trade')), sel),
      h('p', { class: 'note-muted' }, t('It then goes on that trade\'s sheet (⋯ → Sheets for a trade).')));
    // after "Belongs to" (the last section is Made / Changed)
    const secs = el.querySelectorAll(':scope > .insp-sec');
    const lastSec = secs[secs.length - 1];
    if (lastSec) el.insertBefore(sec, lastSec); else el.appendChild(sec);
  };
}
