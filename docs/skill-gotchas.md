# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- `assets/skill.py`: status.json checks run through cmd.exe leave `$(python tools/skill.py)` unexpanded; this repo's copy (from battle-cross-en) also runs a skill script: `python tools/skill.py doctor.py ARGS`.
- `.gitignore` (template): `tools/*/` hides `tools/emu-config/`, which setup.md says to commit; add `!tools/emu-config/`.
- `references/platform-snes.md`: SA-1 CPU state in Mesen's `emu.getState()` is under `cart.coprocessor.cpu.*` (`k`, `pc`, `a`...), not `sa1.*`; `cart.coprocessor.sa1Reset` tells whether the chip runs at all. Here it never does after boot.
- `scripts/lua/probes/`: `emu.getState()` in a read callback is slow enough to time a run out; remember seen addresses and return before calling it (`tools/debug/textreads.lua`).
- `scripts/tiles.py` sweep: it renders every file under BLOCKDIR, `index.tsv` too; keep notes out of the block folder.
- `references/pipeline.md` Recon: padding can be the bank's own number (01 in bank 1, 07 in bank 7), not 00/FF; look for long runs of any byte.
