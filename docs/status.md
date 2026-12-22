# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started (phase 0, setup, done 2026-12-23). `tools/build.py` only copies the original ROM so far.
- **Done:**
  - Phase 0: `rom.sha1`, instructions, decisions D1-D9, glossary rulings, `tools/check.py` + pre-commit hook, MesenCE qa-3 and asar 1.91 fetched. `emu.py --selfcheck` passes on the original ROM (boot, input, Lua); the guard blocked `sed -i` in session.
  - `tools/routes/boot.txt`: logos, title (up by about frame 1900), Start opens a small menu on the title, Start again reaches MODE SELECT (Crash Race, World GP, Time Attack; Japanese help text in a box below).
- **Next (phase 1):** follow the skill's `references/pipeline.md` Recon, `references/graphics.md` Survey, `references/platform-snes.md`. Leads:
  - SA-1 cartridge (header $23/$35): find which CPU draws text and unpacks graphics.
  - Attract mode (idle on the title until about frame 2400) shows a race with two commentators talking in a text line at the bottom.
  - Graphics text seen so far: title logo, title popup menu, the small tag on the F-1 Grand Prix splash.
  - Prior work: one web search found no English patch; romhacking.net not checked yet. Wikipedia (https://en.wikipedia.org/wiki/SD_F-1_Grand_Prix) links "SD F-1 Grand Prix Comic Translations" at SuFami Thoughts (archived): check it for character names. Same page: released 1995-10-27, animal drivers modelled on the 1994 F1 season, bosses Prost, Mansell, Nakajima, Senna.
- **Open bugs:** none.
- **Not verified:**
  - Keyboard input in the Mesen window (unattended run, the test needs desktop focus). Key map in `tools/emu-config/`: arrows, X/Z/S/A = A/B/X/Y, Q/W = L/R, Enter = Start, Right Shift = Select.
  - Dump hash against No-Intro.
- **Waiting on the user:** nothing.
