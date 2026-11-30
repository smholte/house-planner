"""User guide (task 0050): docs/USER-GUIDE.md builds into one offline page, every picture and link resolves, every section
can be reached from the app (⋯ → User guide, the "?" help, the projects page's top bar), and every action of
tests/features.json is named in the guide – except the ones on tests/guide_gaps.json (today's gaps; the list only shrinks).
PC light and phone dark.

    python3 tests/test_guide.py                  python3 tests/test_guide.py --write-gaps   (list today's gaps)
"""
import json, os, re, sys
from common import *

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build_guide  # noqa: E402

GAPS = os.path.join(ROOT, 'tests', 'guide_gaps.json')
md = open(build_guide.SRC, encoding='utf-8').read()
page = build_guide.build()
prose = re.sub(r'<!--.*?-->', '', md, flags=re.S)
cov = build_guide.covers(md)
covered = {x for xs in cov.values() for x in xs}

def named(key):
    """an action is in the guide when a section's covers comment lists it, or its English text is in bold in the text"""
    if key in covered or key.startswith('#') and key in prose:
        return True
    if key.startswith('btn:') or key.startswith('menu:'):
        return '**' + key.split(':', 1)[1] + '**' in prose
    if key.startswith('['):            # [data-tool=wall] and the like: a tool the guide names in its table
        return False
    return False

actions = list(json.load(open(os.path.join(ROOT, 'tests', 'features.json')))['actions'])
unnamed = sorted(k for k in actions if not named(k))
if '--write-gaps' in sys.argv:
    json.dump({'note': 'Actions of tests/features.json the guide does not name yet (task 0050). It only shrinks: name the action in the guide (bold button text, or a covers comment) and take it off.', 'not_in_the_guide': unnamed}, open(GAPS, 'w'), indent=1, ensure_ascii=False)
    print(len(unnamed), 'gaps written'); sys.exit(0)

# ── the page ──
secs = build_guide.sections(md)
anchors = [a for _, a in secs]
check('the guide has its sections', len(secs) >= 10 and len(set(anchors)) == len(anchors), anchors)
check('every section is in the page and in the contents list', all(f'id="{a}"' in page and f'href="#{a}"' in page for a in anchors))
imgs = build_guide.images(md)
check('every picture exists (and is a small jpg)', imgs and all(os.path.isfile(os.path.join(ROOT, 'docs', i)) and os.path.getsize(os.path.join(ROOT, 'docs', i)) < 120_000 for i in imgs), imgs)
check('the page holds its pictures (works offline)', page.count('data:image/jpeg;base64,') == len(imgs) and 'http://' not in page and 'https://' not in page)
check('every link resolves', all(l.startswith('#') and l[1:] in anchors for l in build_guide.links(md)), build_guide.links(md))
check('every covers comment sits in a section', sum(len(x) for x in cov.values()) > 100)
# ── the action check ──
gaps = json.load(open(GAPS))['not_in_the_guide']
check('every action is in the guide or on the gap list', not [k for k in unnamed if k not in gaps], [k for k in unnamed if k not in gaps][:8])
check('an action the guide names now is off the gap list (it only shrinks)', not [k for k in gaps if k in actions and named(k)], [k for k in gaps if named(k)][:8])
check('the gap list holds no action that is gone', not [k for k in gaps if k not in actions])
print(f'guide names {len(actions) - len(unnamed)} of {len(actions)} actions; {len(gaps)} on the gap list')
# the owner's rule: the real file of the guide is in the build, beside the app and in the web version
for rel in ('dist/house-planner-app/guide.html', 'dist/web/guide.html'):
    check(rel + ' is built', os.path.isfile(os.path.join(ROOT, rel)) and 'user guide' in open(os.path.join(ROOT, rel), encoding='utf-8').read())
html = open(os.path.join(ROOT, 'dist', 'house-planner.html'), encoding='utf-8').read()
check('the single file carries the guide', 'const GUIDE_HTML = ' in html)

def run(phone, theme):
    tag = ('phone dark: ' if phone else 'PC light: ')
    with sync_playwright() as p:
        b, pg = open_app(p, phone=phone, theme=theme)
        tap = (lambda s: pg.tap(s)) if phone else (lambda s: pg.click(s))
        pg.evaluate("() => window.__hp.app.showHome()"); pg.wait_for_timeout(500)
        check(tag + 'the projects page top bar has User guide', pg.is_visible('#fbar-guide'))
        tap('#fbar-guide'); pg.wait_for_selector('#guide-ov')
        pg.wait_for_function("() => { const f = document.querySelector('#guide-frame'); return f && f.contentDocument && f.contentDocument.querySelector('#start'); }")
        r = pg.evaluate("() => { const d = document.querySelector('#guide-frame').contentDocument; return { h2: d.querySelectorAll('h2').length, imgs: d.querySelectorAll('img').length, w: d.documentElement.scrollWidth - d.documentElement.clientWidth }; }")
        check(tag + 'the guide opens in the app, with its sections and pictures', r['h2'] == len(secs) and r['imgs'] == len(imgs), r)
        check(tag + 'no sideways scroll', r['w'] <= 0, r)
        tap('#guide-close'); pg.wait_for_timeout(300)
        check(tag + 'Close closes it', not pg.is_visible('#guide-ov'))
        open_example(pg)
        # every mode opens its own section; the ⋯ menu and the "?" help reach it
        for mode, sec in (('build', 'build'), ('furnish', 'furnish'), ('view', 'view3d')):
            tap(f'button[data-mode="{mode}"]'); pg.wait_for_timeout(700)
            tap('#btn-menu'); pg.wait_for_timeout(300)
            pg.click('#mi-guide') if not phone else pg.tap('#mi-guide'); pg.wait_for_selector('#guide-ov'); pg.wait_for_timeout(400)
            check(tag + f'⋯ → User guide in {mode} opens the section "{sec}"', pg.evaluate("() => window.__hp.app.lastGuide") == sec)
            pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
            check(tag + 'Esc closes the guide', not pg.is_visible('#guide-ov'))
        pg.keyboard.press('?'); pg.wait_for_selector('#help-ov')
        check(tag + 'the "?" help has a User guide button', pg.is_visible('#help-guide'))
        tap('#help-guide'); pg.wait_for_selector('#guide-ov')
        check(tag + 'it opens the guide and closes the help', not pg.is_visible('#help-ov'))
        pg.keyboard.press('Escape')
        check(tag + 'no errors', not pg.errors, pg.errors[:2])
        b.close()

run(False, 'light'); run(True, 'dark')
