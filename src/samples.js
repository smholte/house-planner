/* ───────────── samples.js — the sample board of a room (I30, task 0065) ─────────────
   Photos of the samples (a tile, a floor plank, a paint card with its RAL / NCS code, a tap, a kitchen front) next to
   the finish chosen in the app and a small 3D picture of the room: to show at home, or full screen on the phone in the
   shop. Like the photos of the bare walls (wallviews.js) they belong to the house, not to one version:
     project.samples = [{ id, room, for, name, code, shop, link, note, price, status, photo, thumb, w, h, created, updated }]
       for: 'floor' | 'walls' | 'tiles' | 'ceiling' | 'kitchen' | 'other' (the room's finish it is a sample of);
       status: 'chosen' | 'maybe' | 'no'; price: euros or null (left out of viewer copies); photo, thumb: Assets
     project.samplePics = [{ id, room, asset, w, h, at, versionId, versionName }] – the room's 3D picture, one per room,
       made on demand (640 px, a JPEG Asset).
   Both are optional (an older house has neither and opens unchanged). The photo is made smaller on the device as a wall
   photo (≤ 1600 px + a thumbnail, shrinkWallPhoto); export, backup, merge and viewer copies carry them (assetIdsOf). */

const SAMPLE_FOR = [['floor', 'Floor'], ['walls', 'Walls'], ['tiles', 'Tiles'], ['ceiling', 'Ceiling'], ['kitchen', 'Kitchen'], ['other', 'Other']];
const SAMPLE_STATUS = [['chosen', 'Chosen'], ['maybe', 'Maybe'], ['no', 'No']];
const SB_STATUS_COL = { chosen: '#2E8B57', maybe: '#C98A14', no: '#9A9A9A' };
const SB_PIC = 640;
/** a sample's group and status; values this app does not know (a newer or hand-edited file) count as other / maybe */
const sampleFor = x => SAMPLE_FOR.some(y => y[0] === x.for) ? x.for : 'other';
const sbCol = k => SB_STATUS_COL[k] || SB_STATUS_COL.maybe;

/** a room's samples: by the finish they are for, chosen first */
function samplesOf(p, roomId) {
  const fo = k => Math.max(0, SAMPLE_FOR.findIndex(x => x[0] === k)) + (SAMPLE_FOR.some(x => x[0] === k) ? 0 : SAMPLE_FOR.length), so = k => Math.max(0, SAMPLE_STATUS.findIndex(x => x[0] === k));
  return ((p && p.samples) || []).filter(x => x && x.room === roomId)
    .sort((a, b) => fo(a.for) - fo(b.for) || so(a.status) - so(b.status) || (a.created || 0) - (b.created || 0));
}
/** the room's 3D picture: the newest (after a merge a room can have two) */
const samplePicOf = (p, roomId) => ((p && p.samplePics) || []).filter(x => x && x.room === roomId).sort((a, b) => (b.at || 0) - (a.at || 0))[0] || null;
const sampleStatusLabel = k => t((SAMPLE_STATUS.find(x => x[0] === k) || SAMPLE_STATUS[1])[1]);
const sampleForLabel = k => t((SAMPLE_FOR.find(x => x[0] === k) || SAMPLE_FOR[5])[1]);
const sampleLink = s => /^https?:\/\/\S+$/i.test(String(s || '').trim()) ? String(s).trim() : '';

/** the kitchen runs standing in a room (the furniture layout shown) */
function kitchenRunsIn(app, r) {
  const lay = app.activeLayout && app.activeLayout();
  if (!lay || !r.poly || r.poly.length < 3) return [];
  return lay.items.filter(f => f.storey === r.storey && furnType(f).kind === 'krun' && pointInPolygon([f.x, f.y], r.poly));
}

/** what the app has chosen for one of a room's finishes: [{ color, label, sub }] (empty: nothing to show) */
function appFinishOf(app, plan, r, key) {
  if (key === 'floor') {
    const m = FLOOR_MATERIALS.find(x => x.id === r.floor.material);
    const prod = r.floor.product && r.floor.product.name;
    return [{ color: r.floor.color || (m && m.color) || '#B9B5AC', label: m ? t(m.label) : t('Floor'), sub: prod || '' }];
  }
  if (key === 'walls') {
    const F = roomFinish(r);
    const base = (COVERINGS.find(x => x[0] === F.base) || COVERINGS[0])[1];
    const out = [{ color: F.color, label: F.name || F.color.toUpperCase(), sub: t(base) + (F.paper && F.paper.name ? ' · ' + F.paper.name : '') }];
    // walls with a finish of their own on this room's side
    const own = new Map();
    for (const w of plan.walls) { const f = w.fin && w.fin[r.id]; if (f && f.color) own.set(f.color.toLowerCase() + '|' + (f.name || ''), f); }
    for (const f of own.values()) if (f.color.toLowerCase() !== F.color.toLowerCase()) out.push({ color: f.color, label: f.name || f.color.toUpperCase(), sub: t('one wall') });
    return out;
  }
  if (key === 'tiles') {
    const T = r.tiles;
    if (!T) return [];
    const size = T.w && T.h ? `${Math.round(T.w * 1000)} × ${Math.round(T.h * 1000)} mm` : '';
    return [{ color: T.color || TILE_DEFAULT.color, label: T.name || t('Wall tiles'), sub: [size, T.to ? t('to {h}', { h: fmtM(T.to) }) : t('full height')].filter(Boolean).join(' · ') }];
  }
  if (key === 'ceiling') {
    const fin = (CEIL_FINISHES.find(x => x[0] === (r.ceilingFinish || 'paint')) || CEIL_FINISHES[0])[1];
    const c = r.ceilingColor || CEIL_DEFAULT;
    return [{ color: c, label: r.ceilingName || c.toUpperCase(), sub: t(fin) }];
  }
  if (key === 'kitchen') {
    const runs = kitchenRunsIn(app, r);
    if (!runs.length) return [];
    const f = runs[0];
    const top = f.top || furnType(f).top || '#4A4744';
    return [{ color: f.color || '#E9E6E0', label: t('Fronts'), sub: (f.color || '#E9E6E0').toUpperCase() }, { color: top, label: t('Worktop'), sub: top.toUpperCase() }];
  }
  return [];
}

/** the groups a room's board shows: the finishes it has, and any group a sample is linked to */
function sampleGroups(app, plan, r) {
  const list = samplesOf(app.project, r.id);
  return SAMPLE_FOR.map(([k]) => ({ key: k, label: sampleForLabel(k), fin: appFinishOf(app, plan, r, k), items: list.filter(x => sampleFor(x) === k) }))
    .filter(g => g.items.length || g.key === 'floor' || g.key === 'walls' || g.key === 'ceiling' || g.fin.length);
}

/** text cut to a width on a canvas, with … */
function sbFit(g, s, w) {
  s = String(s || '');
  if (g.measureText(s).width <= w) return s;
  while (s.length > 1 && g.measureText(s + '…').width > w) s = s.slice(0, -1);
  return s + '…';
}

Object.assign(app, {
  /** room details: the samples of this room in short, and the button to its board */
  roomSamplesSection(el, r) {
    const p = this.project, list = samplesOf(p, r.id), chosen = list.filter(x => x.status === 'chosen').length;
    const thumbs = list.filter(x => x.thumb || x.photo).slice(0, 6);
    const sec = h('div', { class: 'insp-sec sb-sec' },
      h('div', { class: 'eyebrow' }, t('Samples')),
      h('p', { class: 'note-muted', id: 'sb-count' }, list.length ? t('Samples: {n} · chosen: {c}', { n: list.length, c: chosen }) : t('No samples yet. Photograph a tile, a paint card or a front in the shop and keep it here, next to what you chose in the app.')));
    if (thumbs.length) {
      const strip = h('div', { class: 'sb-mini' });
      sec.appendChild(strip);
      Assets.ensure(thumbs.map(x => x.thumb || x.photo)).then(() => {
        for (const x of thumbs) { const a = Assets.get(x.thumb) || Assets.get(x.photo); if (a) strip.appendChild(h('img', { src: a.url, alt: '', class: 'sb-mini-th', title: x.name || '' })); }
      });
    }
    sec.appendChild(h('div', { class: 'actions' }, h('button', { class: 'btn sm', id: 'f-samples', onclick: () => this.sampleBoard(r) }, icon('image'), t('Sample board'))));
    el.appendChild(sec);
  },

  /** the sample board of room r: the 3D picture, per finish the app's choice and the samples; add, edit, show */
  async sampleBoard(r0) {
    const ro = !!this.project.viewer;
    const roomNow = () => this.shownVersion().plan.rooms.find(x => x.id === r0.id) || r0;
    const body = h('div', { class: 'sb-board', 'data-room': r0.id });
    const paint = async () => {
      const r = roomNow(), p = this.project, plan = this.shownVersion().plan;
      const groups = sampleGroups(this, plan, r), pic = samplePicOf(p, r.id);
      const all = samplesOf(p, r.id);
      await Assets.ensure([...all.map(x => x.thumb || x.photo), pic && pic.asset].filter(Boolean));
      body.textContent = '';
      // the 3D picture
      const pa = pic && Assets.get(pic.asset);
      body.appendChild(h('div', { class: 'sb-top' },
        h('div', { class: 'sb-pic' }, pa ? h('img', { src: pa.url, alt: t('3D picture of {r}', { r: r.name }), class: 'sb-pic-img' }) : h('span', { class: 'note-muted' }, t('No 3D picture yet.'))),
        h('div', { class: 'sb-pic-side' },
          pa ? h('p', { class: 'note-muted sb-pic-note' }, t('3D picture of {v}, {d}', { v: pic.versionName || '', d: fmtDate(pic.at, false) })) : h('p', { class: 'note-muted' }, t('A small picture of the room in 3D with the finishes chosen in the app, beside the samples.')),
          ro ? null : h('button', { class: 'btn sm', id: 'sb-pic-make', onclick: async () => { if (await this.makeSamplePic(r)) paint(); } }, icon('cube'), pic ? t('Make it again') : t('Make 3D picture')))));
      // per finish: the app's choice, then the samples
      for (const g of groups) {
        const grid = h('div', { class: 'sb-tiles' });
        for (const x of g.items) {
          const a = Assets.get(x.thumb) || Assets.get(x.photo);
          const link = sampleLink(x.link);
          grid.appendChild(h('div', { class: 'sb-tile st-' + (x.status || 'maybe'), 'data-id': x.id },
            h('button', { class: 'sb-photo', 'aria-label': t('Show photo'), onclick: () => this.sampleViewer(all.filter(y => y.photo), Math.max(0, all.filter(y => y.photo).indexOf(x))), disabled: !x.photo },
              a ? h('img', { src: a.url, alt: '', loading: 'lazy' }) : h('span', { class: 'sb-nophoto' }, icon('camera'))),
            h('div', { class: 'sb-tinfo' },
              h('span', { class: 'sb-st', style: { background: sbCol(x.status) } }, sampleStatusLabel(x.status)),
              h('b', { class: 'sb-name' }, x.name || t('Sample')),
              x.code ? h('span', { class: 'sb-code num' }, x.code) : null,
              x.shop ? h('span', { class: 'sb-shop' }, x.shop) : null,
              x.price != null ? h('span', { class: 'sb-price num' }, fmtEuro(x.price)) : null,
              link ? h('a', { class: 'sb-link', href: link, target: '_blank', rel: 'noopener' }, icon('link'), t('Website')) : null,
              x.note ? h('span', { class: 'sb-note note-muted' }, x.note) : null,
              ro ? null : h('button', { class: 'btn ghost sm sb-edit', onclick: async () => { if (await this.sampleForm(roomNow(), x)) paint(); } }, icon('edit'), t('Edit')))));
        }
        body.appendChild(h('div', { class: 'sb-group', 'data-for': g.key },
          h('div', { class: 'sb-ghead' }, h('span', { class: 'sb-gtitle' }, g.label),
            g.fin.length ? h('span', { class: 'sb-app', title: t('Chosen in the app') }, h('span', { class: 'sb-app-l note-muted' }, t('In the app:')),
              ...g.fin.map(f => h('span', { class: 'sb-fin' }, h('span', { class: 'mini-sw big', style: { background: f.color } }), h('span', null, f.label, f.sub ? h('small', { class: 'note-muted' }, ' · ' + f.sub) : null)))) : null),
          g.items.length ? grid : h('p', { class: 'note-muted sb-empty' }, t('No sample for this yet.'))));
      }
      // add, show in the shop, share
      const acts = h('div', { class: 'actions sb-acts' });
      if (!ro) {
        if (isTouchDevice()) {
          acts.appendChild(h('button', { class: 'btn primary', id: 'sb-camera', onclick: async () => { if (await this.sampleForm(roomNow(), null, { pick: 'camera' })) paint(); } }, icon('camera'), t('Take photo')));
          acts.appendChild(h('button', { class: 'btn', id: 'sb-gallery', onclick: async () => { if (await this.sampleForm(roomNow(), null, { pick: 'gallery' })) paint(); } }, icon('image'), t('From the gallery')));
        } else acts.appendChild(h('button', { class: 'btn primary', id: 'sb-add', onclick: async () => { if (await this.sampleForm(roomNow(), null)) paint(); } }, icon('plus'), t('Add sample')));
      }
      const withPh = all.filter(x => x.photo);
      acts.appendChild(h('button', { class: 'btn', id: 'sb-shop', disabled: !withPh.length, onclick: () => this.sampleViewer(withPh, 0) }, icon('fullscreen'), t('Full screen (in the shop)')));
      acts.appendChild(h('button', { class: 'btn', id: 'sb-pdf', onclick: () => this.sampleBoardsPdf([r]) }, icon('doc'), t('PDF')));
      acts.appendChild(h('button', { class: 'btn', id: 'sb-share', onclick: () => this.sampleBoardPicture(r) }, icon('share'), t('Picture to share')));
      body.appendChild(acts);
      if (!all.length && !ro) body.appendChild(h('p', { class: 'note-muted' }, t('In the shop: take a photo of the sample, write its name and code (RAL, NCS, article number) and the shop. Mark it chosen, maybe or no.')));
    };
    await paint();
    await UI.dialog({ title: t('Sample board · {r}', { r: roomNow().name }), body, wide: true, onOpen: dlg => dlg.classList.add('sb-dialog'), actions: [{ label: t('Close'), value: null, kind: 'primary' }] });
    if (this.selection && this.selection.type === 'room') this.renderInspector();
  },

  /** add (x null) or change one sample; o.pick: 'camera' | 'gallery' opens the picker first. true when saved */
  async sampleForm(r, x, o = {}) {
    if (this.project.viewer) return false;
    let ph = x && x.photo ? { photo: x.photo, thumb: x.thumb, w: x.w, h: x.h } : null;
    const prev = h('div', { class: 'sb-f-photo' });
    const paintPhoto = async () => {
      prev.textContent = '';
      if (ph) { await Assets.ensure([ph.thumb || ph.photo]); const a = Assets.get(ph.thumb) || Assets.get(ph.photo); if (a) prev.appendChild(h('img', { src: a.url, alt: '' })); }
      else prev.appendChild(h('span', { class: 'note-muted' }, t('No photo yet')));
      const acts = h('div', { class: 'actions' });
      if (isTouchDevice()) {
        acts.appendChild(h('button', { class: 'btn sm', id: 'sb-f-camera', onclick: () => pick(true) }, icon('camera'), t('Take photo')));
        acts.appendChild(h('button', { class: 'btn sm', id: 'sb-f-gallery', onclick: () => pick(false) }, icon('image'), t('From the gallery')));
      } else acts.appendChild(h('button', { class: 'btn sm', id: 'sb-f-pick', onclick: () => pick(false) }, icon('camera'), ph ? t('Other photo') : t('Add photo')));
      if (ph) acts.appendChild(h('button', { class: 'btn ghost sm', id: 'sb-f-nophoto', onclick: () => { ph = null; paintPhoto(); } }, icon('close'), t('Remove photo')));
      prev.appendChild(acts);
    };
    const pick = async camera => {
      const files = await pickWallPhotos(camera);
      if (!files.length) return false;
      const busy = UI.busy(t('Making the photo smaller…'));
      try {
        const s0 = await shrinkWallPhoto(files[0]);
        ph = { photo: await Assets.put(s0.url, s0.w, s0.h), thumb: await Assets.put(s0.thumb, s0.tw, s0.th), w: s0.w, h: s0.h };
      } catch (e) { console.error(e); this.toast(t('This picture could not be read.')); return false; }
      finally { busy.close(); }
      await paintPhoto();
      return true;
    };
    const forNow = x ? sampleFor(x) : (o.for || 'floor');
    const forSel = h('select', { class: 'select', id: 'sb-f-for' }, ...SAMPLE_FOR.map(([k, l]) => h('option', { value: k, selected: forNow === k }, t(l))));
    let status = (x && x.status) || 'maybe';
    const stSeg = h('div', { class: 'seg', role: 'radiogroup', id: 'sb-f-status' });
    const paintSt = () => { stSeg.textContent = ''; for (const [k, l] of SAMPLE_STATUS) stSeg.appendChild(h('button', { 'data-act': 'sample-status', type: 'button', role: 'radio', 'data-st': k, 'aria-checked': String(status === k), 'aria-pressed': String(status === k), onclick: () => { status = k; paintSt(); } }, t(l))); };
    paintSt();
    const inp = (id, v, ph0, type = 'text') => h('input', { class: 'input', id, value: v || '', placeholder: ph0, type, autocomplete: 'off' });
    const name = inp('sb-f-name', x && x.name, t('e.g. Mosa Terra Beige 30 × 60'));
    const code = inp('sb-f-code', x && x.code, t('RAL 9010, NCS S 0502-Y, article number'));
    const shop = inp('sb-f-shop', x && x.shop, t('e.g. the tile shop in town'));
    const link = inp('sb-f-link', x && x.link, 'https://…', 'url');
    const price = h('input', { class: 'input', id: 'sb-f-price', value: x && x.price != null ? String(x.price).replace('.', ',') : '', placeholder: t('optional'), inputmode: 'decimal', autocomplete: 'off' });
    const note = h('textarea', { class: 'textarea', id: 'sb-f-note', placeholder: t('e.g. matt, 2 boxes left, ask about the price per m²') });
    note.value = (x && x.note) || '';
    await paintPhoto();
    const body = h('div', { class: 'sb-form' }, prev,
      h('div', { class: 'field-row' }, h('div', { class: 'field' }, h('label', { for: 'sb-f-for' }, t('Sample of')), forSel), h('div', { class: 'field' }, h('span', { class: 'flabel' }, t('Status')), stSeg)),
      h('div', { class: 'field' }, h('label', { for: 'sb-f-name' }, t('Name')), name),
      h('div', { class: 'field-row' }, h('div', { class: 'field' }, h('label', { for: 'sb-f-code' }, t('Code')), code), h('div', { class: 'field' }, h('label', { for: 'sb-f-shop' }, t('Shop')), shop)),
      h('div', { class: 'field-row' }, h('div', { class: 'field' }, h('label', { for: 'sb-f-link' }, t('Link')), link), h('div', { class: 'field' }, h('label', { for: 'sb-f-price' }, t('Price (€)')), price)),
      h('div', { class: 'field' }, h('label', { for: 'sb-f-note' }, t('Note')), note));
    const done = UI.dialog({ title: x ? t('Sample') : t('New sample'), body, wide: true, onOpen: dlg => dlg.classList.add('sb-form-dialog'),
      actions: [{ label: t('Cancel'), value: null }, x ? { label: t('Delete'), value: 'delete', kind: 'danger' } : null, { label: t('Save'), value: 'save', kind: 'primary' }].filter(Boolean) });
    // a new sample from the camera or the gallery: the picker first (nothing picked: the form stays open)
    if (!x && o.pick) await pick(o.pick === 'camera');
    const v = await done;
    if (v === 'delete') {
      if (!(await UI.confirm({ title: t('Delete sample'), message: t('Delete the sample “{n}” and its photo?', { n: x.name || t('Sample') }), confirmLabel: t('Delete'), danger: true }))) return false;
      this.mutate(p => { p.samples = (p.samples || []).filter(z => z.id !== x.id); }, { project: true, keepInspector: true });
      return true;
    }
    if (v !== 'save') return false;
    const pr = parseMoney(price.value);
    const rec = { for: forSel.value, status, name: name.value.trim().slice(0, 120), code: code.value.trim().slice(0, 80), shop: shop.value.trim().slice(0, 120),
      link: link.value.trim().slice(0, 500), note: note.value.trim().slice(0, 1000), price: pr != null && pr >= 0 ? Math.round(pr * 100) / 100 : null,
      photo: ph ? ph.photo : null, thumb: ph ? ph.thumb : null, w: ph ? ph.w : null, h: ph ? ph.h : null, updated: Date.now() };
    if (x) this.mutate(p => { const y = (p.samples || []).find(z => z.id === x.id); if (y) Object.assign(y, rec); }, { project: true, keepInspector: true });
    else this.mutate(p => { (p.samples = p.samples || []).push({ id: uid('sm_'), room: r.id, ...rec, created: Date.now() }); }, { project: true, keepInspector: true });
    this.toast(x ? t('Sample saved.') : t('Sample added to {r}.', { r: r.name }));
    return true;
  },

  /** the samples' photos full screen (for the shop): swipe or arrows, the name and code big, the app's colour beside */
  sampleViewer(list, start) {
    if (!list.length) return;
    let i = clamp(start || 0, 0, list.length - 1);
    const img = h('img', { alt: '', class: 'sb-big', draggable: 'false' });
    const info = h('div', { class: 'sb-vinfo' });
    const prev = h('button', { class: 'btn ghost icon wp-prev sb-prev', 'aria-label': t('Previous photo'), onclick: () => go(-1) }, icon('back'));
    const next = h('button', { class: 'btn ghost icon wp-next sb-next', 'aria-label': t('Next photo'), onclick: () => go(1) }, icon('forward'));
    const stage = h('div', { class: 'wp-stage sb-stage' }, prev, img, next);
    const paint = async () => {
      const x = list[i], at = i;
      await Assets.ensure([x.photo]);
      if (at !== i) return;   // swiped on meanwhile: the newer paint shows its own photo
      const a = Assets.get(x.photo) || Assets.get(x.thumb);
      img.src = a ? a.url : '';
      prev.disabled = i === 0; next.disabled = i === list.length - 1;
      const r = this.shownVersion().plan.rooms.find(z => z.id === x.room);
      const fin = r ? appFinishOf(this, this.shownVersion().plan, r, sampleFor(x)) : [];
      info.textContent = '';
      info.append(
        h('div', { class: 'sb-vhead' }, h('span', { class: 'sb-st', style: { background: sbCol(x.status) } }, sampleStatusLabel(x.status)), h('b', { class: 'sb-vname' }, x.name || t('Sample')), h('span', { class: 'wp-meta num sb-vcount' }, `${i + 1} / ${list.length}`)),
        x.code ? h('div', { class: 'sb-vcode num' }, x.code) : null,
        h('div', { class: 'wp-meta' }, [r ? r.name : '', sampleForLabel(x.for), x.shop || ''].filter(Boolean).join(' · ')),
        fin.length ? h('div', { class: 'sb-app' }, h('span', { class: 'sb-app-l note-muted' }, t('In the app:')), ...fin.map(f => h('span', { class: 'sb-fin' }, h('span', { class: 'mini-sw big', style: { background: f.color } }), f.label))) : null,
        x.note ? h('div', { class: 'wp-text' }, x.note) : null);
    };
    const go = d => { const j = clamp(i + d, 0, list.length - 1); if (j !== i) { i = j; paint(); } };
    let sx = null, sy = 0;
    stage.addEventListener('pointerdown', e => { sx = e.clientX; sy = e.clientY; });
    stage.addEventListener('pointerup', e => { if (sx == null) return; const dx = e.clientX - sx, dy = e.clientY - sy; sx = null; if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.5) go(dx < 0 ? 1 : -1); });
    stage.addEventListener('pointercancel', () => { sx = null; });
    stage.addEventListener('dragstart', e => e.preventDefault());
    let dlgEl = null;
    const keys = e => {
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || (dlgEl && document.querySelector('#sheet-root > .scrim:last-child .dialog') !== dlgEl)) return;
      if (e.key === 'ArrowLeft') go(-1); else if (e.key === 'ArrowRight') go(1);
    };
    document.addEventListener('keydown', keys);
    paint();
    return UI.dialog({ title: t('Samples'), body: h('div', { class: 'wp-viewer sb-viewer' }, stage, info), wide: true,
      onOpen: dlg => { dlgEl = dlg; dlg.classList.add('wp-dialog', 'sb-full'); },
      actions: [{ label: t('Close'), value: null, kind: 'primary' }] }).finally(() => document.removeEventListener('keydown', keys));
  },

  /** the room's small 3D picture: a hidden 3D view of its storey, the camera in a corner of the room looking across
   *  it (walls full height, no ceiling), 640 px JPEG kept with the house. true when made */
  async makeSamplePic(r) {
    if (this.project.viewer || !r.poly || r.poly.length < 3) return false;
    const p = this.project, v = this.shownVersion(), st = getStorey(p, r.storey);
    if (!st) return false;
    const busy = UI.busy(t('Making the 3D picture…'));
    const host = h('div', { class: 'drawing-host', 'aria-hidden': 'true', style: { position: 'fixed', left: '-12000px', top: '0', width: SB_PIC + 'px', height: Math.round(SB_PIC * 0.68) + 'px', pointerEvents: 'none' } });
    document.body.appendChild(host);
    let dv = null;
    try {
      dv = new View3D(host, this, { mini: true, noBatch: true });
      dv.visible = false;
      if (!dv.ok) { this.toast(t('3D is not available on this device.')); return false; }
      dv.sun.castShadow = false;
      dv.renderer.shadowMap.enabled = false;
      const orig = getOriginal(p);
      const en = { storey: st, plan: v.plan, offset: [0, 0], y: 0, diff: null, basePlan: v.plan, versionId: v.id, edit: false, bbox: this.storeyBBox([v.plan], st, false), ...this.entryExtras(st, 'main', v), pins: [], paths: null };
      dv.build({ entries: [en], cut: false, ground: false, mode: 'view', light: 'day', ceilings: false, walk: false, plinth: this.settings.plinth !== false, windows: true, outside: true, roof: false, floors: true,
        shell: this.shell, origPlan: orig ? orig.plan : null, scope: 'storey', sliceKey: '#samples', homeView: null, labels: false, selection: null, fitKey: 'samples' });
      for (const pn of this.panes || []) if (pn.view && pn.view.applyClip && pn.view !== dv) pn.view.applyClip();
      // the camera: in the corner furthest from the middle (a little inside), at eye height, looking across the room
      const c = labelPoint(r.poly);
      const corners = r.poly.map(q => ({ q, d: Math.hypot(q[0] - c[0], q[1] - c[1]) })).sort((a, b) => b.d - a.d);
      let eye = null;
      for (const { q } of corners) {
        const e = [c[0] + (q[0] - c[0]) * 0.72, c[1] + (q[1] - c[1]) * 0.72];
        if (pointInPolygon(e, r.poly)) { eye = e; break; }
      }
      const cam = dv.camera, W = host.clientWidth || SB_PIC, H = host.clientHeight || Math.round(SB_PIC * 0.68);
      cam.aspect = W / H;
      const eyeH = 1.6, ceil = roomCeilH(r, st);
      if (eye) {
        const look = [c[0] + (c[0] - eye[0]) * 0.4, c[1] + (c[1] - eye[1]) * 0.4];
        cam.fov = 72; cam.near = 0.05; cam.far = 200;
        cam.position.set(eye[0], Math.min(eyeH, ceil - 0.2), eye[1]);
        dv.controls.target.set(look[0], 0.9, look[1]);
      } else {
        // no corner to stand in (an odd shape): from above, into the room
        const bb = bboxOfPoints(r.poly), span = Math.max(bb.maxX - bb.minX, bb.maxY - bb.minY, 2);
        cam.fov = 45; cam.near = 0.05; cam.far = 400;
        cam.position.set(c[0], span * 1.6 + ceil, c[1] + span * 0.9);
        dv.controls.target.set(c[0], 0, c[1]);
      }
      cam.updateProjectionMatrix();
      cam.lookAt(dv.controls.target);
      dv.group.updateMatrixWorld(true);
      // pictures of the materials may still be coming in: draw, wait a moment, draw again
      dv.renderer.render(dv.scene, cam);
      await new Promise(res => setTimeout(res, 400));
      dv.renderer.render(dv.scene, cam);
      const src = dv.renderer.domElement, k = Math.min(1, SB_PIC / Math.max(src.width, src.height));
      const out = makeCanvas(Math.max(1, Math.round(src.width * k)), Math.max(1, Math.round(src.height * k)));
      const g = out.getContext('2d');
      g.imageSmoothingQuality = 'high';
      g.drawImage(src, 0, 0, out.width, out.height);
      const asset = await Assets.put(out.toDataURL('image/jpeg', 0.82), out.width, out.height);
      const rec = { id: uid('sp_'), room: r.id, asset, w: out.width, h: out.height, at: Date.now(), versionId: v.id, versionName: v.name };
      this.mutate(pp => { pp.samplePics = (pp.samplePics || []).filter(x => x.room !== r.id); pp.samplePics.push(rec); }, { project: true, keepInspector: true });
      return true;
    } catch (e) { console.error(e); this.toast(t('The 3D picture could not be made.')); return false; }
    finally {
      if (dv) { try { dv.destroy(); } catch (e) { /* gone */ } }
      host.remove();
      busy.close();
    }
  },

  /** one room's board drawn as pictures (A4 landscape, 16 samples a page): [canvas] */
  async sampleBoardCanvases(r, W = 2000) {
    const p = this.project, v = this.shownVersion(), plan = v.plan, st = getStorey(p, r.storey);
    const H = Math.round(W / Math.SQRT2), u = W / 2000;
    const all = samplesOf(p, r.id), pic = samplePicOf(p, r.id);
    const order = { chosen: 0, maybe: 1, no: 2 };
    const list = all.slice().sort((a, b) => (order[a.status] ?? 1) - (order[b.status] ?? 1));
    await Assets.ensure([...list.map(x => x.photo || x.thumb), pic && pic.asset].filter(Boolean));
    const img = async id => { const a = id && Assets.get(id); if (!a) return null; try { return await loadImage(a.url); } catch (e) { return null; } };
    const picImg = pic ? await img(pic.asset) : null;
    const groups = sampleGroups(this, plan, r).filter(g => g.fin.length);
    const per = 16, pages = Math.max(1, Math.ceil(list.length / per)), out = [];
    const font = (s, b) => `${b ? '600 ' : ''}${Math.round(s * u)}px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`;
    for (let pg = 0; pg < pages; pg++) {
      const cv = makeCanvas(W, H), g = cv.getContext('2d');
      g.fillStyle = '#fff'; g.fillRect(0, 0, W, H);
      g.fillStyle = '#1a2224'; g.font = font(44, true); g.textBaseline = 'alphabetic';
      g.fillText(sbFit(g, `${r.name} · ${t('Sample board')}` + (pages > 1 ? ` (${pg + 1}/${pages})` : ''), W - 80 * u), 40 * u, 70 * u);
      g.fillStyle = '#5a6366'; g.font = font(24);
      g.fillText(sbFit(g, [p.name, st ? st.name : '', v.name, fmtDate(Date.now(), false)].filter(Boolean).join(' · '), W - 80 * u), 40 * u, 108 * u);
      // left: the 3D picture and the app's finishes
      const LW = 720 * u, L0 = 40 * u;
      let y = 140 * u;
      if (picImg) {
        const k = Math.min(LW / picImg.width, (480 * u) / picImg.height), w = picImg.width * k, hh = picImg.height * k;
        g.drawImage(picImg, L0, y, w, hh); y += hh + 30 * u;
      }
      g.fillStyle = '#1a2224'; g.font = font(26, true); g.fillText(t('Chosen in the app'), L0, y + 10 * u); y += 30 * u;
      for (const G of groups) {
        for (const f of G.fin) {
          if (y > H - 50 * u) break;
          g.fillStyle = f.color; g.fillRect(L0, y, 44 * u, 44 * u); g.strokeStyle = '#8a9295'; g.lineWidth = Math.max(1, u); g.strokeRect(L0, y, 44 * u, 44 * u);
          g.fillStyle = '#1a2224'; g.font = font(22, true); g.fillText(sbFit(g, G.label + ': ' + f.label, LW - 60 * u), L0 + 58 * u, y + 19 * u);
          g.fillStyle = '#5a6366'; g.font = font(19); g.fillText(sbFit(g, f.sub || '', LW - 60 * u), L0 + 58 * u, y + 42 * u);
          y += 58 * u;
        }
      }
      // right: the samples, 4 to a row
      const R0 = 800 * u, cols = 4, gap = 20 * u, tw = (W - R0 - 40 * u - gap * (cols - 1)) / cols, ph = tw * 0.72, th = ph + 120 * u;
      const chunk = list.slice(pg * per, pg * per + per);
      if (!chunk.length) { g.fillStyle = '#5a6366'; g.font = font(24); g.fillText(t('No samples yet.'), R0, 170 * u); }
      for (let i = 0; i < chunk.length; i++) {
        const x = chunk[i], cx = R0 + (i % cols) * (tw + gap), cy = 140 * u + Math.floor(i / cols) * (th + gap * 0.5);
        g.fillStyle = '#eef0ef'; g.fillRect(cx, cy, tw, ph);
        const im = await img(x.photo || x.thumb);
        if (im) {
          // cover: crop the photo to the tile
          const k = Math.max(tw / im.width, ph / im.height), sw = tw / k, sh = ph / k;
          g.drawImage(im, (im.width - sw) / 2, (im.height - sh) / 2, sw, sh, cx, cy, tw, ph);
        }
        if (x.status === 'no') { g.fillStyle = 'rgba(255,255,255,.55)'; g.fillRect(cx, cy, tw, ph); }
        // the status in the corner
        const sl = sampleStatusLabel(x.status);
        g.font = font(19, true);
        const bw = g.measureText(sl).width + 20 * u;
        g.fillStyle = sbCol(x.status); g.fillRect(cx + 8 * u, cy + 8 * u, bw, 30 * u);
        g.fillStyle = '#fff'; g.fillText(sl, cx + 18 * u, cy + 30 * u);
        let ty = cy + ph + 28 * u;
        g.fillStyle = '#1a2224'; g.font = font(22, true); g.fillText(sbFit(g, x.name || t('Sample'), tw), cx, ty); ty += 27 * u;
        g.font = font(20); g.fillStyle = '#1a2224';
        if (x.code) { g.fillText(sbFit(g, x.code, tw), cx, ty); ty += 25 * u; }
        g.fillStyle = '#5a6366';
        g.fillText(sbFit(g, [sampleForLabel(x.for), x.shop].filter(Boolean).join(' · '), tw), cx, ty); ty += 25 * u;
        if (x.note) g.fillText(sbFit(g, x.note, tw), cx, ty);
      }
      out.push(cv);
    }
    return out;
  },

  /** a room's board as one picture (JPEG) to share or save */
  async sampleBoardPicture(r) {
    const busy = UI.busy(t('Making the picture…'));
    let blob, name;
    try {
      const cvs = await this.sampleBoardCanvases(r, 2000);
      blob = await new Promise(res => cvs[0].toBlob(res, 'image/jpeg', 0.86));
      name = `${slugify(this.project.name)}_${slugify(r.name)}_${slugify(t('samples'))}.jpg`;
    } finally { busy.close(); }
    if (!blob) return;
    if (isTouchDevice() && await this.shareBlob(name, blob)) return;
    this.downloadBlob(name, blob);
  },

  /** the boards of these rooms (default: every room with samples) as one PDF, a page per room (more for many samples) */
  async sampleBoardsPdf(rooms) {
    const p = this.project;
    rooms = rooms || this.shownVersion().plan.rooms.filter(r => samplesOf(p, r.id).length || samplePicOf(p, r.id));
    if (!rooms.length) { this.toast(t('No samples yet.')); return; }
    const busy = UI.busy(t('Making the PDF…'));
    try {
      const pdf = new PdfWriter();
      for (const r of rooms) {
        for (const cv of await this.sampleBoardCanvases(r, 2400)) {
          const url = cv.toDataURL('image/jpeg', 0.85);
          pdf.page(297, 210).image(b64ToBytes(url.slice(url.indexOf(',') + 1)), cv.width, cv.height, 0, 0, 297, 210);
          cv.width = cv.height = 0;
        }
      }
      const name = `${slugify(p.name)}_${rooms.length === 1 ? slugify(rooms[0].name) + '_' : ''}${slugify(t('samples'))}.pdf`;
      this.lastSamplesPdf = pdf;
      this.downloadBlob(name, pdf.blob());
    } finally { busy.close(); }
  },

  /** every room's board in one list: the counts and a few photos per room; a room opens its board */
  async sampleBoardsSheet() {
    const p = this.project, v = this.shownVersion();
    const body = h('div', { class: 'sb-overview' });
    const paint = async () => {
      body.textContent = '';
      const rooms = sortedStoreys(p).flatMap(st => v.plan.rooms.filter(r => r.storey === st.id && r.poly && r.poly.length >= 3).map(r => ({ r, st })));
      const ids = rooms.flatMap(({ r }) => samplesOf(p, r.id).slice(0, 4).map(x => x.thumb || x.photo)).filter(Boolean);
      await Assets.ensure(ids);
      let any = false, lastSt = null;
      for (const { r, st } of rooms) {
        const list = samplesOf(p, r.id), chosen = list.filter(x => x.status === 'chosen').length;
        if (list.length) any = true;
        if (st !== lastSt && sortedStoreys(p).length > 1) { body.appendChild(h('div', { class: 'group-title' }, st.name)); lastSt = st; }
        body.appendChild(h('button', { 'data-act': 'sample-room', class: 'sb-room' + (list.length ? '' : ' empty'), 'data-room': r.id, onclick: async () => { await this.sampleBoard(r); paint(); } },
          h('span', { class: 'sb-rname' }, r.name),
          h('span', { class: 'note-muted sb-rcount' }, list.length ? t('Samples: {n} · chosen: {c}', { n: list.length, c: chosen }) : t('no samples')),
          h('span', { class: 'sb-rthumbs' }, ...list.slice(0, 4).map(x => { const a = Assets.get(x.thumb) || Assets.get(x.photo); return a ? h('img', { src: a.url, alt: '' }) : null; }))));
      }
      if (!any) body.appendChild(h('p', { class: 'note-muted' }, t('No samples yet. Open a room and its Sample board to add the first one.')));
      body.appendChild(h('div', { class: 'actions' }, h('button', { class: 'btn', id: 'sb-all-pdf', disabled: !any, onclick: () => this.sampleBoardsPdf() }, icon('doc'), t('PDF of all boards'))));
    };
    await paint();
    return UI.dialog({ title: t('Sample boards'), body, wide: true, actions: [{ label: t('Close'), value: null, kind: 'primary' }] });
  },
});
