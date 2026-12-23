# SD F-1 Grand Prix (Super Famicom) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `python -X utf8 tools/skill.py <script>.py ARGS` runs one of its scripts from any shell; never paste a `plugins/cache/<hash>` path.
Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.

## Commands (run from repo root)
- Setup (once per clone): `git config core.hooksPath tools/hooks`; `python -X utf8 tools/skill.py fetch_emu.py mesen`; the same with `asar`
- Build:    `python -X utf8 tools/build.py` -> build/sd-f1-gp_en.sfc (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py` (tests, text lint, fit, ROM diff; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/sd-f1-gp_en.sfc --out work/qa/smoke --route tools/routes/boot.txt --smoke` (ends on MODE SELECT)
- Warp:     `python -X utf8 tools/skill.py emu.py build/sd-f1-gp_en.sfc --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='shop_1p'" --frames 900 --sheet` (names: `tools/debug/scenes.tsv`; setups: `tools/debug/scenes.lua`); never ask the user to play to a scene
- States:   `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom build/sd-f1-gp_en.sfc --warp tools/debug/warp.lua --out work/states --jobs 6` (state + proof shot of every scene; look at a new scene's shot, the flag proves only the menu)
- Strings:  `python -X utf8 tools/debug/textview.py build/sd-f1-gp_en.sfc [--ids 2,40-60] --sheet` (shows any commentary script in the game's own box)
- Tour:     `python -X utf8 tools/tour.py [CASE..]` (every scene and stress case as sheets, logs which texts showed; `--jp` the original, `--text` the commentary boxes); then coverage and review as in `docs/status.md`
- Release:  `python -X utf8 tools/release.py --version X.Y` (written in phase 9; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/SD F-1 Grand Prix (Japan).sfc` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own copy in `tools/mesen/` (MesenCE qa-3; gitignored; URL in its `SOURCE.txt`; key map in `tools/emu-config/`, copied to `tools/mesen/settings.json`). Assembler: `tools/asar/` (1.91). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/*.json` (`jp` and `en`; the build takes `en`, or `jp` where it is empty). Encodings, codes and field names: head of `tools/textfmt.py` (no `tbl/`). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- SA-1 cartridge (map mode $23, chipset $35, 2 MB ROM, 8 KB battery RAM): text or graphics code may run on the SA-1 CPU, so hooks and Lua probes must watch both CPUs; asar needs `sa1rom`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
