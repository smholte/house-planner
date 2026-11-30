"""The realistic catalogue (task 0072, realism plan 0013): catalogue sofas, beds, tables, chairs … draw as the free Poly
Haven models of the library where one fits their type and their typed size; the simple look otherwise.
Without a browser: every pairing names a Poly Haven model of the library and a catalogue type, with its reason.
PC light and phone dark, on the app folder (the web version's way): the made-up house's sofa draws as "Sofa 02" stretched
to its size; its 2D symbol and the saved piece are the same in both looks; a size no model fits keeps the simple look, the
details say so and "Realistic size" takes the nearest model's size; the colour field says what it changes; Settings → 3D
on this device → Furniture look: Simple / Realistic / Auto (Realistic on a computer, Simple at the Phone level).
The single file without a library: the simple look, and the details say why."""
import json, os, re, sys
from common import *

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SINGLE = os.path.join(ROOT, 'dist', 'house-planner.html')
PH = json.load(open(os.path.join(ROOT, 'build', 'polyhaven.json')))['models']
SRC = open(os.path.join(ROOT, 'src', 'furniture.js'), encoding='utf-8').read()

# ───────── without a browser ─────────
block = SRC[SRC.index('const FURN_REAL = {'):SRC.index('const REAL_TOL')]
pairs = re.findall(r"^\s+(\w+): \{ why: '([^']+)', models: \[(.*)\] \},$", block, re.M)
types = set(re.findall(r"\{ id: '(\w+)', cat:", SRC))
named = [m for _, _, ms in pairs for m in re.findall(r"m: '(\w+)'", ms)]
check(f'{len(pairs)} catalogue types have realistic models, each with its reason', len(pairs) >= 15 and all(len(w) >= 8 for _, w, _ in pairs), [p[0] for p in pairs])
check('… every type is a catalogue type', all(t in types for t, _, _ in pairs), [t for t, _, _ in pairs if t not in types])
check('… every model is a Poly Haven model of the library (build/polyhaven.json)', named and all(m in PH for m in named), [m for m in named if m not in PH])
check('… sofas, beds, tables and chairs among them', {'sofa3', 'sofa2', 'armchair', 'dtable', 'chair', 'bed2', 'bed1', 'coffee'} <= {t for t, _, _ in pairs})

ITEM = "(type) => window.__hp.app.activeLayout().items.find(f => f.type === type)"
REAL = """(id) => { const v = window.__hp.app.panes.find(p => p.kind === '3d').view; let k = null; v.group.traverse(o => { if (o.userData.furn === id && o.userData.real) k = o.userData.real; }); return k; }"""
LOOK = "(id) => { const H = window.__hp, f = H.app.activeLayout().items.find(x => x.id === id); const L = H.realLook(f); return [L.why, L.real ? L.real.key : null, L.best ? L.best.key : null]; }"


def run(p, phone):
    tag = 'phone' if phone else 'PC'
    b, pg = open_app(p, phone=phone, theme='dark' if phone else 'light')
    def press(sel):
        try: (pg.tap if phone else pg.click)(sel, timeout=20000)
        except Exception:
            pg.screenshot(path=SHOTS + 'furnlook-fail.png'); print('could not press', sel); raise
    open_example(pg)
    press('#mode-switch button[data-mode="furnish"]'); pg.wait_for_timeout(800)
    pg.evaluate("() => { window.__hp.app.settings.pip = false; window.__hp.app.updatePip(); }")
    pg.evaluate("() => window.__hp.Settings.set('furnLook', undefined)")   # (common.py starts the tests in the simple look)
    lvl = pg.evaluate("() => window.__hp.level3d(window.__hp.app.settings)")
    auto_real = pg.evaluate("() => window.__hp.furnLookReal()")
    check(f'{tag}: Auto at the level {lvl}: ' + ('Simple (Phone: less memory)' if lvl == 'phone' else 'Realistic'), auto_real == (lvl != 'phone'), (lvl, auto_real))
    pg.evaluate("() => window.__hp.Settings.set('furnLook', 'real')")
    sofa = pg.evaluate(ITEM, 'sofa3')
    keys0 = sorted(sofa.keys())
    sym0 = pg.evaluate("(id) => JSON.stringify(window.__hp.furnSymbol(window.__hp.app.activeLayout().items.find(f => f.id === id)))", sofa['id'])
    look = pg.evaluate(LOOK, sofa['id'])
    check(f'{tag}: the made-up sofa (220 × 90 × 85) fits Poly Haven\'s "Sofa 02"', look == ['real', 'l:ph-sofa_02', 'l:ph-sofa_02'], look)
    # 3D: drawn as the model (read from the library the first time)
    pg.evaluate("() => { const a = window.__hp.app; a.setDim('3d'); a.setScope('storey'); a.view.storeyId = a.project.storeys.find(s => s.name === 'Begane grond').id; a.renderEditorChrome(); a.setupPanes(true); }")
    pg.wait_for_function(f"(id) => ({REAL})(id) === 'l:ph-sofa_02'", arg=sofa['id'], timeout=180000)
    box = pg.evaluate("""(id) => { const v = window.__hp.app.panes.find(p => p.kind === '3d').view, T = window.__hp.THREE; let g = null; v.group.traverse(o => { if (!g && o.userData.furn === id && o.userData.real) g = o; });
      const b = new T.Box3().setFromObject(g), s = b.getSize(new T.Vector3()); return [s.x, s.z, s.y].map(x => +x.toFixed(2)); }""", sofa['id'])
    check(f'{tag}: … in 3D as the model, stretched to the typed size ({box})', near(box[0], 2.2, 0.03) and near(box[1], 0.9, 0.03) and near(box[2], 0.85, 0.03), box)
    chairs = pg.evaluate("() => { const H = window.__hp; return H.app.activeLayout().items.filter(f => ['chair', 'dtable', 'coffee', 'armchair'].includes(f.type)).map(f => H.realLook(f).why); }")
    check(f'{tag}: … the dining table, chairs, coffee table and armchair realistic too', chairs and all(w == 'real' for w in chairs), chairs)
    turned = pg.evaluate(LOOK, pg.evaluate(ITEM, 'coffee')['id'])
    check(f'{tag}: … the coffee table: the modern one, turned to lie lengthwise', turned[1] == 'l:ph-modern_coffee_table_01', turned)
    sym1 = pg.evaluate("(id) => JSON.stringify(window.__hp.furnSymbol(window.__hp.app.activeLayout().items.find(f => f.id === id)))", sofa['id'])
    after = pg.evaluate("(id) => window.__hp.app.activeLayout().items.find(f => f.id === id)", sofa['id'])
    check(f'{tag}: … its 2D symbol and the saved piece are unchanged (the look is chosen at draw time)', sym0 == sym1 and sorted(after.keys()) == keys0 and after == sofa, (keys0, sorted(after.keys())))
    # a size no model fits: the simple look, and why
    pg.evaluate("() => window.__hp.app.setDim('2d')"); pg.wait_for_timeout(500)
    pg.evaluate("(id) => window.__hp.app.furnMutate(l => { const f = l.items.find(x => x.id === id); f.w = 4.0; })", sofa['id']); pg.wait_for_timeout(300)
    pg.evaluate("(id) => window.__hp.app.select({ type: 'furn', ids: [id] })", sofa['id']); pg.wait_for_timeout(600)
    if phone: pg.evaluate("() => document.getElementById('f-furn-look').scrollIntoView()")
    st = pg.evaluate("() => { const e = document.getElementById('f-furn-look'); return e ? [e.dataset.look, e.textContent] : null; }")
    check(f'{tag}: a sofa of 4 m: the simple look; the details say no model fits and name the nearest', st and st[0] == 'size' and 'Sofa 03' in st[1] and '273 × 93 × 112 cm' in st[1], st)
    edge = pg.evaluate("""(id) => { const H = window.__hp, f = { ...H.app.activeLayout().items.find(x => x.id === id), w: 1.8072 * 1.3, d: 0.8178, h: 0.7095 };
      const a = H.realLook(f).why; f.w = 1.8072 * 1.4; return [a, H.realLook(f).why]; }""", sofa['id'])
    check(f'{tag}: … 30 % longer than the model still realistic, 40 % not', edge == ['real', 'size'], edge)
    press('#f-furn-realsize'); pg.wait_for_timeout(600)
    it = pg.evaluate("(id) => window.__hp.app.activeLayout().items.find(f => f.id === id)", sofa['id'])
    st = pg.evaluate("() => document.getElementById('f-furn-look').dataset.look")
    check(f'{tag}: … "Realistic size" takes that model\'s size (273 × 93 × 112): realistic again', near(it['w'], 2.731, 0.002) and near(it['d'], 0.925, 0.002) and near(it['h'], 1.118, 0.002) and st == 'real', (it['w'], it['d'], it['h'], st))
    lab = pg.evaluate("() => [...document.querySelectorAll('.insp-sec .flabel')].map(e => e.textContent).find(x => x.startsWith('Colour')) || ''")
    check(f'{tag}: … its colour field says the colour is for 2D and the simple look only', lab == 'Colour (2D and the simple look only)', lab)
    pg.screenshot(path=SHOTS + f'furnlook-details-{tag.lower()}.png')
    # Settings → 3D on this device → Furniture look
    if phone: pg.evaluate("() => { const a = window.__hp.app; if (a.selection) a.select(null); a.toggleInspector(false); }"); pg.wait_for_timeout(300)
    pg.evaluate("() => { window.__hp.app.settingsSheet(); }"); pg.wait_for_selector('#set-furnlook')
    pg.evaluate("() => document.getElementById('set-furnlook-row').scrollIntoView()"); pg.wait_for_timeout(300)
    labels = pg.evaluate("() => [...document.querySelectorAll('#set-furnlook button')].map(b => [b.dataset.k, b.textContent, b.getAttribute('aria-pressed')])")
    check(f'{tag}: Settings → 3D on this device: Furniture look Auto / Realistic / Simple, Realistic chosen',
          [l[0] for l in labels] == ['auto', 'real', 'simple'] and labels[1][2] == 'true' and labels[0][1] == ('Auto (Simple)' if lvl == 'phone' else 'Auto (Realistic)'), labels)
    wide = pg.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth, Math.max(...[...document.querySelectorAll('#set-furnlook-box *')].map(e => e.getBoundingClientRect().right))]")
    check(f'{tag}: … fits the screen', wide[0] <= wide[1] and wide[2] <= wide[1] + 1, wide)
    pg.screenshot(path=SHOTS + f'furnlook-settings-{tag.lower()}.png')
    # covers: [data-act=set-furnlook-choice]
    press('#set-furnlook button[data-k="simple"]'); pg.wait_for_timeout(400)
    check(f'{tag}: … Simple: kept on this device', pg.evaluate("() => window.__hp.Settings.values.furnLook") == 'simple' and not pg.evaluate("() => window.__hp.furnLookReal()"))
    press('#set-furnlook button[data-k="auto"]'); pg.wait_for_timeout(400)
    check(f'{tag}: … Auto: the level\'s choice again', pg.evaluate("() => window.__hp.Settings.values.furnLook") is None and pg.evaluate("() => window.__hp.furnLookReal()") == auto_real)
    press('#set-furnlook button[data-k="real"]'); pg.wait_for_timeout(400)
    check(f'{tag}: … Realistic', pg.evaluate("() => window.__hp.Settings.values.furnLook") == 'real')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    # in 3D: Simple draws the plain shapes again, nothing of the house changes
    pg.evaluate("() => { window.__hp.app.select(null); window.__hp.app.setDim('3d'); }")
    pg.wait_for_function(f"(id) => ({REAL})(id) === 'l:ph-sofa_03'", arg=sofa['id'], timeout=120000)
    pg.evaluate("() => window.__hp.app.setFurnLook('simple')"); pg.wait_for_timeout(1500)
    n = pg.evaluate("() => { const v = window.__hp.app.panes.find(p => p.kind === '3d').view; let n = 0, f = 0; v.group.traverse(o => { if (o.userData.real) n++; if (o.isMesh && o.userData.furn) f++; }); return [n, f]; }")
    check(f'{tag}: Simple in 3D: no realistic model left, the furniture drawn', n[0] == 0 and n[1] > 50, n)
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


def single(p):
    "the single file has no library: the simple look, and the details say why"
    b = p.chromium.launch(args=GL)
    pg = b.new_context(viewport={'width': 1280, 'height': 800}).new_page(); pg.set_default_timeout(90000)
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + SINGLE); pg.wait_for_function("() => window.__hp && window.__hp.TEXLIB.ready", timeout=90000)
    pg.evaluate("() => { window.__hp.Settings.set('ao', false); window.__hp.Settings.set('furnLook', 'real'); }")
    pg.click('#btn-example'); pg.wait_for_timeout(2500)
    sofa = pg.evaluate(ITEM, 'sofa3')
    look = pg.evaluate(LOOK, sofa['id'])
    check('single file without the library: the simple look (no realistic model on this device)', look[0] == 'lib', look)
    pg.click('#mode-switch button[data-mode="furnish"]'); pg.wait_for_timeout(800)
    pg.evaluate("(id) => window.__hp.app.select({ type: 'furn', ids: [id] })", sofa['id']); pg.wait_for_timeout(500)
    note = pg.evaluate("() => (document.getElementById('f-furn-look') || {}).textContent || ''")
    check('… the details say the realistic models are in the library, not on this device', 'not on this device' in note, note)
    pg.evaluate("() => window.__hp.app.setDim('3d')"); pg.wait_for_timeout(6000)
    n = pg.evaluate("() => { const v = window.__hp.app.panes.find(p => p.kind === '3d').view; let n = 0, f = 0; v.group.traverse(o => { if (o.userData.real) n++; if (o.isMesh && o.userData.furn) f++; }); return [n, f]; }")
    check('… in 3D the plain shapes', n[0] == 0 and n[1] > 50, n)
    check('… no page errors', not errs, errs[:3])
    b.close()


with sync_playwright() as p:
    for phone in ([True] if os.environ.get('ONLY_PHONE') else [False, True]):
        run(p, phone=phone)
    single(p)

sys.exit(summary())
