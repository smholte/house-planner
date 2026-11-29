#!/usr/bin/env python3
"""Free material picture sets from ambientCG (CC0) at 1K and 2K, and new materials (task 0066).

    python3 tools/ambientcg.py fetch  <work dir>    GitHub only (the chat machines cannot reach ambientcg.com): the 2K zip of every set
                                                     the library has + of the new ones (found by the searches in NEW) into <work dir>
    python3 tools/ambientcg.py import <work dir>    <work dir>'s pictures into build/library: the existing sets get a 1024 and a 2048
                                                     picture (colour, relief) and a 512 / 1024 gloss next to their small ones – the
                                                     small ones stay as they are, so phones change nothing –; the new sets come in whole
                                                     (512 / 1024 / 2048, not in the single file: loaded when used); build/ambientcg.json
                                                     = what was taken, what was left out and why
    python3 tools/ambientcg.py --check               the list and the library agree (the precheck's check)

Made once by .github/workflows/ambientcg.yml (by hand) and committed: the app never calls ambientCG. ambientCG's pictures are
CC0 (docs.ambientcg.com/license). The same sets as before, only sharper: a set whose 2K picture, made small, does not have the
colour of the library's own small picture is left out with that reason (never a different material under the same name)."""
import io, json, os, re, sys, urllib.parse, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = os.path.join(ROOT, 'build', 'ambientcg.json')
API = 'https://ambientcg.com/api/v2/full_json'
UA = {'User-Agent': 'house-planner-library-build (offline house planning app; one-off fetch)'}
LEVELS = (512, 1024, 2048)                                # colour and relief; the gloss and metal at half
MAPS = {'color': '_Color.jpg', 'normal': '_NormalGL.jpg', 'rough': '_Roughness.jpg', 'metal': '_Metalness.jpg'}
QUALITY = {'color': 82, 'normal': 88, 'rough': 80, 'metal': 80}
SAME_LOOK = 0.04                                          # the 2K picture made small may differ from the library's 512 by this much (mean colour, 0 … 1)

# the new materials: (key, what it is for, size in m if ambientCG gives none, [(search words, id must start with), …]) – the first
# candidate that finds an unused set wins; its id, size and tags go into build/ambientcg.json. Outside sets are for 0068, inside for 0012.
NEW = [
    ('pavers-grey',   'outside: grey concrete pavers',            0.6, [('paving stones grey', 'PavingStones'), ('concrete paving', 'PavingStones'), ('pavement', 'Pavement')]),
    ('pavers-clay',   'outside: herringbone clay pavers',         0.6, [('herringbone', 'PavingStones'), ('clinker brick paving', 'PavingStones'), ('herringbone', 'Bricks')]),
    ('pavers-clay-2', 'outside: second clay paver',               0.6, [('paving stones brick', 'PavingStones'), ('brick pavement', 'PavingStones'), ('paving stones', 'PavingStones')]),
    ('cladding',      'outside: white wood / fibre-cement cladding', 1.0, [('cladding white', 'Cladding'), ('wood siding white', 'WoodSiding'), ('siding', 'WoodSiding'), ('planks white', 'Planks')]),
    ('gravel',        'outside: gravel (grind)',                  1.0, [('gravel', 'Gravel'), ('pebbles', 'Gravel'), ('ground gravel', 'Ground')]),
    ('kerb',          'outside: kerbs',                           1.0, [('curb', 'Concrete'), ('kerb stone', 'PavingStones'), ('concrete', 'Concrete')]),
    ('hedge',         'outside: hedge leaves',                    1.0, [('hedge', ('Leaf', 'Foliage', 'Hedge', 'Ivy', 'Plant')), ('leaves', ('Leaf', 'Foliage', 'Leaves')), ('bush', ('Foliage', 'Leaf')), ('ivy', ('Ivy', 'Leaf'))]),
    ('solar-glass',   'outside: solar panel glass',               1.0, [('solar panel', 'SolarPanel'), ('solar', 'Solar')]),
    ('solar-frame',   'outside: solar panel frame (aluminium)',   0.5, [('brushed aluminium', 'Metal'), ('aluminium', 'Metal'), ('brushed metal', 'Metal'), ('steel', 'Metal')]),
    ('roof-gravel',   'outside: roof gravel',                     1.0, [('roof gravel', 'Gravel'), ('fine gravel', 'Gravel'), ('gravel', 'Gravel'), ('pebbles', ('Gravel', 'Ground', 'Rock'))]),
    ('lacquer',       'inside: kitchen front lacquer',            1.0, [('lacquered wood', 'PaintedWood'), ('painted plaster', 'PaintedPlaster'), ('plastic', 'Plastic')]),
    ('worktop-stone', 'inside: worktop stone',                    1.2, [('granite', 'Granite'), ('terrazzo', 'Terrazzo'), ('marble dark', 'Marble')]),
    ('tiles-small',   'inside: bathroom tiles, small',            1.0, [('tiles small mosaic', 'Tiles'), ('mosaic', 'Tiles')]),
    ('tiles-large',   'inside: bathroom tiles, large',            1.2, [('tiles large format', 'Tiles'), ('tiles white', 'Tiles'), ('tiles', 'Tiles')]),
    ('oak-floor',     'inside: oak floor',                        1.8, [('oak floor', 'WoodFloor'), ('parquet', 'WoodFloor'), ('wood floor', 'WoodFloor')]),
]
# set ids the library has that are made from something else (the house brick is laid by tools/brickkit.py from Bricks092's bricks)
NOT_FETCHED = {'HouseBrick': 'made by tools/brickkit.py from Bricks092 (already 1024 px, laid at its own size)'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read()


def api(**q):
    return json.loads(get(API + '?' + urllib.parse.urlencode(q)))


def size_m(asset):
    """the set's real size in metres from ambientCG's own dimensions (cm), when it gives them"""
    x, y = asset.get('dimensionX'), asset.get('dimensionY')
    if not x or not y:
        return None
    x, y = round(x / 100, 3), round(y / 100, 3)
    return x if abs(x - y) < 1e-6 else [x, y]


def find_new(taken):
    """{key: asset dict from the API or None} – the first unused candidate of each new material"""
    out = {}
    for key, why, dflt, cands in NEW:
        out[key] = None
        for q, prefix in cands:
            try:
                res = api(type='Material', q=q, sort='Popular', limit=40, include='tagData,dimensionsData')
            except Exception as e:
                print(f'  search "{q}" failed: {e}')
                continue
            for a in res.get('foundAssets', []):
                aid = a.get('assetId')
                if aid and aid.startswith(prefix) and aid not in taken:
                    out[key] = a
                    taken.add(aid)
                    break
            if out[key]:
                break
        print(f"  {key}: {out[key] and out[key]['assetId']}")
    return out


def download(aid, work):
    d = os.path.join(work, aid)
    if os.path.isdir(d) and os.listdir(d):
        return True
    z = zipfile.ZipFile(io.BytesIO(get(f'https://ambientcg.com/get?file={aid}_2K-JPG.zip')))
    os.makedirs(d, exist_ok=True)
    for n in z.namelist():
        if any(n.endswith(s) for s in MAPS.values()):
            open(os.path.join(d, os.path.basename(n)), 'wb').write(z.read(n))
    return True


def fetch(work):
    os.makedirs(work, exist_ok=True)
    lib = json.load(open(os.path.join(ROOT, 'build', 'library', 'library.json')))
    have = [it['id'] for it in lib['items'] if it['kind'] == 'tex']
    left, got, new = {}, {}, {}
    for aid in have:
        if aid in NOT_FETCHED:
            left[aid] = NOT_FETCHED[aid]
            continue
        try:
            download(aid, work)
            got[aid] = 'existing'
            print(f'  {aid}: 2K')
        except Exception as e:
            left[aid] = f'could not be fetched at 2K ({e})'
    found = find_new(set(have))
    for key, why, dflt, cands in NEW:
        a = found[key]
        if not a:
            left['new:' + key] = f'{why}: nothing found at ambientCG for ' + ', '.join(q for q, _ in cands)
            continue
        aid = a['assetId']
        try:
            download(aid, work)
        except Exception as e:
            left['new:' + key] = f'{aid}: could not be fetched at 2K ({e})'
            continue
        new[aid] = {'role': key, 'why': why, 'size': size_m(a) or dflt, 'size_from': 'ambientCG dimensions' if size_m(a) else 'guess (ambientCG gives none)',
                    'tags': a.get('tags', []), 'name': a.get('displayName') or aid}
        print(f'  {aid}: new ({key})')
    json.dump({'existing': got, 'new': new, 'left': left}, open(os.path.join(work, 'chosen.json'), 'w'), indent=1)
    print(f'{len(got)} existing sets, {len(new)} new, {len(left)} left out')


def jpeg(im, q):
    b = io.BytesIO()
    im.save(b, 'JPEG', quality=q, optimize=True, progressive=True)
    return b.getvalue()


def levels(folder, aid, base_px=None, base_rough=None):
    """{map: {px: jpeg bytes}} from the 2K pictures: colour and relief at 512 / 1024 / 2048 (an old set keeps its own small
    picture – only the larger ones are made), gloss and metal at 256 and 1024"""
    from PIL import Image
    out = {}
    for k, suf in MAPS.items():
        f = next((os.path.join(folder, n) for n in os.listdir(folder) if n.endswith(suf)), None)
        if not f:
            continue
        im = Image.open(f).convert('L' if k in ('rough', 'metal') else 'RGB')
        W, H = im.size
        # (gloss and metal: the small one and a 1024 for the 2K level only – the picture of a level is the largest up to its size,
        # so a 512 gloss would change what phones get)
        for px in (LEVELS if k in ('color', 'normal') else (512, 2048)):
            w = px if k in ('color', 'normal') else px // 2
            h = round(w * H / W)
            out.setdefault(k, {})[w] = jpeg(im if (w, h) == (W, H) else im.resize((w, h), Image.LANCZOS), QUALITY[k])
    return out


def avg_colour(folder):
    import numpy as np
    from PIL import Image
    f = next(os.path.join(folder, n) for n in os.listdir(folder) if n.endswith(MAPS['color']))
    im = Image.open(f).convert('RGB')
    small = np.asarray(im.resize((256, round(256 * im.size[1] / im.size[0])), Image.BOX), dtype=float) / 255
    r = next((os.path.join(folder, n) for n in os.listdir(folder) if n.endswith(MAPS['rough'])), None)
    rough = float(np.asarray(Image.open(r).convert('L'), dtype=float).mean() / 255) if r else 0.5
    return [round(v, 3) for v in small.reshape(-1, 3).mean(0)], round(rough, 3)


def do_import(work, lib=None, listing=None):
    import importlib.util
    import numpy as np
    from PIL import Image
    spec = importlib.util.spec_from_file_location('build_library', os.path.join(ROOT, 'tools', 'build-library.py'))
    BL = importlib.util.module_from_spec(spec); spec.loader.exec_module(BL)
    lib = lib or BL.LIB
    listing_path = listing or LIST
    ch = json.load(open(os.path.join(work, 'chosen.json')))
    man = BL.load(lib)
    items = {it['id']: it for it in man['items']}
    left = dict(ch['left'])
    report = {'existing': {}, 'new': {}}
    for aid in ch['existing']:
        it = items[aid]
        folder = os.path.join(work, aid)
        mine = levels(folder, aid)
        # the same material? the 2K picture made small must have the colour of the library's own picture
        small = min(it['maps']['color'], key=lambda v: v['px'])
        a = np.asarray(Image.open(io.BytesIO(open(os.path.join(lib, small['f']), 'rb').read())).convert('RGB').resize((64, 64), Image.BOX), dtype=float).reshape(-1, 3).mean(0) / 255
        b = np.asarray(Image.open(io.BytesIO(mine['color'][512])).convert('RGB').resize((64, 64), Image.BOX), dtype=float).reshape(-1, 3).mean(0) / 255
        diff = float(np.abs(a - b).max())
        if diff > SAME_LOOK:
            left[aid] = f'the 2K picture differs from the library\'s ({diff:.3f} in mean colour) – not the same look, kept as it is'
            continue
        added = {}
        for k, lv in mine.items():
            if k not in it['maps']:
                continue
            have = {v['px'] for v in it['maps'][k]}
            base = min(have)
            for px, data in sorted(lv.items()):
                if px <= base or px in have:
                    continue
                it['maps'][k].append(dict(px=px, **BL.put(lib, 'tex', f'{aid}.{k}.{px}', 'jpg', data)))
                added.setdefault(k, []).append(px)
            it['maps'][k].sort(key=lambda v: v['px'])
        report['existing'][aid] = {'added': added, 'bytes': sum(v['b'] for k in added for v in it['maps'][k] if v['px'] in added[k]), 'colour_diff': round(diff, 4)}
    for aid, g in ch['new'].items():
        folder = os.path.join(work, aid)
        mine = levels(folder, aid)
        if 'color' not in mine or 'normal' not in mine or 'rough' not in mine:
            left['new:' + g['role']] = f'{aid}: a picture is missing in its zip'
            continue
        avg, rough = avg_colour(folder)
        maps = {k: [dict(px=px, **BL.put(lib, 'tex', f'{aid}.{k}.{px}', 'jpg', d)) for px, d in sorted(lv.items())] for k, lv in mine.items()}
        meta = {'size': g['size'], 'avg': avg, 'roughAvg': rough}
        if 'metal' in maps:
            meta['metal'] = True
        items[aid] = {'id': aid, 'kind': 'tex', 'licence': 'CC0', 'source': f'ambientCG (ambientcg.com/a/{aid})', 'base': False, 'meta': meta, 'maps': maps, 'gpu': {}}
        report['new'][aid] = {**g, 'bytes': sum(v['b'] for m in maps.values() for v in m)}
    man['source'] = 'ambientCG (CC0): ambientcg.com; skies and furniture models: Poly Haven (CC0): polyhaven.com'
    man['items'] = sorted(items.values(), key=lambda it: (it['kind'] != 'tex', it['kind'] != 'sky', it['id']))
    BL.save(man, lib)
    BL.prune(lib)
    json.dump({'source': 'ambientCG (ambientcg.com), CC0', 'levels': list(LEVELS), **report, 'left_out': dict(sorted(left.items()))},
              open(listing_path, 'w'), indent=1, ensure_ascii=False)
    mb = (sum(v['bytes'] for v in report['existing'].values()) + sum(v['bytes'] for v in report['new'].values())) / 1e6
    print(f"{len(report['existing'])} sets sharper, {len(report['new'])} new, {len(left)} left out, +{mb:.1f} MB → build/ambientcg.json")


def check(lib=None, listing=None):
    """the list names exactly the library's ambientCG sets that it says it took, each CC0"""
    if not os.path.exists(listing or LIST):
        return []
    L = json.load(open(listing or LIST))
    lib = json.load(open(os.path.join(lib or os.path.join(ROOT, 'build', 'library'), 'library.json')))
    tex = {it['id']: it for it in lib['items'] if it['kind'] == 'tex'}
    bad = [f'build/ambientcg.json: {k} is not in the library' for k in list(L['new']) + list(L['existing']) if k not in tex]
    bad += [f'library: {k} is a new ambientCG set but not in build/ambientcg.json' for k, v in tex.items() if not v.get('base') and k not in L['new']]
    bad += [f'library: {k}: licence {v.get("licence")!r} – ambientCG sets are CC0' for k, v in tex.items() if v.get('licence') != 'CC0']
    bad += [f'library: {k}: no 2048 picture although build/ambientcg.json says so' for k in L['existing'] if 2048 not in {x['px'] for x in tex.get(k, {}).get('maps', {}).get('color', [])}]
    return bad


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['fetch'] and len(a) == 2:
        fetch(a[1])
    elif a[:1] == ['import'] and len(a) == 2:
        do_import(a[1])
    elif a[:1] == ['--check']:
        p = check()
        print('\n'.join(p) or 'ambientCG list and library agree')
        sys.exit(1 if p else 0)
    else:
        print(__doc__)
