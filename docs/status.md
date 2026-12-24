# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: done 2026-12-24. v1.0 is published: https://github.com/mtlgames/sd-f-1-grand-prix-en/releases/tag/v1.0 (D10).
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
  - Phase 8: `tools/tour.py` shows all 89 scenes and 28 more set-ups (every driver's name on a file and a licence card, full counters) on the English ROM,
    95 of them beside the original, and all 332 commentary views in their box. All 298 sheets have an `ok` of the agent of D8; every row of
    `docs/re/graphics.md` is on them in English. `textcover.py`: every text was seen, but for 17 nothing in the game reads (`docs/text_unshown.tsv`).
    Fixed: the Grand Prix name slid out of its bar with each cursor move, the cat in the staff roll was cut in two, "Project Leader" touched the
    name below, "No" and "Mono" were off-centre in the options, 22 lone last words, and `c237`, `c271`.
  - Phase 9: `tools/release.py --version 1.0` passes from build to zip: `release/SD_F-1_Grand_Prix_EN_v1.0.zip` (patched ROM SHA-1 `fbb07594...`).
    Agents played all six Crash Race rounds to the ending, all 16 World GP races to THE END, losing and retiring, the 2-player modes, Time Attack and
    the save files. Most races were ended with `tools/debug/cheat.lua`. Five faults found and fixed, the rest ruled: `docs/bugs.md`. The whole tour ran
    again on the final build. That build differs from the one played last only in where the word "The" is stored (last fix in `docs/bugs.md`);
    the hand-driven race and the losing paths were played one build earlier still, before the first four fixes.
- **Next:** bug reports from players (GitHub issues). `tools/clean.py --yes` ran after the release: do the Setup in `AGENTS.md` again (emulator, asar, key map), then build;
  the scene states in `work/states/` and the gate records are still there, `work/qa/cover` needs a new tour.
  - After a change: rebuild, `tools/tour.py` (25 minutes), `qa_gate.py init work/qa/manifest.tsv work/qa/tour --glob "*.png"`, `todo --out-dir`, `vqa.py ... --jp
    work/qa/tour_jp`, `check`. Sheets that look the same keep their `ok`. Settled non-bugs: `docs/visual-qa-brief.md`. Reviewers pass garbage that the
    original shows too, so look at a new set-up yourself.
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
  - Real hardware: only MesenCE was used.
  - The Dog Fight's win and loss screens in play (a draw was played), and the BEST 5 list with a time driven without the cheat.
  - Keyboard input in the Mesen window (unattended run, the test needs desktop focus). Key map in `tools/emu-config/`: arrows, X/Z/S/A = A/B/X/Y, Q/W = L/R, Enter = Start, Right Shift = Select.
  - Dump hash against No-Intro.
  - Who uses commentary scripts 317 and 319, and which kana set the fragments get from their caller (names are shown as katakana, 65/66 as hiragana).
  - Free WRAM is a guess; which screens use the four driver-name readers is not checked; the shop question in `12D997` looks unused (`docs/re/graphics.md` row 10).
- **Human QA:** the owner played v1.0 on 2026-12-24 (about two minutes, `humanqa.py`), no reports. Save: `work/saves/human-20261224.srm`.
- **Project page:** 4 shots in `docs/screenshots/`, taken 2026-12-24 from the v1.0 ROM in normal play from boot (no warp), cropped to the 256x224 picture.
- **Waiting on the user:** nothing.
