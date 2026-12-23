# SD F-1 Grand Prix English translation

Unofficial English fan translation of **SD F-1 Grand Prix** (SD F-1グランプリ, Super Famicom, Video System, 1995): the
source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Menus, options, shop, notices, names of drivers and courses | English |
| Race commentary, challengers, epilogue | English |
| Words drawn as graphics (title menu, pause, results, signs) | English |
| Endings and both staff rolls | English |
| Title logo | Japanese (no official English logo exists) |
| Commentators' voices | Japanese (the text beside them is English) |

Progress: [docs/status.md](docs/status.md).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/sd-f-1-grand-prix-en
cd sd-f-1-grand-prix-en
# copy your dump to: rom/SD F-1 Grand Prix (Japan).sfc
#   (2,097,152 bytes, CRC32 2FEE01AD, MD5 5f6793846c883ce0e405a43493660748,
#    SHA-1 d3ef6b754ae4f8bbbe915a8b82824c6b62da58c7; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/sd-f1-gp_en.sfc
python -X utf8 tools/check.py                          # tests, text lint, fit
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Video System's and is included only so
the translation can be checked against it. SD F-1 Grand Prix is (c) Video System; this project is not affiliated with
them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
