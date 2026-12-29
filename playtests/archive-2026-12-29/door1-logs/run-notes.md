# Aard Voreath Templu — Playtest Run Notes (2026-12-26)

## Run 1: Newcomer (`Begin`) — Desktop 1280x800 (In Progress)
- **Title screen & Door selection**: Clean, atmospheric title screen (`Aard Voreath Templu`, `Begin`, `Read one of the books already?`: `The Furbidden Voyd`, `The Divergent Path`, `Both`, collapsible `Skip ahead`).
- **Console/Network**: Minor 404 on `favicon.ico` (observed on load).
- **Performance (software WebGL / SwiftShader note)**: Headless Chromium with SwiftShader runs ~0.26 FPS; real-GPU users will see smooth 60 FPS, so do NOT log SwiftShader FPS as a game bug, only genuine game/UX/visual issues.
- **Room 1 (`/rooms/before/` — Proving Ground → Golden Stairway → Market → Bookshop)**:
  - **Opening / Ceremony / Leba & Sory'n**: Clear narrative setup, strong atmosphere, readable dialogue.
  - **HUD bug/quirk**: Minor missing space in `Spaceto go on.` in the DOM/hint text (check visual rendering too).
  - **Proving Ring Minigame (Water / Wind)**:
    - Prompt says `Drag, or use WASD, to bring it back into the ring.`
    - Works well once understood (clockwise WASD / drag keeps it in the ring and fills the golden arc), then transitions cleanly to `[E] Send it to the stone` and `[E] Close your eyes`.
    - After `Close your eyes`, wind phase + Father's flashback line + Professor Axmar's dismissal play out.
  - **Golden Stairway**: Gorgeous sunset vista over the walled city. `Hold SHIFT to run. The Golden Stairway.` Initiate taunts Sory'n ("Holy halibut barbles. She literally choked!").
  - **Market Street**:
    - Visual defect (Minor-Cosmetic): Tiny white untextured strip/gap at bottom-left under brick wall in `r1_46_room2_arrived.png`.
    - Visual defect (Minor-Cosmetic): Orange-striped tail of sackcloth cat clips through back of robe in `r1_53_bookshop_door.png`.
    - Controls/Physics quirk (Minor): Holding Space in free-walk mode outside the bookshop door causes Sory'n to jump/hover awkwardly up to windowsill height (`r1_54_bookshop_enter.png`).
  - **Bookshop Sign & Guards**:
    - `[E] Look at the sign` -> "I know that pawscript. How do I know that pawscript?"
    - Two armored guards appear -> `Get behind the apple crates.`
    - Finding the trigger (`[E] Get down behind the crates`) required stepping into the gap on the left side of the crates (`r1_59_behind_crates3.png`); standing directly behind the front crate didn't trigger it.

  - **Apple Crates / Guards / Bookshop Entry / Next Day**:
    - Guards & apple crates cutscene played cleanly; Sory'n hides behind the crates, picks up the dropped volcanic glass / gem, and returns the next day to push open the bookshop door into Uncle P'taxx's backroom.
  - **Uncle P'taxx's Backroom (Room 1 finale — `/rooms/before/`)**:
    - **Atmosphere & Character Art**: Strong lighting, fur/glasses detail, readable dialogue, great writing ("Magic is not purrmission. It is transmission.", "He always preferred conjurations to cats.", "Even a drawing can hold an echo.").
    - **Navigation / Collision Friction (Major)**:
      - `He means the crate, on the other side of the table.` — Sory'n got wedged between Uncle P'taxx's stool and the table corner trying to walk around the narrow side; required backing out and navigating wide around the crate side to trigger `[E] Sit on the crate`.
      - Later, `Something on the far table is humming.` — narrow aisle between Uncle P'taxx and the main table caused repeated collision snags before reaching `[E] Look at the black glass` (`r1_95_far_table4.png`).
    - **Book Illustration & Paw Circle Interaction (Highlight!)**:
      - `[E] Look` opens a gorgeous hand-drawn illustration of the Voyd/black circle over robed cats and a dead tree (`r1_103_book.png`, `r1_105_book_cutscene.png`).
      - `That's your paw on the page. Move it with the mouse.` -> `The circle has hold of your paw.` Moving Sory'n's furry paw into the black circle (`r1_106_paw_circle.png`) triggers Uncle P'taxx's warning ("Don't touch it, child! Even a drawing can hold an echo.") — tactile, memorable, Zelda-grade storytelling moment.
    - **Pacing / Input Note**: Dialogue lines advance smoothly with Space / Hold Space; occasional pause requiring a click/Space tap to resume after Uncle P'taxx's "Do not, for any reason, walk this path." (`r1_110_ptaxx_wrap.png` -> `r1_111_after_click.png`).
    - **Console/Network**: Still ZERO JS errors; only the two initial `favicon.ico` 404s.
