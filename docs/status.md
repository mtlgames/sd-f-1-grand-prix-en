# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started (phase 1, recon, done 2026-12-23). `tools/build.py` still only copies the original ROM.
- **Done:**
  - Phase 0: `rom.sha1`, instructions, decisions D1-D9, glossary rulings, `tools/check.py` + pre-commit hook, MesenCE qa-3 and asar 1.91.
  - Phase 1: `docs/re/` (start at its README) has the encoding, the commentary VM, all text ranges and pointer tables, the LZ format, the
    memory map with free space, and the graphics-text survey. `tests/test_re.py` checks the main claims.
- **Next (phase 2):** the skill's `references/emulator-qa.md` Debug tool. Write `tools/debug/warp.lua`, `tools/debug/scenes.tsv`. Leads:
  - Two leftover debug menus are in the ROM (`docs/re/text.md`, part C): a program selector and a MODE / COURSE / PLAYER MACHINE race launcher. Try to start them first.
  - Menu routes that work: `tools/routes/boot.txt`, then **B** confirms (A does not). From MODE SELECT, `4 b;120 -` repeated: Crash Race goes files, player,
    round select, shop, race; World GP files, player, qualifying; Time Attack player, mode question, course select, race. Title popup, second row: 2 players
    (Dog Fight and VS Match added), right column: Best Time, Options.
  - Screens still unseen, all needed as scenes: race results, class result, podium, file load/copy/erase, name entry, Best Time, 2P field select and pause menu, "did not qualify",
    the 14 endings, both staff rolls, the "The End" sign, backup-data error.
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
  - Graphics rows marked "sweep" (`docs/re/graphics.md`) have not been seen on screen; free WRAM is a guess; the reader of the driver-name table is not found.
- **Waiting on the user:** nothing.
