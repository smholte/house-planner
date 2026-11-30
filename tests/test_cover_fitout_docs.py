"""Task 0056 – gap tests, Fit-out: the documents' buttons that no test pressed. Add a PDF or picture, the viewer's
zoom and close buttons, ⋯ → This page belongs to a storey…, Use this page as a storey's drawing…, Delete document,
and the storey details' All documents button (PC light + phone dark).

    python3 tests/test_cover_fitout_docs.py
"""
import tempfile
from coverlib import *

DOCS = "() => window.__hp.app.project.docs.map(d => ({ id: d.id, name: d.name, type: d.type, pages: d.pages, storeys: d.storeys }))"
tmp = tempfile.mkdtemp()
PIC = photo_file(os.path.join(tmp, 'quote.jpg'))


def open_menu_entry(pg, phone, sel):
    press(pg, phone, '#btn-menu'); pg.wait_for_selector('body > .menu .mi')
    press(pg, phone, sel); pg.wait_for_timeout(600)


def docs(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    mode(pg, 'build')
    n0 = len(pg.evaluate(DOCS))
    check(f'{tag}: the example has a document to look at', n0 >= 1, n0)
    open_menu_entry(pg, phone, '#mi-docs')
    pg.wait_for_selector('#docs-add')
    # covers: #docs-add
    with pg.expect_file_chooser() as fc:
        press(pg, phone, '#docs-add')
    fc.value.set_files(PIC)
    pg.wait_for_function(f"() => window.__hp.app.project.docs.length === {n0 + 1}", timeout=60000)
    d = pg.evaluate(DOCS)[-1]
    check(f'{tag}: Add a PDF or picture keeps the picture as a document', d['name'] == 'quote' and d['type'] == 'image', d)
    pg.wait_for_selector(f'.doc-card[data-doc="{d["id"]}"]')
    # the viewer: zoom, close
    press(pg, phone, f'.doc-card[data-doc="{d["id"]}"]'); pg.wait_for_selector('.docview #dv-zoom')
    pg.wait_for_function("() => document.querySelector('#dv-zoom').textContent === '100%'", timeout=30000)
    z0 = pg.inner_text('#dv-zoom')
    press(pg, phone, '#dv-in'); pg.wait_for_timeout(300)
    z1 = pg.inner_text('#dv-zoom')
    # covers: #dv-zoom
    press(pg, phone, '#dv-zoom'); pg.wait_for_timeout(300)
    z2 = pg.inner_text('#dv-zoom')
    check(f'{tag}: zoom in goes to 140 %, the zoom button fits the page again', (z0, z1, z2) == ('100%', '140%', '100%'), (z0, z1, z2))
    # covers: #dv-close
    press(pg, phone, '#dv-close'); pg.wait_for_function("() => !document.querySelector('.docview')", timeout=20000)
    pg.wait_for_selector('#docs-grid')
    check(f'{tag}: the viewer\'s Close goes back to the list of documents', pg.locator('.doc-card').count() == n0 + 1)
    # ⋯ in the viewer: the storey of a page, the page as a drawing, delete
    press(pg, phone, f'.doc-card[data-doc="{d["id"]}"]'); pg.wait_for_selector('#dv-more')
    storey = pg.evaluate("() => window.__hp.app.project.storeys[0].id")
    # covers: menu:This page belongs to a storey…
    press(pg, phone, '#dv-more'); pg.wait_for_selector('body > .menu .mi')
    press(pg, phone, 'body > .menu .mi:has-text("This page belongs to a storey")'); pg.wait_for_selector('#f-doc-storey')
    pg.select_option('#f-doc-storey', storey); dlg_btn(pg, phone, 'Save'); wait_dialogs(pg, 0)
    got = pg.evaluate(DOCS)[-1]['storeys']
    check(f'{tag}: the page now belongs to the first storey', got == {storey: [1]}, got)
    # covers: menu:Use this page as a storey’s drawing…
    press(pg, phone, '#dv-more'); pg.wait_for_selector('body > .menu .mi')
    press(pg, phone, 'body > .menu .mi:has-text("Use this page as a storey")'); pg.wait_for_selector('#f-doc-draw-storey')
    check(f'{tag}: … the drawing\'s storey is the one the page belongs to', pg.input_value('#f-doc-draw-storey') == storey)
    dlg_btn(pg, phone, 'Use it')
    pg.wait_for_function("(s) => !!window.__hp.app.project.underlays[s]", arg=storey, timeout=60000)
    check(f'{tag}: the page is the storey\'s drawing, the viewer is gone', pg.evaluate("(s) => !!window.__hp.app.project.underlays[s].assetId", storey) and pg.locator('.docview').count() == 0)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(500)       # the scale tool that follows
    # the storey's details: All documents
    pg.evaluate("(s) => window.__hp.app.select({ type: 'storey', id: s })", storey); pg.wait_for_timeout(500); show_details(pg, phone)
    pg.wait_for_selector('#storey-docs')
    # covers: btn:All documents
    press(pg, phone, '#storey-docs button:has-text("All documents")'); pg.wait_for_selector('#docs-grid')
    check(f'{tag}: All documents opens the list', pg.locator('.doc-card').count() == n0 + 1)
    # delete the picture again
    press(pg, phone, f'.doc-card[data-doc="{d["id"]}"]'); pg.wait_for_selector('#dv-more')
    # covers: menu:Delete document
    press(pg, phone, '#dv-more'); pg.wait_for_selector('body > .menu .mi')
    press(pg, phone, 'body > .menu .mi:has-text("Delete document")'); pg.wait_for_timeout(400)
    dlg_btn(pg, phone, 'Delete'); pg.wait_for_function("() => !document.querySelector('.docview')", timeout=20000)
    check(f'{tag}: Delete document takes it out of the house', len(pg.evaluate(DOCS)) == n0, pg.evaluate(DOCS))
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


runs(docs)
sys.exit(summary())
