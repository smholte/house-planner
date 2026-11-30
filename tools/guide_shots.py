"""The pictures of the user guide (task 0050): taken from the built public app on the made-up example house, small.

    python3 build.py --no-house && python3 tools/guide_shots.py        (writes docs/img/*.jpg, ~800 px wide, cropped)

Only the made-up house is ever opened here. Phone = 390 px wide, PC = 1280 px.
"""
import os, sys, io
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests'))
from common import *
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'img')
os.makedirs(OUT, exist_ok=True)

def save(pg, name, clip=None, width=520):
    png = pg.screenshot(clip=clip) if clip else pg.screenshot()
    im = Image.open(io.BytesIO(png)).convert('RGB')
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(os.path.join(OUT, name + '.jpg'), quality=50, optimize=True)
    print('shot', name, im.size)

def settle(pg, ms=900):
    pg.wait_for_timeout(ms)

with sync_playwright() as p:
    # ── phone, dark ──
    b, pg = open_app(p, phone=True, theme='dark')
    pg.evaluate("() => window.__hp.Settings.set('introDismissed', false)")
    pg.evaluate("() => window.__hp.app.showHome()"); settle(pg)
    save(pg, 'start-phone', width=390)
    pg.tap('#btn-example'); pg.wait_for_function("() => window.__hp.app.project", timeout=90000); settle(pg, 2500)
    save(pg, 'plan-phone', width=390)
    pg.tap('#btn-menu'); settle(pg, 500); save(pg, 'menu-phone', width=390)
    pg.keyboard.press('Escape'); settle(pg, 300)
    pg.tap('#btn-version'); settle(pg, 500); save(pg, 'versions-phone', width=390)
    pg.keyboard.press('Escape'); settle(pg, 300)
    pg.tap('button[data-mode="furnish"]'); settle(pg, 1200); save(pg, 'furnish-phone', width=390)
    pg.tap('button[data-mode="build"]'); settle(pg, 800)
    pg.keyboard.press('?'); settle(pg, 600); save(pg, 'help-phone', width=390)
    pg.keyboard.press('Escape'); settle(pg, 300)
    b.close()
    # ── PC, light ──
    b, pg = open_app(p, phone=False, theme='light')
    pg.evaluate("() => window.__hp.app.showHome()"); settle(pg)
    pg.click('#btn-example'); pg.wait_for_function("() => window.__hp.app.project", timeout=90000); settle(pg, 2500)
    save(pg, 'plan-pc', width=600)
    pg.click('button[data-tool="wall"]'); settle(pg, 400)
    save(pg, 'tools-pc', clip={'x': 0, 'y': 0, 'width': 640, 'height': 420}, width=520)
    pg.click('button[data-tool="select"]'); settle(pg, 300)
    pg.click('#display-toggle [data-mode="diff"]'); settle(pg, 900); save(pg, 'changes-pc', width=600)
    pg.click('#display-toggle [data-mode="plan"]'); settle(pg, 500)
    pg.click('button[data-dim="3d"]'); pg.evaluate(STILL); settle(pg, 1500); save(pg, '3d-pc', width=600)
    pg.click('#btn-viewopts'); settle(pg, 600); save(pg, 'viewopts-pc', width=600)
    pg.keyboard.press('Escape'); settle(pg, 300)
    pg.click('button[data-dim="2d"]'); settle(pg, 800)
    pg.click('button[data-mode="furnish"]'); settle(pg, 1500); save(pg, 'furnish-pc', width=600)
    b.close()
