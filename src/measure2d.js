/* ───────────── measure2d.js — the Measure tool on the plan (task 0074; Build, Furnish and View, phone and PC)
   Tap two points: they snap to wall faces (the finished, plastered face as the plan draws it), wall corners (also the
   inside corner where two walls meet), door and window edges and furniture; the distance in mm along the line, plus
   its X / Y parts when it is not straight. A second point on a face parallel to the first one's is put square across
   (wall to wall). "Free space": one tap between faces – the space across the nearest face and along it (wall to wall,
   wall to a piece of furniture; door openings are open, windows count as wall). The measures stay until Clear
   (app.measures2d, per storey); Keep turns them into marks kept with the house (project.measures, an optional field:
   [{id, storey, a, b}] in plan metres) – always drawn on the plan, in PDF plans only when "Kept measures" is ticked.
   Touch: hold the finger still a moment and a magnifier shows the point above the finger; slide, lift to place.
   The pending first point is the view's `measure` ({a: snap, storey}); a snap is {p, kind, seg?}. ───────────── */

const M2_HOLD_MS = 220;      // a finger held this long in Measure shows the magnifier (a quicker move pans)
const M2_LOUPE = { r: 56, k: 3, up: 96 };   // magnifier radius (px), zoom, how far above the finger
let M2_SEQ = 0;

/** the faces and points of one storey of a plan that measuring snaps to (plan metres, the entry's own frame) */
function measureGeometry(plan, storeyId, furniture) {
  const segs = [], pts = [];
  for (const w of plan.walls) {
    if (w.storey !== storeyId) continue;
    const L = wallLen(w);
    if (L < 0.01) continue;
    const parts = wallParts(w, openingsOf(plan, w.id));
    // a window is wall for measuring (its frame and sill); a door or an opening is open
    const solid = parts.solids.map(([s0, e0]) => [s0, e0]).concat(parts.holes.filter(hl => hl.op.kind === 'window').map(hl => [hl.s, hl.e]));
    for (const [s0, e0] of solid) {
      if (e0 - s0 < 0.001) continue;
      const q = wallPiecePoly(w, s0, e0, L);
      segs.push({ a: q[0], b: q[1], kind: 'wall' }, { a: q[3], b: q[2], kind: 'wall' }, { a: q[1], b: q[2], kind: 'wall' }, { a: q[3], b: q[0], kind: 'wall' });
      for (const c of q) pts.push({ p: c, kind: 'corner' });
    }
    // door and window edges on both faces
    const d = wallDir(w), n = V.perp(d), t2 = w.t / 2;
    for (const hl of parts.holes) for (const u of [hl.s, hl.e]) for (const sg of [1, -1]) pts.push({ p: V.add(V.add(w.a, V.mul(d, u)), V.mul(n, sg * t2)), kind: 'opening' });
  }
  for (const f of furniture || []) {
    if (!(f.w > 0 && f.d > 0)) continue;
    const c = furnCorners(f);
    for (let i = 0; i < 4; i++) { segs.push({ a: c[i], b: c[(i + 1) % 4], kind: 'furn' }); pts.push({ p: c[i], kind: 'furn' }); }
  }
  return { segs, pts };
}

/** where two segments cross (with a little slack at their ends), or null */
function segCross(s1, s2, slack = 0.002) {
  const r = V.sub(s1.b, s1.a), q = V.sub(s2.b, s2.a), den = V.cross(r, q);
  if (Math.abs(den) < 1e-9) return null;
  const w = V.sub(s2.a, s1.a), t1 = V.cross(w, q) / den, t2 = V.cross(w, r) / den;
  const L1 = V.len(r) || 1, L2 = V.len(q) || 1;
  if (t1 < -slack / L1 || t1 > 1 + slack / L1 || t2 < -slack / L2 || t2 > 1 + slack / L2) return null;
  return V.add(s1.a, V.mul(r, t1));
}

/** snap a plan point for measuring: a corner / door or window edge / furniture corner within ¾ tol, else onto the
 *  nearest face within tol, else the point itself. `from` (the first point's snap) puts a point on a face parallel to
 *  the first one's face square across from it. */
function measureSnap(geo, p, tol, from) {
  const near = [];
  for (const sg of geo.segs) { const pr = projectOnSegment(p, sg.a, sg.b); if (pr.d < tol) near.push({ sg, pr }); }
  let best = null;
  // (a door or window edge wins over the wall corner on the same spot)
  const take = (q, kind) => { const d = V.dist(p, q); if (d < tol * 0.75 && (!best || d < best.d - 1e-6 || (Math.abs(d - best.d) <= 1e-6 && kind === 'opening'))) best = { p: [...q], kind, d }; };
  for (const c of geo.pts) take(c.p, c.kind);
  // inside corners: where two faces near the point cross
  for (let i = 0; i < near.length; i++) for (let j = i + 1; j < near.length; j++) {
    const x = segCross(near[i].sg, near[j].sg);
    if (x) take(x, near[i].sg.kind === 'furn' && near[j].sg.kind === 'furn' ? 'furn' : 'corner');
  }
  if (best) return { p: best.p, kind: best.kind };
  if (near.length) {
    near.sort((x, y) => x.pr.d - y.pr.d);
    const { sg, pr } = near[0];
    let q = pr.point;
    // square across from the first point when both lie on parallel faces (wall to wall, wall to a cupboard)
    if (from && from.seg) {
      const d1 = V.norm(V.sub(from.seg.b, from.seg.a)), d2 = V.norm(V.sub(sg.b, sg.a));
      const apart = Math.abs(V.cross(d1, V.sub(from.p, sg.a)));   // (0: the same face line – measuring along it)
      if (Math.abs(V.cross(d1, d2)) < Math.sin(2 * Math.PI / 180) && apart > 0.005) {
        const pr2 = projectOnSegment(from.p, sg.a, sg.b);
        if (pr2.t > 0.0001 && pr2.t < 0.9999 && V.dist(pr2.point, q) < Math.max(0.6, tol * 4)) q = pr2.point;
      }
    }
    return { p: [...q], kind: sg.kind === 'furn' ? 'furnface' : 'face', seg: sg };
  }
  return { p: [...p], kind: 'free' };
}

/** the first face a ray from p in direction dir meets (distance, point), or null */
function measureRay(geo, p, dir, max = 60) {
  let best = null;
  for (const sg of geo.segs) {
    const q = V.sub(sg.b, sg.a), den = V.cross(dir, q);
    if (Math.abs(den) < 1e-9) continue;
    const w = V.sub(sg.a, p), t = V.cross(w, q) / den, u = V.cross(w, dir) / den;
    if (t > 1e-4 && t < max && u >= -1e-6 && u <= 1 + 1e-6 && (!best || t < best.t)) best = { t, p: V.add(p, V.mul(dir, t)), sg };
  }
  return best;
}

/** free space at p: across the nearest face (and along it) from face to face → [{a, b}] (0, 1 or 2) */
function measureFree(geo, p) {
  let ns = null;
  for (const sg of geo.segs) { const pr = projectOnSegment(p, sg.a, sg.b); if (pr.d > 1e-4 && (!ns || pr.d < ns.d)) ns = { d: pr.d, sg }; }
  const d = ns ? V.norm(V.sub(ns.sg.b, ns.sg.a)) : [1, 0];
  const out = [];
  for (const dir of [V.perp(d), d]) {
    const A = measureRay(geo, p, dir), B = measureRay(geo, p, V.mul(dir, -1));
    if (A && B) out.push({ a: B.p, b: A.p, sa: B.sg.kind, sb: A.sg.kind });
  }
  return out;
}

/** the words for what a measure's end sits on */
const M2_KIND = { corner: 'corner', opening: 'door or window edge', face: 'wall face', furn: 'furniture corner', furnface: 'furniture', free: 'free point' };

/** "1234 mm" and, when not straight, its X / Y parts */
function measureText(a, b) {
  const L = V.dist(a, b), dx = Math.abs(b[0] - a[0]), dy = Math.abs(b[1] - a[1]);
  const straight = dx < 0.005 || dy < 0.005;
  return { L, dx, dy, straight, main: fmtMM(L) + ' mm', parts: straight ? '' : 'X ' + fmtMM(dx) + ' · Y ' + fmtMM(dy) };
}

Object.assign(PlanView.prototype, {
  /** the storey sheet a measuring tap belongs to */
  measureEntry(wp) { return (this.spec.mode === 'build' || !this.spec.mode) && this.editEntry ? this.editEntry : this.entryAt(wp); },
  /** (kept until the plan is drawn again: render() drops it) */
  measureGeo(en) {
    const c = this._m2geo || (this._m2geo = new Map());
    if (!c.has(en)) c.set(en, measureGeometry(en.plan, en.storey.id, en.furniture));
    return c.get(en);
  },
  /** does a measure belong on this sheet (side by side: the sheet it was taken on) */
  measureOn(en, m) { return m.storey === en.storey.id && (!m.ver || !en.versionId || m.ver === en.versionId); },
  /** snap a screen point for measuring → {en, snap} or null */
  measureAt(sp, pointerType) {
    const wp = this.toWorld(sp), en = this.measureEntry(wp);
    if (!en || en.wallsOnly) return null;
    const tol = (pointerType === 'mouse' ? 12 : 18) / this.cam.s;
    const from = this.measure && this.measure.storey === en.storey.id && this.measure.ver === en.versionId ? this.measure.a : null;
    return { en, snap: measureSnap(this.measureGeo(en), this.local(en, wp), tol, from) };
  },
  /** a tap (or the lift of a held finger) in the Measure tool */
  measureTap(sp, pointerType) {
    const app = this.app, hit = this.measureAt(sp, pointerType);
    const done = () => { this.mHover = null; this.drawLabels(); this.drawOverlay(); };
    if (!hit) { done(); app.toast(t('Tap on the plan to measure.')); return; }
    const { en, snap } = hit, sid = en.storey.id, ver = en.versionId;
    const list = app.measures2d || (app.measures2d = []);
    if (app.measureMode === 'free') {
      const got = measureFree(this.measureGeo(en), this.local(en, this.toWorld(sp)));
      if (!got.length) { done(); app.toast(t('No faces around this point to measure between.')); return; }
      for (const m of got) list.push({ id: 'm' + (++M2_SEQ), storey: sid, a: m.a, b: m.b, ka: m.sa === 'furn' ? 'furnface' : 'face', kb: m.sb === 'furn' ? 'furnface' : 'face', free: true, ver });
      this.measure = null;
    } else if (!this.measure || this.measure.storey !== sid || this.measure.ver !== ver) {
      this.measure = { a: snap, storey: sid, ver };
    } else {
      const a = this.measure.a;
      this.measure = null;
      if (V.dist(a.p, snap.p) < 0.002) { app.renderStageOverlays(); this.drawLabels(); this.drawOverlay(); return; }
      list.push({ id: 'm' + (++M2_SEQ), storey: sid, a: a.p, b: snap.p, ka: a.kind, kb: snap.kind, ver });
    }
    this.mHover = null;
    app.refreshMeasures();
  },
  /** the mouse moved (or a held finger slid) in the Measure tool: the snap mark and the line to it */
  measureHover(sp, pointerType) {
    const hit = this.measureAt(sp, pointerType);
    this.mHover = hit ? { storey: hit.en.storey.id, ver: hit.en.versionId, snap: hit.snap } : null;
    this.drawLabels(); this.drawOverlay();
  },
  /** draw the measures of each sheet (screen space): the session's while Measure is on, the kept ones always */
  drawMeasures(g) {
    const app = this.app, p = app.project;
    const print = this.opts.print;
    const kept = p && (!print || this.spec.keptMeasures) ? (p.measures || []) : [];
    const live = !print && app.tool === 'measure' ? (app.measures2d || []) : [];
    for (const en of this.spec.entries) {
      if (en.wallsOnly) continue;
      const sid = en.storey.id;
      for (const m of kept) if (m.storey === sid) this.measureLine(g, en, m.a, m.b, 'kept');
      for (const m of live) if (this.measureOn(en, m)) this.measureLine(g, en, m.a, m.b, m.free ? 'free' : '');
      if (print || app.tool !== 'measure') continue;
      const pend = this.measure && this.measureOn(en, this.measure) ? this.measure.a : null;
      const hv = this.mHover && this.measureOn(en, this.mHover) ? this.mHover.snap : null;
      if (pend && hv) this.measureLine(g, en, pend.p, hv.p, 'live');
      for (const sn of [pend, hv]) if (sn) this.measureMark(g, en, sn);
    }
  },
  measureLine(g, en, a, b, cls) {
    const off = en.offset;
    const pa = this.toScreen([a[0] + off[0], a[1] + off[1]]), pb = this.toScreen([b[0] + off[0], b[1] + off[1]]);
    const tx = measureText(a, b);
    if (tx.L < 0.002) return;
    const grp = s('g', { class: 'm2' + (cls ? ' m2-' + cls : '') });
    if (!tx.straight && cls !== 'kept') {
      // the X and Y parts as a dashed corner
      const c = [pb[0], pa[1]];
      grp.appendChild(s('polyline', { points: [pa, c, pb].map(q => q.join(',')).join(' '), class: 'm2-parts' }));
      grp.appendChild(s('text', { x: (pa[0] + c[0]) / 2, y: c[1] + (pb[1] > pa[1] ? -9 : 11), class: 'dim-label m2-part' }, fmtMM(tx.dx)));
      grp.appendChild(s('text', { x: c[0] + (pb[0] > pa[0] ? 6 : -6), y: (c[1] + pb[1]) / 2, class: 'dim-label m2-part', 'text-anchor': pb[0] > pa[0] ? 'start' : 'end' }, fmtMM(tx.dy)));
    }
    grp.appendChild(s('line', { x1: pa[0], y1: pa[1], x2: pb[0], y2: pb[1], class: 'measure-line' }));
    // ticks across both ends
    const dv = V.norm(V.sub(pb, pa)), nv = V.perp(dv);
    for (const q of [pa, pb]) { const u = V.add(q, V.mul(nv, 6)), v = V.sub(q, V.mul(nv, 6)); grp.appendChild(s('line', { x1: u[0], y1: u[1], x2: v[0], y2: v[1], class: 'm2-tick' })); }
    let ang = Math.atan2(pb[1] - pa[1], pb[0] - pa[0]) * 180 / Math.PI;
    if (ang > 90) ang -= 180; if (ang < -90) ang += 180;
    const m = V.lerp(pa, pb, 0.5), lp = V.add(m, V.mul(nv, V.dist(pa, pb) > 60 ? -11 : -16));
    grp.appendChild(s('text', { x: lp[0], y: lp[1], transform: `rotate(${ang.toFixed(1)} ${lp[0]} ${lp[1]})`, class: 'dim-label strong m2-label', 'data-m2': fmtMM(tx.L) }, tx.main));
    g.appendChild(grp);
  },
  measureMark(g, en, sn) {
    const q = this.toScreen([sn.p[0] + en.offset[0], sn.p[1] + en.offset[1]]);
    const cls = 'm2-snap m2-snap-' + sn.kind;
    g.appendChild(sn.kind === 'corner' || sn.kind === 'opening' || sn.kind === 'furn' ? s('rect', { x: q[0] - 5, y: q[1] - 5, width: 10, height: 10, class: cls }) : s('circle', { cx: q[0], cy: q[1], r: sn.kind === 'free' ? 3 : 4.5, class: cls }));
  },
  /** the magnifier over a held finger (overlay, screen space): the plan and the measures around the point, 3× */
  drawLoupe(g) {
    const L = this.loupe;
    if (!L) return;
    const R = M2_LOUPE.r, k = M2_LOUPE.k;
    const P = this.mHover ? (() => { const en = this.spec.entries.find(x => !x.wallsOnly && this.measureOn(x, this.mHover)); return en ? this.toScreen([this.mHover.snap.p[0] + en.offset[0], this.mHover.snap.p[1] + en.offset[1]]) : L.sp; })() : L.sp;
    let cx = clamp(L.sp[0], R + 4, this.W - R - 4), cy = L.sp[1] - M2_LOUPE.up;
    if (cy < R + 4) cy = Math.min(this.H - R - 4, L.sp[1] + M2_LOUPE.up);
    if (!this._m2id) this._m2id = 'm2v' + (++M2_SEQ);
    const id = this._m2id;
    this.root.id = id + '-root'; this.gLabels.id = id + '-lab';
    const clip = s('clipPath', { id: id + '-clip' }, s('circle', { cx, cy, r: R }));
    const tr = `translate(${cx} ${cy}) scale(${k}) translate(${-P[0]} ${-P[1]})`;
    const lg = s('g', { class: 'm2-loupe', 'clip-path': `url(#${id}-clip)` },
      s('rect', { x: cx - R, y: cy - R, width: 2 * R, height: 2 * R, class: 'm2-loupe-bg' }),
      s('use', { href: '#' + id + '-root', transform: tr }), s('use', { href: '#' + id + '-lab', transform: tr }),
      s('line', { x1: cx - 10, y1: cy, x2: cx + 10, y2: cy, class: 'm2-cross' }), s('line', { x1: cx, y1: cy - 10, x2: cx, y2: cy + 10, class: 'm2-cross' }));
    g.append(clip, lg, s('circle', { cx, cy, r: R, class: 'm2-loupe-ring' }));
  },
});

Object.assign(app, {
  /** redraw the measures everywhere and the bar with the readout */
  refreshMeasures() {
    for (const pane of this.panes || []) if (pane.kind === '2d') { pane.view.drawLabels(); pane.view.drawOverlay(); }
    this.renderStageOverlays();
  },
  /** the storey the Measure bar talks about */
  measureStorey() { return this.view && this.view.storeyId; },
  /** the Measure tool's bar: Two points / Free space, the last distance, Keep, Clear, Remove kept */
  measureOptions(box, view) {
    const sid = this.measureStorey();
    const list = (this.measures2d || []).filter(m => !sid || m.storey === sid);
    const kept = ((this.project && this.project.measures) || []).filter(m => !sid || m.storey === sid);
    const free = this.measureMode === 'free';
    const seg = h('div', { class: 'seg m2-seg' });
    seg.appendChild(h('button', { id: 'm2-two', 'aria-pressed': String(!free), onclick: () => { this.measureMode = 'two'; this.refreshMeasures(); } }, t('Two points')));
    seg.appendChild(h('button', { id: 'm2-free', 'aria-pressed': String(free), title: t('One tap between two faces: the free space across and along'), onclick: () => { this.measureMode = 'free'; if (view) view.measure = null; this.refreshMeasures(); } }, t('Free space')));
    box.appendChild(seg);
    const last = list[list.length - 1];
    if (view && view.measure && !free) box.appendChild(h('span', { class: 'hint' }, t('Now tap the second point.')));
    else if (last) {
      const tx = measureText(last.a, last.b);
      box.appendChild(h('span', { class: 'm2-read', id: 'm2-read', title: t('From {a} to {b}. Walls are measured at their finished (plastered) face, as drawn.', { a: t(M2_KIND[last.ka] || 'free point'), b: t(M2_KIND[last.kb] || 'free point') }) }, h('b', {}, tx.main), tx.parts ? h('span', { class: 'm2-parts-t' }, ' ' + tx.parts) : null));
    } else box.appendChild(h('span', { class: 'hint' }, free ? t('Tap between two walls (or a wall and furniture) to see the free space.') : t('Tap two points: corners, wall faces, door and window edges and furniture snap.')));
    if (list.length) {
      box.appendChild(h('button', { class: 'btn sm', id: 'm2-keep', title: t('Keep these measures on the plan, saved with the house'), onclick: () => this.keepMeasures() }, icon('bookmark'), t('Keep')));
      box.appendChild(h('button', { class: 'btn sm ghost', id: 'm2-clear', onclick: () => this.clearMeasures() }, t('Clear')));
    }
    if (kept.length) box.appendChild(h('button', { class: 'btn sm ghost', id: 'm2-unkeep', title: t('Remove the kept measures of this floor'), onclick: () => this.removeKeptMeasures() }, icon('trash'), t('Kept: {n}', { n: kept.length })));
  },
  clearMeasures() {
    const sid = this.measureStorey();
    this.measures2d = (this.measures2d || []).filter(m => sid && m.storey !== sid);
    for (const pane of this.panes || []) if (pane.kind === '2d') pane.view.measure = null;
    this.refreshMeasures();
  },
  keepMeasures() {
    const sid = this.measureStorey();
    const take = (this.measures2d || []).filter(m => !sid || m.storey === sid);
    if (!take.length) return;
    const r3 = q => [+q[0].toFixed(4), +q[1].toFixed(4)];
    const ok = this.mutate(pr => { pr.measures = pr.measures || []; for (const m of take) pr.measures.push({ id: uid(), storey: m.storey, a: r3(m.a), b: r3(m.b) }); }, { project: true, keepInspector: true });
    if (!ok) return;
    this.measures2d = (this.measures2d || []).filter(m => !take.includes(m));
    this.toast(t('{n} kept on the plan. PDF plans show them when "Kept measures" is ticked.', { n: take.length }));
    this.refreshMeasures();
  },
  async removeKeptMeasures() {
    const sid = this.measureStorey();
    const n = ((this.project && this.project.measures) || []).filter(m => !sid || m.storey === sid).length;
    if (!n) return;
    if (!await UI.confirm({ title: t('Remove kept measures?'), message: t('The {n} kept measures of this floor go from the plan (Undo brings them back).', { n }), confirmLabel: t('Remove'), danger: true })) return;
    this.mutate(pr => { pr.measures = (pr.measures || []).filter(m => sid && m.storey !== sid); if (!pr.measures.length) delete pr.measures; }, { project: true, keepInspector: true });
    this.refreshMeasures();
  },
});
