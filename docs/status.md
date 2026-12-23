# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator: not started (phase 7, insert, fit, check, done 2026-12-23).
- **Done:**
  - Phase 0: `rom.sha1`, instructions, decisions D1-D9, glossary rulings, `tools/check.py` + pre-commit hook, MesenCE qa-3 and asar 1.91.
  - Phase 1: `docs/re/` (start at its README) has the encoding, the commentary VM, all text ranges and pointer tables, the LZ format, the
    memory map with free space, and the graphics-text survey. `tests/test_re.py` checks the main claims.
  - Phase 2: `tools/debug/` (commands in `AGENTS.md`). `warp.lua` + `scenes.lua` land on 78 scenes by name from a cold boot, each with a savestate and a proof shot in
    `work/states/`; `textview.py` shows any commentary script in the game's own box. How the game changes screens: `docs/re/scenes.md`.
  - Phase 3: `tools/build.py` takes the ROM apart and puts it back together through `tools/repack.py`: 372 LZ blocks, 5 pointer tables with
    their text, header checksum. Without edits it is byte-identical (`tests/test_identity.py`, which first wipes all those ranges).
  - Phase 4: `tools/textfmt.py` moves all text (kinds A-F of `docs/re/text.md`) between the ROM and `script/*.json`: 553 entries in 10 files, field
    names at its head. `tools/build.py` takes `en`, else `jp`; without English the ROM is byte-identical. `tests/test_extract.py` wipes every
    text range first, and searches the rest of the ROM and all blocks for second copies of the known words (5+ kana; none found).
  - Phase 5: `docs/re/engine.md` (font decision, hooks, limits for the text), `docs/boxes.tsv` (24 measured boxes, shots in `work/qa/shots/`), `tools/marker.py`, `tools/fit.py`.
    The marker build ran through all 81 scenes and shows its ids in all 24 boxes; `c020` and `c231` show the whole font. All 181
    commentary scripts the viewer can start were watched to their end in it (`textview.py`). Three lines of the
    challengers before the World round were missing from the script and are in `script/challenge.json` now: 556 entries in 11 files.
  - Phase 6: all 556 entries are in English (`tools/batches.py lint`: 0 problems). `tools/review.py` had each of the 7 chapters of `docs/synopsis.md`
    reviewed by the agent of D8, five or six times; all 7 have a real `ok` for the text as it is now (no Critical or Important). The harness's own
    review found the Best Time screens' `'`, `.` and `0` overwritten by the narrow course names: fixed (`DRAWN` in `tools/english.py`), tested
    in `tests/test_engine.py`, and compared with the original on screen, with and without stored times. The drawn labels (`docs/re/graphics.md`, rows 2-11)
    are English too, through `tools/graphics.py` and already in the build; row 1, the title logo, stays Japanese (D5).
    Course and area names too long for the 8x8 letters are drawn narrow by `tools/menufont.py`.
  - Phase 7: `tools/check.py` now also lints the text; `tests/test_engine.py` runs `tools/romdiff.py` on the English and the marker ROM (allowed ranges
    are listed there); `tests/test_extract.py` finds no kana word of 5+ left in the English ROM outside the old places nothing reads
    (`docs/re/engine.md`, Old text). `docs/polish.md` is fully ticked after three more review rounds (last one: no Critical or Important, 7 of 7 chapters `ok`).
- **Next (phase 8):** tour the scenes for the visual-QA sheets (`vqa.py`, agent of D8), zoomed cold-boot shots of every row of `docs/re/graphics.md`,
  `inkbox.py` for centred boxes, stress saves, `textcover.py`. Set the phase's `check` in `docs/status.json` first (its `$SKILL` form does not run here).
  - The text is final: a Minor style note is noted and closed (ruling in `docs/polish.md`).
  - Change a line: `python -X utf8 tools/batches.py fix FILE` (id, tab, English), rebuild, then `tools/review.py`: a changed chapter loses its verdict.
    To review an unchanged chapter again, move `work/qa/story/manifest.tsv.ok` away as well as its verdict: it remembers every text that ever passed.
  - Emulator runs queue for machine-wide slots shared with other projects (`EMU_SLOTS`): a full scene regeneration can take over 20 minutes.
  - Limits: `docs/boxes.tsv`; rules for `[n]`, `[wait]`, `[var]`: end of `docs/re/engine.md`. `tools/build.py` and `tools/check.py` refuse a misfit.
  - 14 full and 14 short driver names share 128 tiles, so a longer spelling can stop the build.
  - `"keep": true` = already English (English staff roll, region warning, debug menus).
  - `dump` never touches an existing file. To re-extract, delete that file in `script/` first, which loses its English.
- **Working with scenes:**
  - **B** confirms (A does not). A new scene's flag proves only which menu is open: look at its shot. `tests/test_debug.py` fails when two shots are the same.
  - `--var DRIVER=n` (0-13) or `--var CLASS=n` overrides a scene's setup. `end_staff` shows all 14 drivers' thanks in one run (420 frames each).
- **For later phases:**
  - The names are puns on 1994 F1 drivers (Mika Hakkinen as the dog ミカ・バウワー, and so on). No official English names found. A fan page
    (p7uen.neocities.org, 2023-08-30) has rough spellings only; the SuFami Thoughts comic translations are on web.archive.org and could not be fetched.
    Commentators 今宮 and 三宅 are the real Jun Imamiya and Masaharu Miyake.
  - Many commentary words are also spoken (voice samples `03 7F nn`): the speech stays Japanese, the text next to it is translated.
- **Prior work:** no English patch found in two web searches; romhacking.net's own listing not opened.
- **Open bugs:** none.
- **Not verified:**
  - `work/states/` holds all 81 scenes of the phase 6 build (2026-12-23): regenerate them (AGENTS.md, States) if phase 7 changes the ROM.
  - Keyboard input in the Mesen window (unattended run, the test needs desktop focus). Key map in `tools/emu-config/`: arrows, X/Z/S/A = A/B/X/Y, Q/W = L/R, Enter = Start, Right Shift = Select.
  - Dump hash against No-Intro.
  - Who uses commentary scripts 317 and 319, and which kana set the fragments get from their caller (names are shown as katakana, 65/66 as hiragana).
  - Free WRAM is a guess; which screens use the four driver-name readers is not checked; the shop question in `12D997` looks unused (`docs/re/graphics.md` row 10).
- **Waiting on the user:** nothing.
