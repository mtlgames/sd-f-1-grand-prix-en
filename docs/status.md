# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started (phase 3, identity build, done 2026-12-23).
- **Done:**
  - Phase 0: `rom.sha1`, instructions, decisions D1-D9, glossary rulings, `tools/check.py` + pre-commit hook, MesenCE qa-3 and asar 1.91.
  - Phase 1: `docs/re/` (start at its README) has the encoding, the commentary VM, all text ranges and pointer tables, the LZ format, the
    memory map with free space, and the graphics-text survey. `tests/test_re.py` checks the main claims.
  - Phase 2: `tools/debug/` (commands in `AGENTS.md`). `warp.lua` + `scenes.lua` land on 78 scenes by name from a cold boot, each with a savestate and a proof shot in
    `work/states/`; `textview.py` shows any commentary script in the game's own box. How the game changes screens: `docs/re/scenes.md`.
  - Phase 3: `tools/build.py` takes the ROM apart and puts it back together through `tools/repack.py`: 372 LZ blocks, 5 pointer tables with
    their text, header checksum. Without edits it is byte-identical (`tests/test_identity.py`, which first wipes all those ranges).
- **Next (phase 4):** extract to `script/` with a round-trip test and full coverage of the text ranges (skill's `references/pipeline.md` §Extract).
  - `repack.py` holds the pointer-table text as raw bytes. Still copied unread from the original: the four staff-roll and ending streams, the
    sample-cassette notice and the other pointerless strings (`docs/re/text.md` B and C). The tilemap text (F) is raw LZ block data.
  - Commentary scripts 65/66 run on into 67/68: `repack.py` keeps them in ROM order; give 65/66 their own copy when text moves.
  - A block or table that outgrows its slot stops the build; moving it to free space is for phase 5 on.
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
  - Free WRAM is a guess; which screens use the four driver-name readers is not checked; the shop question in `12D997` looks unused (`docs/re/graphics.md` row 10).
- **Waiting on the user:** nothing.
