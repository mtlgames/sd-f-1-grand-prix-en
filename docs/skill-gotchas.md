# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- `assets/skill.py`: status.json checks run through cmd.exe leave `$(python tools/skill.py)` unexpanded; this repo's copy (from battle-cross-en) also runs a skill script: `python tools/skill.py doctor.py ARGS`.
- `.gitignore` (template): `tools/*/` hides `tools/emu-config/`, which setup.md says to commit; add `!tools/emu-config/`.
- `references/platform-snes.md`: SA-1 CPU state in Mesen's `emu.getState()` is under `cart.coprocessor.cpu.*` (`k`, `pc`, `a`...), not `sa1.*`; `cart.coprocessor.sa1Reset` tells whether the chip runs at all. Here it never does after boot.
- `scripts/lua/probes/`: `emu.getState()` in a read callback is slow enough to time a run out; remember seen addresses and return before calling it (`tools/debug/textreads.lua`).
- `scripts/tiles.py` sweep: it renders every file under BLOCKDIR, `index.tsv` too; keep notes out of the block folder.
- `references/pipeline.md` Identity: an LZ packer may forbid overlapping copies (runs then double 2, 4, 8) and write a too-dear short match as that many literals, skipping past them; that looks like lazy matching but isn't. List the spots where the original wrote a literal although a copy existed.
- `tools/hooks` tests: pytest puts a bytes parameter in the test name and Windows refuses names over 32767 characters; use `ids=len`.
- `references/pipeline.md` Recon: padding can be the bank's own number (01 in bank 1, 07 in bank 7), not 00/FF; look for long runs of any byte.
- `references/pipeline.md` Extract: `rom[x:][:2]` copies the rest of the ROM (2 MB) on every read; inside a loop over pointers it turned a 1-second extraction into minutes. Slice `rom[x:x+2]`.
- `references/pipeline.md` Extract: never `assert a == b` on whole ROMs or blocks in pytest: on a mismatch it spends minutes describing the difference. Compare a list of differing offsets.
- `references/pipeline.md` Extract: a round trip also passes with wrong letters (two table entries swapped or overwriting each other): read a sample of every file by eye.
- `references/translation.md` Review: a fresh reviewer always finds new Minor style notes, some undoing the round before (`c026`, `c296`); rule early that only Critical or Important changes a line, or the story pass never ends.
- `references/emulator-qa.md` Tour: a sheet can pass although the thing its scene exists for came after the last shot (`shop_bye`: the bubble shows at frame 480, the tour stopped at 440). Look for that one thing on each new scene's sheet.
- `references/emulator-qa.md` Agent playtest: a race warped to by scene had no human driver, so the finish cheat did nothing there; try a cheat from the game's own menus first.
- `references/graphics.md` Survey: a raw 4bpp sweep at multiples of 32 misses pictures stored behind a 2-byte length word (514 bytes apart, a new alignment each). Find one, then search the ROM for chains of that header and render them all.
- `references/graphics.md`: before putting letters in tiles that are "blank on this screen", dump video memory in every variant of the screen (here: one driver a side and four).
- `references/platform-snes.md`: a game's "start a task" call can fail when the table is full; code hooked behind it must check the result (a box that sometimes isn't cleared).
- `scripts/play.py`: the first call of a session takes no presses (`unrecognized arguments`); start it, then press.
- `references/emulator-qa.md` Agent playtest: headless Mesen has no player 2; a Lua hook after the game's joypad read can move presses made with Select held to the second pad (`tools/debug/cheat.lua`, `PAD2`).
- `assets/release.py`: one command per step; what `boxes.py` reads must be made by a step of its own before it (`widths` here).
- `references/emulator-qa.md`: a session that times out leaves its background tour running as an orphan, still writing to `work/qa`. Before a re-tour look for a live `tour.py` of this repo; stop it, then run `tools/tour.py` again (finished cases are skipped).
- `scripts/pool.py`: when Windows runs out of desktop heap (0xC0000142, many projects at once) `emu.py` itself fails to start, with an empty log, and the pool goes through all waiting cases in a minute as failed. Run the tour again; do not raise `EMU_SLOTS`.
