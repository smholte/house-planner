"""Task 0056 – gap tests, Fit-out: the task board, the budget and the quantities' buttons that no test pressed.
Task board: All phases, a box's date, Phases and steps (add a Step, Remove step, Remove phase, Back to the work
schedule); budget: an item's note and room; quantities: Default rates (PC light + phone dark).

    python3 tests/test_cover_fitout_board.py
"""
from coverlib import *

PH = "() => window.__hp.tasksOf(window.__hp.app.project).phases.map(x => [x.name, x.steps.length])"


def overview(pg, phone):
    "the details with nothing picked: the Fit-out buttons (Quantities, Budget, Task board …)"
    pg.evaluate("() => window.__hp.app.select(null)"); pg.wait_for_timeout(400); show_details(pg, phone)
    pg.wait_for_selector('.fitout-sec')


def board(p, phone, theme):
    tag = 'phone dark' if phone else 'PC light'
    b, pg = open_app(p, phone=phone, theme=theme)
    open_example(pg)
    mode(pg, 'build')
    overview(pg, phone)
    press(pg, phone, '#btn-tasks'); pg.wait_for_selector('.tb-table')
    default = pg.evaluate(PH)
    check(f'{tag}: the work schedule has its five phases', len(default) == 5, default)
    # covers: btn:All phases
    if phone:
        pg.select_option('#tb-phase-pick', 'all')
    else:
        press(pg, phone, '.tb-phases button:has-text("All phases")')
    pg.wait_for_timeout(400)
    check(f'{tag}: All phases: a column per phase', pg.locator('.tb-table thead .tb-step').count() == 5)
    # a box's date (the details of one box)
    if phone: pg.select_option('#tb-phase-pick', index=1)
    else: press(pg, phone, '.tb-phases button >> nth=1')
    pg.wait_for_timeout(300)
    press(pg, phone, '#tb-mode button[data-k="details"]'); pg.wait_for_timeout(300)
    rid = room_id(pg, 'Keuken')
    press(pg, phone, f'.tb-box[data-cell="{rid}|ph1s1"]'); pg.wait_for_selector('#tc-date')
    # covers: #tc-date
    pg.fill('#tc-date', '2026-12-01'); dlg_btn(pg, phone, 'Save'); pg.wait_for_timeout(400)
    cell = pg.evaluate("(k) => window.__hp.tasksOf(window.__hp.app.project).cells[k]", f'{rid}|ph1s1')
    check(f'{tag}: the box keeps its date', cell and cell.get('date') == '2026-12-01', cell)
    # Phases and steps
    press(pg, phone, '#tb-edit'); pg.wait_for_selector('.tp-body')
    steps0 = pg.locator('.tp-row.step input').count()
    # covers: btn:Step
    press(pg, phone, '.tp-add-step >> nth=0'); pg.wait_for_timeout(300)
    check(f'{tag}: Step adds a step to the phase', pg.locator('.tp-row.step input').count() == steps0 + 1)
    # covers: btn:Remove step
    press(pg, phone, '.tp-body button[aria-label="Remove step"] >> nth=0'); pg.wait_for_timeout(300)
    check(f'{tag}: Remove step takes one away', pg.locator('.tp-row.step input').count() == steps0)
    # covers: btn:Remove phase
    press(pg, phone, '.tp-body button[aria-label="Remove phase"] >> nth=0'); pg.wait_for_timeout(300)
    check(f'{tag}: Remove phase takes the first phase away', pg.locator('.tp-phase').count() == 4)
    # covers: btn:Back to the work schedule
    press(pg, phone, '.tp-body button:has-text("Back to the work schedule")'); pg.wait_for_timeout(300)
    check(f'{tag}: Back to the work schedule brings the five phases back', pg.locator('.tp-phase').count() == 5)
    press(pg, phone, '.tp-add-step >> nth=0'); pg.wait_for_timeout(200)
    press(pg, phone, '.tp-body button[aria-label="Remove phase"] >> nth=4'); pg.wait_for_timeout(200)
    dlg_btn(pg, phone, 'Save'); pg.wait_for_timeout(500)
    ph = pg.evaluate(PH)
    check(f'{tag}: Save keeps the edited phases (4, the first with one more step)', len(ph) == 4 and ph[0][1] == default[0][1] + 1, ph)
    press(pg, phone, '#tb-edit'); pg.wait_for_selector('.tp-body')
    press(pg, phone, '.tp-body button:has-text("Back to the work schedule")'); dlg_btn(pg, phone, 'Save'); pg.wait_for_timeout(500)
    check(f'{tag}: the work schedule is back as it was', pg.evaluate(PH) == default, pg.evaluate(PH))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    if n_dialogs(pg): pg.keyboard.press('Escape'); pg.wait_for_timeout(400)

    # the budget: an item's note and its room
    overview(pg, phone)
    press(pg, phone, '#btn-budget'); pg.wait_for_selector('#bud-add')
    press(pg, phone, '#bud-add'); pg.wait_for_selector('#bi-name')
    pg.fill('#bi-name', 'Paint sprayer'); pg.fill('#bi-price', '149')
    pg.select_option('#bi-room', index=1)
    # covers: #bi-note
    pg.fill('#bi-note', 'Graco, the red one; delivery on Friday')
    dlg_btn(pg, phone, 'Save')
    pg.wait_for_function("() => ((window.__hp.app.project.budget || {}).items || []).some(i => i.name === 'Paint sprayer')", timeout=30000)
    it = pg.evaluate("() => (window.__hp.app.project.budget.items || []).filter(i => i.name === 'Paint sprayer')")
    check(f'{tag}: the budget item keeps its note and its room', len(it) == 1 and it[0]['note'].startswith('Graco') and it[0].get('room'), it)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    if n_dialogs(pg): pg.keyboard.press('Escape'); pg.wait_for_timeout(400)

    # the quantities: Default rates
    overview(pg, phone)
    press(pg, phone, '#btn-qty'); pg.wait_for_selector('.qty-tabs')
    press(pg, phone, '.qty-tabs button[data-k="rates"]'); pg.wait_for_selector('#q-all-vlies')
    pg.fill('#q-vliesRoll', '12'); pg.keyboard.press('Tab'); pg.wait_for_timeout(500)
    check(f'{tag}: a changed rate is kept with the house', (pg.evaluate("() => window.__hp.app.project.qty") or {}).get('vliesRoll') == 12)
    # covers: btn:Default rates
    press(pg, phone, '#sheet-root button:has-text("Default rates")'); pg.wait_for_timeout(500)
    check(f'{tag}: Default rates puts the rates back', pg.evaluate("() => window.__hp.app.project.qty") in (None, {}) or 'vliesRoll' not in pg.evaluate("() => window.__hp.app.project.qty"), pg.evaluate("() => window.__hp.app.project.qty"))
    check(f'{tag}: no page errors', not pg.errors, pg.errors[:3])
    b.close()


runs(board)
sys.exit(summary())
