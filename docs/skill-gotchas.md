# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- `assets/skill.py`: status.json checks run through cmd.exe leave `$(python tools/skill.py)` unexpanded; this repo's copy (from battle-cross-en) also runs a skill script: `python tools/skill.py doctor.py ARGS`.
- `.gitignore` (template): `tools/*/` hides `tools/emu-config/`, which setup.md says to commit; add `!tools/emu-config/`.
