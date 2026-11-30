# House Planner – user guide

How to do things in House Planner, tap by tap. It works on a phone (tap) and on a PC (click) – "tap" below means both.
The pictures show the made-up example house. Your houses never leave your device unless you export a file.
The "?" button (or ⋯ → Help) puts numbers on the buttons that are on the screen; this guide says what to do with them.

## Start {#start}

![The projects page on a phone](img/start-phone.jpg)

**Open the example house.** On the projects page tap **Open example house** (also in ⋯ → Settings). It is a
made-up house to try everything on.

**New project.** Tap **New project**, give it a name and the number of storeys, tap the button that creates it. You get an empty plan.

**Import the builder's drawings.** Tap **Import house file** and pick the builder's IFC file or a PDF plan. The house appears with
the Original version: *the house as the builder delivers it*. A PDF is drawn over once, to trace.

**Import a house file** (a house exported from this app): ⋯ → **Import a house file…**. Several houses can sit side by side on
the projects page; **Move to trash** puts one away (it can be brought back from the trash).

**Install the app.** Tap **Install app** (when your browser offers it): House Planner then opens like an app and works offline.

**Hide the steps.** **Hide** hides the getting-started steps; **Show steps** or ⋯ → Settings → **Show the getting-started steps** brings them back.

<!-- covers: #btn-example, #btn-example-home, #btn-hide-intro, #btn-show-intro, #btn-import, #btn-new, #btn-install, #btn-trash, #set-example, #set-show-intro, #np-name, #np-storeys, #btn-back, #btn-project-name, #fbar-help -->

## The screen {#screen}

![The plan on a phone](img/plan-phone.jpg)

At the top: **All projects** (back to the list), the house name (tap to rename), the **Version**, the three modes
**Build**, **Furnish** and **View**, **Save point**, **Export**, **Search** and ⋯ (**More**). Under it: **Original**, **Planned**,
**Changes**, the storeys, **2D** / **3D**, **Side by side**, **Compare**, **View** and **Home view**.

![The PC screen](img/plan-pc.jpg)

- Tap something in the plan to see its **Details** (on the PC at the right, on a phone under **Details**).
- Move the plan: drag (on the PC: Space + drag). Zoom: pinch or scroll. **Home view** (F) brings the whole drawing back.
- **Undo** and **Redo** are at the bottom left; **History** shows every change of this session.
- **Full screen** hides the browser's bars. Press it again, or Esc, to leave.
- **Search** (Ctrl+K or /) finds a room, note, version or action by typing.

<!-- covers: #fbar-guide, #guide-close, #help-guide, #mi-guide, [data-mode=build], [data-mode=furnish], [data-mode=view], [data-mode=original], [data-mode=plan], [data-mode=diff], [data-dim=2d], [data-dim=3d], #btn-settings, menu:Search…, menu:Help: what each button does, menu:Make a save point, menu:Rename project, menu:Colour library…, menu:Task board…, menu:Go to home view, menu:Versions, #btn-fit, #btn-history, #btn-search, #btn-fullscreen, #btn-menu, #btn-savepoint, #btn-share, #btn-display, #btn-viewopts, #btn-compare, #btn-swipe, #search-q, #help-close, #help-feedback, #mi-feedback, #fb-text, #fb-pic -->

## Versions: the Original and your plans {#versions}

![The versions list](img/versions-phone.jpg)

The **Original** is the house as the builder delivers it. It is locked: you never change it by accident. Your own ideas
live in **planned versions**. You can have as many as you like, e.g. "Plan – study" and "Plan – open kitchen".

1. Tap **Version** at the top (or ⋯ → **Versions…**).
2. Tap **New version from "Plan – study"** (or ⋯ → **New version from this one**) to copy the one you are in.
3. Tap **Open** on a version to work in it. The one you are in says **OPEN**.
4. The ⋯ beside a version has **Rename**, **Copy into a new version**, **Compare with the open version** and **Move to trash**.

**Original / Planned / Changes.** The three buttons under the top bar choose what you look at. **Changes** shows what your plan
changes against the Original: new walls red, removed walls dashed, and a list in the details.

![Changes against the Original](img/changes-pc.jpg)

**Side by side** shows two versions next to each other; **Compare** puts the original and your plan on top of each other: drag the line across.
**Pick a version for this side** chooses which version a side shows.

**Save points.** **Save point** (Ctrl+S) keeps the house as it is now, to go back to. ⋯ → **Save points and autosaves…**
lists them. Undo goes back step by step; **Undo history** (Ctrl+H) goes back several steps at once.

<!-- covers: #btn-version, #btn-compare, #btn-swipe, #f-compare-base, #rn-compare, #rn-save, #sn-name -->

## Walls, doors, windows, rooms and stairs {#build}

Tap **Build**. The tools are in the bar on the left (on a phone at the bottom, swipe it for more):

![Tools](img/tools-pc.jpg)

| Tool | What to do |
| --- | --- |
| **Select** (V) | Tap a wall, room, door or piece to see and change its **Details**. |
| **Wall** (W) | Tap the start, then each corner. Enter or a double tap ends. **Start a new line** continues elsewhere. |
| **Door** (D), **Window** (N), Opening (O) | Tap a wall to put one in it. Change size and swing in the details; **Turn around** flips it. |
| **Room** (R) | Tap inside walls to make a room, or draw its outline. |
| **Stair** (T) | Draw a stair between two storeys. |
| **Hole in the floor** (H) | A stairwell or a void. |
| **Measure** (M) | Tap two points to measure, in 2D and in 3D. |

Select several things with **Several**; then **Duplicate**, **Delete** or move them together. **Split in two** cuts a wall in two.
**Measure** has two ways: **Two points** (tap two points; walls are measured at their finished face) and **Free space** (one tap between two faces gives the space across and along, e.g. for a cupboard). **Keep** saves the measures on the plan with the house, **Clear** removes the ones on screen, the **Kept** button removes the kept ones of this floor, and the close button goes back to Select.
A selected room asks for its name and its floor and wall finish in the details. **Storeys…** (⋯ → House) adds, renames and
orders the storeys. **Delete stair** takes a stair away again.

<!-- covers: #m2-two, #m2-free, #m2-keep, #m2-clear, #m2-unkeep, #m2-close, #btn-several, #ms-copy, #ms-paste, #ms-delete, #ms-mirror-x, #ms-mirror-y, #ms-lineup, #ms-height, #fe-copy, #fe-paste, #fe-mirror-x, #fe-mirror-y, #fe-spread-x, #fe-spread-y, #f-room-name, #f-room-qty, #f-zone, #f-st-hole, #void-all, #void-all-chip, #void-del-all, #f-ddoc, #f-ddoc-page, #f-doc-storey, #f-doc-draw-storey, #f-fh-under, #f-ul-op -->

## Furnish {#furnish}

![Furnish](img/furnish-pc.jpg)

Tap **Furnish**. The walls stay as they are; you place furniture and the kitchen.

1. Tap **Add furniture**. Choose from the catalogue, the **Library** (free realistic models) or **Import a model …** of your own
   (a .glb file; give it a name, a size and **Keep proportions**).
2. Tap where it goes. Drag to move; **Turn 90°** turns it; pieces snap against walls and each other (**Pieces snap against walls and each other** switches that off).
3. **Check space** tests whether you can walk past everything (the walkway width is yours to choose).
4. **Furniture layout** (the layout name at the top) holds one arrangement. **New empty layout**, **Copy this layout**,
   **Rename this layout**, **Delete this layout** let you compare ideas.
5. **Sets** keeps a group of pieces: select pieces, **Save as set**, later **Rename set** or **Delete set**.
6. **Shopping list** lists what you placed.

**Realistic look in 3D.** Sofas, armchairs, tables, chairs, bar stools, beds, cabinets, shelves and pendant lamps from the
catalogue show in 3D as the library's realistic models when one fits the size you typed; the details say which (or why
not). **Realistic size** gives a piece the size of the nearest model. The colour then only shows in 2D. ⋯ → **Settings** →
*3D on this device* → **Furniture look** chooses **Realistic** or **Simple** (Auto: simple on a phone).

**Kitchen.** Add a kitchen unit (**Add an appliance** for the oven, fridge …). The details have **Change this unit**, the
width, **Wall cabinet above**, **Ventilation grilles above**, **Close off under the worktop**, **Place bar stools** and the
colour and grain of the fronts. **Remove unit** deletes it.

<!-- covers: #f-furn-col, #f-furn-realsize, [data-act=set-furnlook-choice], #f-furn-name, #f-furn-rot, #f-kit-dd, #f-kit-grain, #f-kit-kind, #f-kit-lookall, #f-kit-parts, #f-kit-topimgw, #f-kit-w, #md-cat, #md-name, #md-unit, #md-width, #md-zup, #lib-file, #lib-load, #cat-lib-load, #mi-kparts, #mi-load, #fs-at, #fs-best, #fs-* -->

## Fit-out: floors, walls, tiles, electrics {#fitout}

Select a room (**Build**, **Select**). In its details:

- **Floor colour** and **Wall colour** (or **Ceiling colour**): pick a colour from the **Colour library** or your own.
- **Floor**: material, colour, grout and the pack size. **Where the tiles start** (a corner or a point) is set in the details
  and shown in the plan; **Fill the wall** tiles a whole wall.
- **Electrics** (E): tap to place sockets, switches, lights, water points and units. Each has a height; the room details list them.
- **Heating**: choose the zone a radiator or floor heating belongs to.

**Quantities and materials…** (⋯) counts floor area, wall area, tiles, paint and packs, per room and for the house.
**Budget…** keeps your lines per category; **Default rates** fills prices. The **Task board** lists the work by phase: add a
step, say **Who does this step?**, give it a date and tick it **Done**. **All phases** shows everything, **Add** a phase,
**Remove phase** takes it away.

**Orders** (the Fit-out overview, ⋯ → **Orders…**, or from the Budget) is one list of everything to buy: the materials
of the quantities (paint in buckets), the furniture, the kitchen's appliances, sink, tap and worktop, and your own budget
items. Tap the status button of a line: **To order** → **Ordered** → **Delivered** → **Paid**, each with its date. Tap
the line itself for the shop, link, price, the amount (type one to keep it; **Use the quantities** to follow them
again), the task-board step it is needed for or a date of your own, and a note; **Leave out** takes it off the list.
**Needed by** comes from that step's date on the task board. Pick **To order this week**, a shop or a room at the top;
**Spreadsheet (.csv)** and **Print or save as PDF** (per shop, with boxes to tick).
<!-- covers: [data-act=orders-figure], [data-act=orders-line-status], [data-act=orders-line], [data-act=orders-status] -->

**Notes and documents.** **Add a note** pins a note to a spot (also in 3D) or to a room; add photos. **Documents** keeps the
PDFs and pictures kept with the house: drawings, quotes, photos. **Sample boards** hold photos of finishes per room.

<!-- covers: #f-floor-col, #f-floor-grout, #f-floor-mat, #f-floor-pack, #f-floor-prod, #f-floor-start, #ff-tile-start, #f-ceil-col, #f-ceil-fin, #f-ceil-name, #f-elec-color, #f-heat, #f-heat-zone, #f-item-add, #f-wall-views, #f-samples, #f-notes, #f-note-date, #f-note-lay, #f-note-photos, #f-note-text, #f-note-ver, #f-vnote, #q-*, #q-all-vlies, #bud-add, #bud-add-mat, #bud-cmp, #bud-orders, #btn-orders, #mi-orders, #ord-budget, #ord-room, #ord-show, #ord-store, #ord-soon, #ol-note, #ol-qty, #ol-qty-reset, #ol-step, #ol-need, #ol-store, #ol-link, #ol-price, #ol-pack, #ol-d-*, #bud-total, #tb-all-done, #tb-check, #tb-close, #tb-edit, #tb-phase-pick, #tb-stop, #tc-date, #tc-note, #tc-who, #tp-add-phase, #mi-docs, #docs-add, #docs-lib-file, #docs-lib-load, #diary-add, #diary-pipes, #btn-notes-back, #bi-cat, #bi-note, #bi-photo-add, #bi-room, #bi-ver, #sb-add, #sb-all-pdf, #sb-camera, #sb-f-camera, #sb-f-for, #sb-f-gallery, #sb-f-nophoto, #sb-f-note, #sb-f-pick, #sb-f-price, #sb-gallery, #sb-pdf, #sb-pic-make, #sb-share, #sb-shop, #f-shop-link, #f-shop-price, #f-shop-status, #f-shop-store, #f-pt-dim, #f-pt-kind, #f-pt-label, #f-pt-note, #f-pt-turn, #pt-kind-pick, #mi-render-more -->

## 3D: look, walk, sun, photo render {#view3d}

![The house in 3D](img/3d-pc.jpg)

Tap **3D**. Drag to turn, pinch or scroll to zoom, two fingers to move. The **View cube** looks from a side. **Slice** cuts the house
open with a plane you place; **Section drawing of slice** makes a drawing of it. **Whole house** shows all storeys.

![What to show](img/viewopts-pc.jpg)

**View** (next to Home view): show or hide the garden, street, houses around, furniture, notes, electrics and the ceiling; choose
light and colours; **Use High** picks a higher quality on a PC; ⋯ → **Settings** → *3D on this device* tunes it for your phone.

**Walk** (K, or **Walk through the house**): eye height, drag to look, tap an arrow on the floor to go there. **Next stop** and
**Previous stop** step along a **New route** you draw; **Play** runs it, **Play and record as a video** records a file.
**The sun** bar (the **Sun bar** button folds it): tap the day or the time to choose them. **Photo render…** (⋯) makes a
realistic picture of the view.

**AR.** ⋯ → **AR** (on a phone with AR): place the house in your garden and walk around it.

<!-- covers: #sun-day, #sun-day-lab, #sun-fold, #sun-hours, #sun-place, #sun-play, #sun-time, #sun-time-lab, #sunh-day, #btn-walk-sun, #btn-add-stop, #btn-rec, #btn-stop-here, #btn-3d-retry, #rn-back, #rn-lock, #rn-more, #rn-other, #rn-ratio, #rn-start, #rn-stop, #rl-*, #rl-reset, #rl-skybg, #mi-render, #mi-ao, #mi-ar, #mi-follow, #ar-across-m, #ar-across-p, #ar-again, #ar-along-m, #ar-along-p, #ar-exit, #ar-place, #ar-room, #ar-rot-l, #ar-rot-r, #ar-storey, #set-speed, #set-walk-look, #speed-all, #speed-use, #pip-chip, #bars-pull -->

## The garden and the plot {#site}

Tap the **Garden** tool (G) in Build. Draw areas, paths, walls, hedges and place trees and plants. **Plot, levels and water**
(in the details) lets you draw the plot with **Make plot** and set levels, water and a park. The **Garden tool** opens the garden panel, **Remove the plot?** asks
before it takes it away. A gate: select it, **Open the gate** or **Up the other way**. **Draw paths** makes a walk route; **Make paths from rooms and doors** draws them for you.

<!-- covers: #g-fit, #g-gate-flip, #g-gate-open, #g-make-plot, #g-plot-btn, #f-garea-name, #f-plant-name, #f-water-range, #b-place-here, #b-place-link, #f-place-link -->

## Files and sharing {#files}

- **Back up everything** (⋯ → Settings, or **Back up now**) saves all houses into one file.
- **Automatic backup into a folder…** (⋯, Chrome / Edge) copies the house into a folder you choose, every few minutes.
  Click **Automatic backup** at the top to see its state, **Paused: click to continue** or **Continue backup**.
- **Export** → **Export this house…**: a file to keep or send. **Export for viewing (family, suppliers)…** makes a copy that
  can be read but not changed. **Save a copy** and **Save a picture of this view** are in the same menu.
- **Import a house file…** opens such a file again. **Merge a copy of this house…** brings the changes of someone else's copy in.
- **Plans as PDF, to scale…**: one PDF per storey. **Drawings: façades and sections…** makes front, side and section drawings.
- **For Fresing Render…** exports the house with its light for photo renders in Fresing Render; **Send notes back…** brings
  what you noted there back.
- **Sheets for a trade…** (⋯, or in the **Export** window): one PDF per trade – wall builder, tiler, electrician,
  plumber / heating, kitchen fitter, painter / floor layer – with only his part: plans, wall views, sizes, quantities.
  Tick the trades, pick the version and the rooms (or **Where the trade has work**), then **Make the sheets**; on a phone
  **Share** sends them on. Every page says "Planned – check on site"; no prices. A note or a task-board step marked
  **For a trade** goes on that trade's sheet.

<!-- covers: #btn-backup, #bk-change, #bk-choose, #bk-now, #bk-resume, #bk-stop, #btn-export-folder, #btn-export-hpscene, #btn-export-viewer, #folder-status, #ex-bakes, #ex-saves, #ex-zip, #mi-bake, #mi-export, #mi-folder, #mi-hpscene, #bake-abs, #bake-import, #bake-m-*, #bake-moment, #bake-more, #bake-remove, #bake-which, #draw-pdfset, #draw-print, #draw-save, #pdf-*, #pdf-make, #ve-draw, #ve-from, #ve-lay, #ve-notes, #ve-ver, #save-export, #save-takeover, #tb-connect-btn, #tb-disconnect, #btn-paste, #dlg-input, #dv-close, #dv-zoom, #docs-add, #hps-version, #update-restart, #mi-trades, #btn-export-trades, #tr-make, #tr-ver, #tr-share, #tr-rooms, #tr-files, #tr-opt-walls, #tr-opt-photos, #tr-*, #tr-opt-*, [data-act=trade-choice], [data-act=trade-file], #f-note-trade -->

## Settings and library {#settings}

⋯ → **Settings** holds the language (English, Nederlands, Norsk), the example, the backups and the library of free models and
pictures. **Ask to protect storage** asks the browser not to clear your houses. When a new version is ready, a bar at the top
says so: tap **Restart** (your open house is never swapped under you).

<!-- covers: #set-openlast, #update-restart, #show-* -->

## Questions {#questions}

**Where is my house stored?** In your browser on this device only (the app works offline). Nothing is sent anywhere.

**What if I change phone or lose the browser's data?** Keep a copy: **Back up everything**, or the automatic backup into a folder.
That file brings every house back with **Import house file**. Don't rely on the browser alone.

**Can two people work on one house?** Each works on a copy; **Merge a copy of this house…** brings the changes together.

**A button does nothing?** Tap "?" to see what it is for; **Send feedback…** tells the maker what went wrong.
