# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started (phase 4, extract, done 2026-12-23).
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
- **Next (phase 5):** font/VWF decision, marker build, a measured box for every text group (skill's `references/pipeline.md` §Marker, §Width gate).
  - `en` works in every file already, in the original 8x8 font. The limits are the slots: a table, roll or LZ block that grows stops the build
    with the bytes over. Even one English name can make an LZ block 2 bytes too long, so moving blocks and text to free ROM comes first.
  - Most of commentary's bank is full (0xE9 bytes free). Shared ends (`run_on`, 25 scripts) become copies once the script after them has English.
  - In the rolls every line keeps the row above it (`above`), and English must keep the number of lines; phase 5 may loosen that.
  - `maps.json` puts English on the Japanese start cell and refuses to overwrite anything else on that row.
  - `"keep": true` = already English (English staff roll, region warning, debug menus). No `max` or `box` fields yet: they come with the width gate.
  - `dump` never touches an existing file. To re-extract, delete that file in `script/` first, which loses its English.
- **Working with scenes:**
  - **B** confirms (A does not). A new scene's flag proves only which menu is open: look at its shot. `tests/test_debug.py` fails when two shots are the same.
  - `--var DRIVER=n` (0-13) or `--var CLASS=n` overrides a scene's setup: the 14 driver lines of `end_staff` and the podium winners.
- **For later phases:**
  - The commentary box is 2 lines of 14 letters: plan a VWF (phase 5). It draws one 8x8 tile per letter into VRAM, so there is room for one.
  - The names are puns on 1994 F1 drivers (Mika Hakkinen as the dog ミカ・バウワー, and so on). No official English names found. A fan page
    (p7uen.neocities.org, 2023-08-30) has rough spellings only; the SuFami Thoughts comic translations are on web.archive.org and could not be fetched.
    Commentators 今宮 and 三宅 are the real Jun Imamiya and Masaharu Miyake.
  - Many commentary words are also spoken (voice samples `03 7F nn`): the speech stays Japanese, the text next to it is translated.
- **Prior work:** no English patch found in two web searches; romhacking.net's own listing not opened.
- **Open bugs:** none.
- **Not verified:**
  - Keyboard input in the Mesen window (unattended run, the test needs desktop focus). Key map in `tools/emu-config/`: arrows, X/Z/S/A = A/B/X/Y, Q/W = L/R, Enter = Start, Right Shift = Select.
  - Dump hash against No-Intro.
  - Who uses commentary scripts 317 and 319, and which kana set the fragments get from their caller (names are shown as katakana, 65/66 as hiragana).
  - Free WRAM is a guess; which screens use the four driver-name readers is not checked; the shop question in `12D997` looks unused (`docs/re/graphics.md` row 10).
- **Waiting on the user:** nothing.
