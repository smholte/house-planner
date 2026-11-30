"""Task 0056 – gap tests, Fit-out: the notes' buttons that no test pressed. Delete note, Open again, Remove photo,
All notes, Walk through the house, the views menu (Save a picture of this view, Rename or delete…) and Send notes
back in a viewer copy – each pressed and its effect checked (PC light + phone dark).

    python3 tests/test_cover_fitout_notes.py
"""
import tempfile
from coverlib import *

NOTES = "() => window.__hp.app.project.notes.map(n => ({id: n.id, status: n.status, text: n.text, photos: n.photos.length}))"
tmp = tempfile.mkdtemp()
PHOTO = photo_file(os.path.join(tmp, 'note.jpg'))


def notes(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    mode(pg, 'view')
    # a note on the kitchen, with a photo
    pg.evaluate("(n) => { const a = window.__hp.app; a.addRoomNote(a.shownVersion().plan.rooms.find(r => r.name === n && r.storey === a.view.storeyId)); }", 'Keuken')
    pg.wait_for_selector('#f-note-text'); show_details(pg, phone)
    pg.fill('#f-note-text', 'Hood: where does it exhaust?'); pg.wait_for_timeout(300)
    with pg.expect_file_chooser() as fc:
        press(pg, phone, '.inspector button:has-text("Add photo")')
    fc.value.set_files(PHOTO)
    pg.wait_for_function("() => window.__hp.app.project.notes[0].photos.length === 1", timeout=30000)
    pg.wait_for_selector('.photo-th .ph-del')
    # covers: Remove photo
    press(pg, phone, '.photo-th .ph-del'); pg.wait_for_timeout(500)
    check(f'{tag}: Remove photo takes the photo off the note', pg.evaluate(NOTES)[0]['photos'] == 0, pg.evaluate(NOTES))
    # covers: Open again
    press(pg, phone, '.inspector button:has-text("Mark as done")'); pg.wait_for_timeout(400)
    check(f'{tag}: Mark as done', pg.evaluate(NOTES)[0]['status'] == 'done')
    press(pg, phone, '.inspector button:has-text("Open again")'); pg.wait_for_timeout(400)
    check(f'{tag}: Open again puts it back to open', pg.evaluate(NOTES)[0]['status'] == 'open')
    # covers: Delete note
    press(pg, phone, '.inspector button:has-text("Delete note")'); pg.wait_for_timeout(500)
    check(f'{tag}: Delete note removes it', pg.evaluate(NOTES) == [], pg.evaluate(NOTES))
    check(f'{tag}: … and the toast offers Undo', pg.locator('.toast button:has-text("Undo")').count() >= 1)
    pg.evaluate("() => window.__hp.app.undo()"); pg.wait_for_timeout(500)
    check(f'{tag}: Undo brings the note back', len(pg.evaluate(NOTES)) == 1)
    # the overview of View: All notes, Walk through the house
    pg.evaluate("() => window.__hp.app.select(null)"); pg.wait_for_timeout(400); show_details(pg, phone)
    # covers: All notes
    press(pg, phone, '.inspector button:has-text("All notes")'); pg.wait_for_selector('.notes-body')
    check(f'{tag}: All notes lists the open note', pg.locator('.note-list .note-row').count() == 1)
    dlg_btn(pg, phone, 'Done'); wait_dialogs(pg, 0)
    # covers: Walk through the house
    press(pg, phone, '.inspector button:has-text("Walk through the house")')
    pg.wait_for_function("() => !!window.__hp.app.walking", timeout=60000)
    check(f'{tag}: Walk through the house starts the walk', pg.evaluate("() => !!window.__hp.app.walking"))
    pg.evaluate("() => window.__hp.app.stopWalk(true)"); pg.wait_for_timeout(800)
    check(f'{tag}: … and it stops again', not pg.evaluate("() => !!window.__hp.app.walking"))
    # the views menu
    def views_menu():
        press(pg, phone, '#toolrail button[data-tool="views"]'); pg.wait_for_selector('body > .menu .mi')
    views_menu()
    press(pg, phone, 'body > .menu .mi:has-text("Save this view")'); pg.wait_for_selector('#dlg-input')
    pg.fill('#dlg-input', 'Kitchen corner'); dlg_btn(pg, phone, 'Save'); wait_dialogs(pg, 0)
    check(f'{tag}: a view is saved', len(pg.evaluate("() => window.__hp.app.project.viewpoints")) == 1)
    views_menu()
    # covers: menu:Save a picture of this view
    with pg.expect_download(timeout=90000) as dl:
        press(pg, phone, 'body > .menu .mi:has-text("Save a picture of this view")')
    name = dl.value.suggested_filename
    data = open(dl.value.path(), 'rb').read(8)
    check(f'{tag}: Save a picture of this view downloads a PNG', name.endswith('.png') and data[:4] == b'\x89PNG', name)
    pg.wait_for_timeout(500)
    views_menu()
    # covers: menu:Rename or delete…
    press(pg, phone, 'body > .menu .mi:has-text("Rename or delete")'); pg.wait_for_selector('.vp-row')
    check(f'{tag}: Rename or delete… opens the saved views', pg.locator('.vp-row input').first.input_value() == 'Kitchen corner')
    dlg_btn(pg, phone, 'Done'); wait_dialogs(pg, 0)
    # the viewer copy: Send notes back
    pg.evaluate("() => { const a = window.__hp.app; a.project.notes.forEach(n => { n.mine = true; }); a.project.viewer = { from: 'Alex', title: 'Test', exported: Date.now() }; a.renderInspector(); }")
    pg.wait_for_selector('#btn-notes-back'); show_details(pg, phone)
    # covers: #btn-notes-back
    press(pg, phone, '#btn-notes-back'); pg.wait_for_selector('#sn-name')
    check(f'{tag}: Send notes back asks for the name', pg.locator('#sn-name').count() == 1)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


runs(notes)
sys.exit(summary())
