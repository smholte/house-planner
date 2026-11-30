"""ambientCG pictures in the public library (task 0066), without a browser.
The import makes 1024 / 2048 pictures next to an old set's small ones (the small ones untouched – phones change nothing), brings a
new set in whole (not in the single file), leaves out a set whose 2K picture is another look, and the list and the library agree.
Then the real library: every set CC0 with its source, and (once the fetch has run) the sharper sets."""
import io, json, os, shutil, sys, tempfile
from common import *

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import importlib.util
def load(name, f):
    s = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'tools', f)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
AC, BL = load('ambientcg', 'ambientcg.py'), load('build_library', 'build-library.py')
from PIL import Image

def pic(mode, base, w=2048, h=2048):
    "a made-up picture: one colour with a slight horizontal ramp"
    row = Image.new(mode, (w, 1))
    row.putdata([tuple(int(255 * min(1, c + 0.1 * x / w)) for c in base) if mode == 'RGB' else int(255 * min(1, base[0] + 0.1 * x / w)) for x in range(w)])
    return row.resize((w, h), Image.NEAREST)

def put(folder, aid, col, rough=0.5):
    os.makedirs(folder, exist_ok=True)
    pic('RGB', col).save(os.path.join(folder, f'{aid}_2K-JPG_Color.jpg'))
    pic('RGB', (0.5, 0.5, 1.0)).save(os.path.join(folder, f'{aid}_2K-JPG_NormalGL.jpg'))
    pic('L', (rough,)).save(os.path.join(folder, f'{aid}_2K-JPG_Roughness.jpg'))

tmp = tempfile.mkdtemp()
lib, work = os.path.join(tmp, 'lib'), os.path.join(tmp, 'work')
os.makedirs(lib)
def small(aid, col):
    man = BL.load(lib)
    def f(k, im, q):
        b = io.BytesIO(); im.save(b, 'JPEG', quality=q); return dict(px=im.size[0], **BL.put(lib, 'tex', f'{aid}.{k}.{im.size[0]}', 'jpg', b.getvalue()))
    man['items'].append({'id': aid, 'kind': 'tex', 'licence': 'CC0', 'source': 'ambientCG (ambientcg.com)', 'base': True, 'meta': {'size': 1.0, 'avg': col, 'roughAvg': 0.5},
                         'maps': {'color': [f('color', pic('RGB', col, 512, 512), 82)], 'normal': [f('normal', pic('RGB', (0.5, 0.5, 1.0), 512, 512), 88)],
                                  'rough': [f('rough', pic('L', (0.5,), 256, 256), 80)]}, 'gpu': {}})
    BL.save(man, lib)
small('Same001', (0.3, 0.5, 0.2)); small('Other001', (0.3, 0.5, 0.2))
put(os.path.join(work, 'Same001'), 'Same001', (0.3, 0.5, 0.2))
put(os.path.join(work, 'Other001'), 'Other001', (0.8, 0.1, 0.1))         # another look
put(os.path.join(work, 'Brandnew001'), 'Brandnew001', (0.6, 0.6, 0.6))
json.dump({'existing': {'Same001': 'existing', 'Other001': 'existing'}, 'left': {'HouseBrick': 'made by brickkit'},
           'new': {'Brandnew001': {'role': 'gravel', 'why': 'outside: gravel', 'size': 1.0, 'size_from': 'test', 'tags': [], 'name': 'Brandnew 001'}}}, open(os.path.join(work, 'chosen.json'), 'w'))
listing = os.path.join(tmp, 'ambientcg.json')
before = {k: [v['f'] for v in vs] for k, vs in BL.load(lib)['items'][0]['maps'].items()}
AC.do_import(work, lib, listing)
man = BL.load(lib); items = {it['id']: it for it in man['items']}
px = lambda a, k: [v['px'] for v in items[a]['maps'][k]]
check('an old set gets 1024 and 2048 colour / relief, 256 and 1024 gloss next to its small pictures', px('Same001', 'color') == [512, 1024, 2048] and px('Same001', 'normal') == [512, 1024, 2048] and px('Same001', 'rough') == [256, 1024], items['Same001']['maps'])
check('… its small pictures are the same files as before (phones change nothing)', all(items['Same001']['maps'][k][0]['f'] == before[k][0] for k in before))
check('a set whose 2K picture has another colour is left out, with the reason, and not changed', px('Other001', 'color') == [512] and 'Other001' in json.load(open(listing))['left_out'])
check('a new set comes in whole: 512 / 1024 / 2048, CC0, its source, not in the single file (base false), its size and colour',
      px('Brandnew001', 'color') == [512, 1024, 2048] and px('Brandnew001', 'rough') == [256, 1024] and items['Brandnew001']['licence'] == 'CC0'
      and not items['Brandnew001']['base'] and 'ambientcg.com/a/Brandnew001' in items['Brandnew001']['source'] and items['Brandnew001']['meta']['size'] == 1.0 and len(items['Brandnew001']['meta']['avg']) == 3, items['Brandnew001'])
check('the library is whole (every file listed, hashes right)', BL.check(lib) == [], BL.check(lib)[:3])
check('the list and the library agree', AC.check(lib, listing) == [], AC.check(lib, listing))
bad = json.load(open(listing)); bad['new']['Ghost001'] = {}
json.dump(bad, open(listing, 'w'))
check('a set the list names but the library lacks is found', any('Ghost001' in x for x in AC.check(lib, listing)))
check('a 2K colour picture is 2048 wide and a size was made smaller from it', Image.open(os.path.join(lib, items['Same001']['maps']['color'][2]['f'])).size == (2048, 2048) and Image.open(os.path.join(lib, items['Same001']['maps']['color'][1]['f'])).size == (1024, 1024))
shutil.rmtree(tmp)

# the real library
real = BL.load()
tex = [it for it in real['items'] if it['kind'] == 'tex']
check('the real library: every picture set CC0 with its source', all(it['licence'] == 'CC0' and it['source'].startswith('ambientCG') for it in tex))
check('the real list and library agree (tools/ambientcg.py --check)', AC.check() == [], AC.check()[:3])
if os.path.exists(AC.LIST):
    L = json.load(open(AC.LIST))
    check('the existing sets have 1K and 2K colour pictures – or the list says why not', all({1024, 2048} <= {v['px'] for v in next(it for it in tex if it['id'] == k)['maps']['color']} for k in L['existing'])
          and len(L['existing']) + len([k for k in L['left_out'] if not k.startswith('new:')]) >= 24, (len(L['existing']), list(L['left_out'])[:6]))
    check('the new sets: each with source, licence, a size in metres, three picture sizes', len(L['new']) >= 6 and all(it['meta']['size'] and [v['px'] for v in it['maps']['color']] == [512, 1024, 2048] for it in tex if it['id'] in L['new']), list(L['new']))
sys.exit(summary())
