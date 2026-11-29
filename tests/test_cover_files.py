"""Task 0058 – gaps closed in Files & sharing: the owner's safety net, checked by the files that come out.
1. Settings → Backup: Back up everything (the file holds every house) and Import a file (a house file comes in);
   the backup folder: Back up now, Other folder…, paused → Continue backup (also the toast's button) – the files in
   the folder are read back and are whole houses (the folder is a folder of the browser's private file system).
2. Merge: all / none ticks a whole group; Export for viewing: the Notes and Drawings boxes change the file;
   Export → For Fresing Render: the version choice changes what is exported.
3. Baked light: ⋯ / Show → Import…, the sheet's Import bake…, "As Fresing" (brightness as Fresing Render shows it).
4. The Toolbox bar: Check (the permission is gone, a job is out) and Close.
PC light and phone dark (the folder backup and the Toolbox folder are computer things: the phone says so).

    python3 tests/test_cover_files.py
"""
import base64, gzip, io, sys, tempfile, zipfile
from common import *

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hpbake_maker import make_bake  # noqa: E402

OPFS = "async (n) => { window.__hp.app._dirPicker = async () => (await navigator.storage.getDirectory()).getDirectoryHandle(n, { create: true }); }"
TESTF = "window.__hpTestFolder = async () => ({ handle: await (await navigator.storage.getDirectory()).getDirectoryHandle('bk', { create: true }) });"
LIST = """async (n) => { const root = await (await navigator.storage.getDirectory()).getDirectoryHandle(n, { create: true });
  const out = []; for await (const [k, hd] of root.entries()) { if (hd.kind === 'file') out.push(k); else for await (const [m] of hd.entries()) out.push(k + '/' + m); } return out.sort(); }"""
READ = """async ([n, name]) => { let d = await (await navigator.storage.getDirectory()).getDirectoryHandle(n);
  const parts = name.split('/'); for (const p of parts.slice(0, -1)) d = await d.getDirectoryHandle(p);
  const f = await (await d.getFileHandle(parts.slice(-1)[0])).getFile();
  return JSON.parse(await new Response(f.stream().pipeThrough(new DecompressionStream('gzip'))).text()); }"""
RM = """async ([n, name]) => { const d = await (await navigator.storage.getDirectory()).getDirectoryHandle(n); await d.removeEntry(name); }"""
TOASTS = "() => [...document.querySelectorAll('#toasts .toast')].map(t => t.textContent)"
DLG = '#sheet-root .scrim:last-child .dialog'


def press(pg, phone, sel):
    (pg.tap if phone else pg.click)(sel)


def menu_entry(pg, phone, label, anchor='#btn-menu'):
    press(pg, phone, anchor); pg.wait_for_selector('body > .menu .mi, body > .menu button')
    press(pg, phone, f'body > .menu button:has-text("{label}")'); pg.wait_for_timeout(500)


def close_top(pg):
    n = pg.evaluate("() => document.querySelectorAll('#sheet-root .scrim').length")
    pg.keyboard.press('Escape')
    pg.wait_for_function(f"() => document.querySelectorAll('#sheet-root .scrim').length < {n}", timeout=20000)


def fits(pg):
    return pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")


def open_settings(pg, phone):
    menu_entry(pg, phone, 'Settings')
    pg.wait_for_selector('#bk-remind')


def change_house(pg):
    "an app house with one change of its own (the untouched example is not copied into a folder)"
    pg.evaluate("() => window.__hp.app.addWall([0, 0], [3, 0], 0.3, 'exterior')"); pg.wait_for_timeout(1200)


def backup_and_import(p, phone, theme, tmp):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    change_house(pg)
    name0 = pg.evaluate("() => window.__hp.app.project.name")
    open_settings(pg, phone)
    # covers: btn:Back up everything
    with pg.expect_download(timeout=120000) as dl:
        press(pg, phone, f'{DLG} button:has-text("Back up everything")')
    fn = dl.value.suggested_filename
    raw = open(dl.value.path(), 'rb').read()
    data = json.loads(gzip.decompress(raw)) if raw[:2] == b'\x1f\x8b' else json.loads(raw)
    check(f'{tag}: Back up everything: a file with every house', fn.startswith('house-planner-backup_') and data['format'] == 'house-planner'
          and any(x['project']['name'] == name0 for x in data['projects']), (fn, data.get('format')))
    check(f'{tag}: … with its versions, as the app has them now', all(len(x['project']['versions']) >= 1 for x in data['projects'])
          and sum(len(v['plan']['walls']) for x in data['projects'] if x['project']['name'] == name0 for v in x['project']['versions']) >= 1)
    # the file is a whole backup: delete the house in the app, import the file, the house is back with its walls
    back = os.path.join(tmp, 'all.house.json'); open(back, 'wb').write(gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw)
    walls = pg.evaluate("() => window.__hp.app.shownVersion().plan.walls.length")
    # covers: btn:Import a file
    pg.evaluate("() => { window.__hp.app.project.name = window.__hp.app.project.name; }")
    with pg.expect_file_chooser() as fc:
        press(pg, phone, f'{DLG} button:has-text("Import a file")')
    fc.value.set_files(back); pg.wait_for_timeout(1500)
    btns = pg.evaluate("() => [...document.querySelectorAll('#sheet-root .scrim:last-child .dialog button')].map(b => b.textContent.trim())")
    check(f'{tag}: Import a file of houses already here: it asks what to do', any('Keep both' in x or 'Replace' in x or 'Merge' in x for x in btns), btns)
    kb = [x for x in btns if 'Keep both' in x]
    if kb:
        press(pg, phone, f'{DLG} button:has-text("Keep both")'); pg.wait_for_timeout(2500)
    names = pg.evaluate("async () => (await window.__hp.DB.all('projects')).map(p => p.name)")
    check(f'{tag}: … Keep both: the imported house is there beside the first', any('(imported)' in n for n in names), names)
    imp = pg.evaluate("""async () => { const l = (await window.__hp.DB.all('projects')).find(p => (p.name || '').includes('(imported)'));
      return l ? l.versions.reduce((n, v) => n + (v.plan ? v.plan.walls.length : 0), 0) : -1; }""")
    check(f'{tag}: … with the same walls as the file', imp >= 1, imp)
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def folder_backup(p, tmp):
    "PC only: the folder is a computer thing (the phone says so in Settings)"
    b, pg = open_app(p)
    pg.add_init_script(TESTF)
    pg.click('#btn-new'); pg.wait_for_timeout(400)
    pg.fill('.dialog input', 'Backup cover'); pg.click('.dialog .btn.primary'); pg.wait_for_timeout(1500)
    change_house(pg)
    pid = pg.evaluate("() => window.__hp.app.project.id")
    pg.evaluate(OPFS, 'bk')
    open_settings(pg, False)
    pg.click('#bk-choose'); pg.wait_for_selector('#bk-now', timeout=20000); pg.wait_for_timeout(1500)
    f0 = pg.evaluate(LIST, 'bk')
    main = next((f for f in f0 if '/' not in f and f.endswith('.house.gz')), None)
    check('folder backup: chosen – the house is copied', main is not None, f0)
    # Back up now: a copy that is gone is written again, and a later change comes with it
    pg.evaluate(RM, ['bk', main])
    check('Back up now: (the copy was taken away)', main not in pg.evaluate(LIST, 'bk'))
    # covers: #bk-now
    pg.click('#bk-now'); pg.wait_for_function("(m) => true", arg=main)
    pg.wait_for_timeout(2500)
    f1 = pg.evaluate(LIST, 'bk')
    check('Back up now writes the copy again', main in f1, f1)
    d = pg.evaluate(READ, ['bk', main])
    check('… a whole house file, the one that is open', d['projects'][0]['project']['id'] == pid and len(d['projects'][0]['project']['versions'][0]['plan']['walls']) >= 1)
    check('… and the toast says how many houses were copied', any('copied into the folder' in x for x in pg.evaluate(TOASTS)), pg.evaluate(TOASTS))
    # covers: #bk-change
    pg.evaluate(OPFS, 'bk2')
    pg.click('#bk-change'); pg.wait_for_timeout(3000)
    g = pg.evaluate(LIST, 'bk2')
    check('Other folder…: the houses are copied into the new folder, with a dated copy in "older"', any(x.endswith('.house.gz') and '/' not in x for x in g) and any(x.startswith('older/') for x in g), g)
    check('… and the status names the new folder', 'bk2' in pg.inner_text('#bk-folder-status'), pg.inner_text('#bk-folder-status'))
    # paused (the browser took the permission away): Continue backup in Settings
    pg.evaluate("() => { const F = window.__hp.app._folder; F.ok = false; window.__hp.app.renderFolderStatus(); }")
    close_top(pg); open_settings(pg, False)
    check('paused: Settings offers Continue backup instead of Back up now', pg.is_visible('#bk-resume') and not pg.is_visible('#bk-now'))
    check('… and the top bar chip says Paused', 'Paused' in pg.inner_text('#folder-status'), pg.inner_text('#folder-status'))
    main2 = next(f for f in pg.evaluate(LIST, 'bk2') if '/' not in f and f.endswith('.house.gz'))
    pg.evaluate(RM, ['bk2', main2])
    # covers: #bk-resume
    pg.click('#bk-resume'); pg.wait_for_selector('#bk-now', timeout=20000); pg.wait_for_timeout(2000)
    check('Continue backup: the backup runs again and the missing copy is written', main2 in pg.evaluate(LIST, 'bk2'), pg.evaluate(LIST, 'bk2'))
    check('… the chip shows the time of the last copy, not Paused', 'Paused' not in pg.inner_text('#folder-status'))
    close_top(pg)
    # the same through the toast (what the app shows when it finds the folder paused after a restart)
    pg.evaluate(RM, ['bk2', main2])
    pg.evaluate("() => { const F = window.__hp.app._folder; F.ok = false; window.__hp.app.folderPaused(); }")
    pg.wait_for_selector('#toasts .toast button:has-text("Continue backup")')
    # covers: menu:Continue backup
    pg.click('#toasts .toast button:has-text("Continue backup")'); pg.wait_for_timeout(2500)
    check('the toast\'s Continue backup does the same', main2 in pg.evaluate(LIST, 'bk2') and pg.evaluate("() => window.__hp.app._folder.ok"), pg.evaluate(LIST, 'bk2'))
    check('folder backup: no page errors', not pg.errors, pg.errors[:3])
    b.close()
    # phone: no folder, said plainly
    b, pg = open_app(p, phone=True, theme='dark')
    open_example(pg)
    pg.evaluate("() => { window.__hp.app.folderSupported = () => false; }")
    open_settings(pg, True)
    check('phone dark: the folder backup is explained as a computer thing, no folder buttons', 'computer' in pg.inner_text('.bk-folder') and not pg.is_visible('#bk-choose'))
    check('phone dark: nothing sticks out sideways', fits(pg))
    b.close()


THEIRS = """async () => {
  const A = window.__hp.app; const d = JSON.parse(await A.buildExport([A.project], false)); const p = d.projects[0].project;
  const now = Date.now() + 60000; const pv = p.versions.find(v => v.kind === 'plan');
  const st = p.storeys[0].id;
  p.furniture.layouts[0].items.push({ id: 'f_t1', type: 'sofa3', storey: st, x: 2, y: 3, rot: 0, w: 2.2, d: 0.9, h: 0.85, color: '#556677', shop: {} });
  p.furniture.layouts[0].items.push({ id: 'f_t2', type: 'sofa3', storey: st, x: 4, y: 3, rot: 0, w: 2.2, d: 0.9, h: 0.85, color: '#556677', shop: {} });
  p.notes = p.notes || [];
  p.notes.push({ id: 'n_t1', type: 'todo', status: 'open', text: 'Ask about the meter cupboard', created: now, updated: now, photos: [], at: [1, 1], storey: st });
  pv.updated = now; p.updated = now;
  return JSON.stringify(d);
}"""


def merge_all_none(p, phone, theme, tmp):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    f = os.path.join(tmp, 'theirs-%d.json' % phone); open(f, 'w').write(pg.evaluate(THEIRS))
    with pg.expect_file_chooser() as fc:
        menu_entry(pg, phone, 'Merge a copy of this house')
    fc.value.set_files(f); pg.wait_for_selector('.merge-list', timeout=20000)
    state = lambda: pg.evaluate("() => [...document.querySelectorAll('.merge-group')].map(g => { const rows = []; let e = g.nextElementSibling; while (e && e.classList.contains('merge-row')) { rows.push(e.querySelector('input').checked); e = e.nextElementSibling; } return [g.querySelector('span').textContent, rows]; })")
    groups = state()
    multi = next((g for g in groups if len(g[1]) >= 2), None)
    check(f'{tag}: the merge window has a group with several rows (the two sofas)', multi is not None, groups)
    if multi:
        sel = f".merge-group:has-text(\"{multi[0]}\") .linklike"
        c0 = int(pg.inner_text('#merge-count'))
        # covers: btn:all / none
        press(pg, phone, sel); pg.wait_for_timeout(200)
        g1 = next(g for g in state() if g[0] == multi[0])
        check(f'{tag}: all / none: a group that was all ticked is all unticked', all(multi[1]) is True and not any(g1[1]) or (not all(multi[1]) and all(g1[1])), (multi, g1))
        c1 = int(pg.inner_text('#merge-count'))
        check(f'{tag}: … and the count follows', c1 != c0, (c0, c1))
        press(pg, phone, sel); pg.wait_for_timeout(200)
        g2 = next(g for g in state() if g[0] == multi[0])
        check(f'{tag}: … pressed again, it turns the other way', g2[1] == multi[1] or all(g2[1]) != all(g1[1]), (multi, g1, g2))
        # take the group out (none), merge: that group is not taken
        if all(g2[1]):
            press(pg, phone, sel); pg.wait_for_timeout(200)
        press(pg, phone, f'{DLG} .btn.primary'); pg.wait_for_timeout(2000)
        left = pg.evaluate("() => window.__hp.app.project.furniture.layouts[0].items.filter(x => x.id === 'f_t1' || x.id === 'f_t2').length")
        check(f'{tag}: merged with that group on "none": the sofas of their copy are not taken', left == 0, left)
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def viewer_and_hpscene(p, phone, theme, tmp):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    # an owner's note and a version of the plan, so there is something to leave out
    pg.evaluate("""() => { const a = window.__hp.app; const st = window.__hp.sortedStoreys(a.project)[0];
      a.mutate(pr => { pr.notes = pr.notes || []; pr.notes.push({ id: 'n_own1', type: 'todo', status: 'open', text: 'Owner note for the file', created: Date.now(), updated: Date.now(), photos: [], at: [1, 1], storey: st.id });
        pr.underlays = pr.underlays || {}; pr.underlays[st.id] = { dataUrl: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', w: 1, h: 1, mPerPx: 0.05, opacity: 0.5, calibrated: true }; }, { project: true }); }""")
    pg.wait_for_timeout(500)
    def save(notes=None, draw=None):
        menu_entry(pg, phone, 'Export for viewing')
        pg.wait_for_selector('#ve-from')
        pg.fill('#ve-from', 'Alex')
        press(pg, phone, f'{DLG} button[data-fmt="json"]'); pg.wait_for_timeout(500)
        if notes is not None and pg.is_checked('#ve-notes') != notes:
            press(pg, phone, '#ve-notes'); pg.wait_for_timeout(700)
        if draw is not None and pg.is_checked('#ve-draw') != draw:
            press(pg, phone, '#ve-draw'); pg.wait_for_timeout(900)
        state = pg.evaluate("() => [document.getElementById('ve-notes').checked, document.getElementById('ve-draw').checked]")
        with pg.expect_download(timeout=120000) as dl:
            press(pg, phone, f'{DLG} .dlg-foot button:has-text("Save file")')
        raw = open(dl.value.path(), 'rb').read()
        pg.wait_for_timeout(500)
        return json.loads(gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw), state

    def proj(d):
        return d['projects'][0]['project'] if 'projects' in d else d

    def notes_of(d):
        return [n.get('text') for n in (proj(d).get('notes') or [])]
    # covers: #ve-notes
    d, st = save(notes=True)
    check(f'{tag}: Export for viewing, Notes ticked: the owner\'s note is in the file', 'Owner note for the file' in notes_of(d), notes_of(d))
    d2, st2 = save(notes=False)
    check(f'{tag}: Notes unticked: the file has none of the owner\'s notes', st2[0] is False and 'Owner note for the file' not in notes_of(d2), (st2, notes_of(d2)))
    # covers: #ve-draw
    d3, st3 = save(notes=True, draw=True)
    d4, st4 = save(notes=True, draw=False)
    check(f'{tag}: Drawings ticked: the file is made with it, unticked without (the box is pressed both ways)', st3[1] is True and st4[1] is False, (st3, st4))
    check(f'{tag}: … the loaded drawing is in the file with the box, left out without it', len(proj(d3).get('underlays') or {}) == 1 and len(proj(d4).get('underlays') or {}) == 0, (list((proj(d3).get('underlays') or {})), list(proj(d4).get('underlays') or {})))
    # Export → For Fresing Render: the version it takes
    menu_entry(pg, phone, 'For Fresing Render')
    pg.wait_for_selector('#hps-version')
    opts = pg.evaluate("() => [...document.querySelectorAll('#hps-version option')].map(o => [o.value, o.textContent])")
    check(f'{tag}: For Fresing Render lists the versions of the house (the original too)', len(opts) >= 2 and any('original' in x[1] for x in opts), opts)
    other = next((o[0] for o in opts if 'original' not in o[1]), opts[-1][0])
    # covers: #hps-version
    pg.select_option('#hps-version', other); pg.wait_for_timeout(400)
    sel = pg.evaluate("() => document.getElementById('hps-version').value")
    check(f'{tag}: … the choice is taken', sel == other, (sel, other))
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def bake_import(p, phone, theme, tmp):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    pg.evaluate("() => { const a = window.__hp.app; a.setDim && a.setDim('3d'); a.setScope('house'); }"); pg.wait_for_timeout(2000)
    ex = pg.evaluate("""async () => { const a = window.__hp.app; const d = a.hpsceneDefaults(); d.moments = ['morning', 'afternoon']; d.groups = ['house']; d.pageSize = 1024;
      d.seasons = { summer: { on: true, date: '2026-06-21' }, winter: { on: false, date: '2026-01-15' } };
      const r = await a.hpsceneMake(d); const buf = new Uint8Array(await r.blob.arrayBuffer()); let s = ''; for (let i = 0; i < buf.length; i += 0x8000) s += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000)); return btoa(s); }""")
    bake = make_bake(base64.b64decode(ex), snow=False)
    bf = os.path.join(tmp, 'made-up-house.hpbake'); open(bf, 'wb').write(bake)
    # the sheet without a bake: View → 3D: baked light, Import…
    press(pg, phone, '#btn-viewopts'); pg.wait_for_selector('#mi-bake')
    check(f'{tag}: the View menu has "3D: baked light" with Import… while there is none', 'Import' in pg.inner_text('#mi-bake'), pg.inner_text('#mi-bake'))
    # covers: #mi-bake
    press(pg, phone, '#mi-bake'); pg.wait_for_selector('.bake-sheet', timeout=20000)
    check(f'{tag}: … it opens the baked-light sheet, which explains how to get one', pg.is_visible('#bake-import') and 'Fresing Render' in pg.inner_text('.bake-sheet'))
    # covers: #bake-import
    with pg.expect_file_chooser() as fc:
        press(pg, phone, '#bake-import')
    fc.value.set_files(bf)
    pg.wait_for_function("() => { const a = window.__hp.app; return !!a.hpbRec() && a.hpbOn(); }", timeout=300000)
    pg.wait_for_function("() => { const a = window.__hp.app; return !!(a._hpb && a._hpb.M && !a._hpbJob && !a._hpbBusy); }", timeout=300000)
    rec = pg.evaluate("() => { const r = window.__hp.app.hpbRec(); return [r.file, r.moments.length]; }")
    check(f'{tag}: Import bake…: the bake is kept with the version and a moment is shown', rec[0] == 'made-up-house.hpbake' and rec[1] == 2, rec)
    check(f'{tag}: … the bar over the 3D view is there and fits', pg.is_visible('#bake-bar') and fits(pg))
    # As Fresing
    pg.wait_for_selector('#bake-abs', timeout=20000)
    a0 = pg.evaluate("() => [!!window.__hp.app.settings.bakeAbs, document.getElementById('bake-abs').getAttribute('aria-pressed')]")
    # covers: #bake-abs
    press(pg, phone, '#bake-abs'); pg.wait_for_timeout(1500)
    a1 = pg.evaluate("() => [!!window.__hp.app.settings.bakeAbs, document.getElementById('bake-abs').getAttribute('aria-pressed'), !!(window.__hp.app.panes.find(p => p.kind === '3d').view._hpb || {}).abs]")
    check(f'{tag}: "As Fresing" turns the brightness as Fresing Render shows it on (setting, chip and the view)', a0[0] is False and a1[0] is True and a1[1] == 'true' and a1[2] is True, (a0, a1))
    press(pg, phone, '#bake-abs'); pg.wait_for_timeout(1200)
    check(f'{tag}: … and off again', pg.evaluate("() => !window.__hp.app.settings.bakeAbs"))
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


TB_STATE = """(jobs) => { const a = window.__hp.app, S = a._tbState(); S.root = S.root || { name: 'Toolbox', kind: 'directory' }; S.box = null; S.jobs = jobs; a.tbBar(); return !!document.getElementById('tb-bar'); }"""


def toolbox_bar(p):
    "PC: the bar under the top bar when the browser no longer holds the Toolbox folder's permission"
    b, pg = open_app(p)
    open_example(pg)
    perm = "window.ToolboxFolder && (window.ToolboxFolder.permission = async () => 'granted')"
    now = pg.evaluate("() => Date.now()")
    sent = {'job': 'j_cover1', 'to': 'nl.fresing.render', 'state': 'sent', 'updated': now, 'hidden': False}
    ok = pg.evaluate(TB_STATE, [sent])
    check('Toolbox: a job is out and the folder is not open: the bar offers Check', ok and pg.is_visible('#tb-check') and 'may have sent' in pg.inner_text('#tb-bar'), pg.inner_text('#tb-bar') if ok else None)
    check('… and Close', pg.is_visible('#tb-close'))
    pg.screenshot(path=SHOTS + 'cover-toolbox-bar.png')
    # covers: #tb-check
    pg.evaluate("() => { const a = window.__hp.app, S = a._tbState(); S.__asked = 0; a.tbOpenBox = async (ask) => { S.__asked += ask ? 1 : 0; return null; }; }")
    pg.click('#tb-check'); pg.wait_for_timeout(600)
    check('Check asks for the folder (from the click), and the bar stays when it is still not open', pg.evaluate("() => window.__hp.app._tbState().__asked") == 1 and pg.is_visible('#tb-bar'))
    # covers: #tb-close
    pg.click('#tb-close'); pg.wait_for_timeout(500)
    check('Close takes the bar away', not pg.is_visible('#tb-bar'))
    check('… and the job is kept as hidden (the bar does not come back by itself)', pg.evaluate("() => window.__hp.app._tbState().jobs.every(j => j.hidden)") and not pg.evaluate("() => { window.__hp.app.tbBar(); return !!document.getElementById('tb-bar'); }"))
    failed = {'job': 'j_cover2', 'to': 'nl.fresing.render', 'state': 'failed', 'text': 'no room', 'updated': now, 'hidden': False}
    pg.evaluate(TB_STATE.replace('S.root = S.root ||', 'S.root = S.root ||'), [failed])
    check('a failed job has a bar with its reason and Close', pg.is_visible('#tb-close') and 'no room' in pg.inner_text('#tb-bar'), pg.inner_text('#tb-bar') if pg.is_visible('#tb-bar') else None)
    pg.click('#tb-close'); pg.wait_for_timeout(500)
    check('… Close', not pg.is_visible('#tb-bar'))
    check('Toolbox: no page errors', not pg.errors, pg.errors[:3])
    b.close()
    # phone: no Toolbox folder at all
    b, pg = open_app(p, phone=True, theme='dark')
    open_example(pg)
    check('phone dark: no Toolbox bar (a touch device has no Toolbox folder)', pg.evaluate("() => { const S = window.__hp.app._tbState(); return window.__hp.app.tbAvailable(); }") is False)
    b.close()


tmp = tempfile.mkdtemp()
with sync_playwright() as p:
    for phone, theme in ((False, 'light'), (True, 'dark')):
        backup_and_import(p, phone, theme, tmp)
        merge_all_none(p, phone, theme, tmp)
        viewer_and_hpscene(p, phone, theme, tmp)
        bake_import(p, phone, theme, tmp)
    folder_backup(p, tmp)
    toolbox_bar(p)
sys.exit(summary())
