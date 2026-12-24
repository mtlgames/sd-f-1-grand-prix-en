# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 come from the owner's standing answers for harness runs (2026-12-23).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-23 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-23 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-23 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-23 | Abbreviations | engine work first (default), abbreviate | Skill default, not asked: full names and terms, engine work before shortening. |
| D5 | 2026-12-23 | Graphics text left in Japanese | none (default), list | None: translate titles, menus, banners and cards. The original Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-23 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. |
| D7 | 2026-12-23 | Existing saves or savestates | - | None provided; build the debug tool as usual. |
| D8 | 2026-12-23 | Review agent | claude, codex, opencode, antigravity | `claude:claude-opus-5-6:high`, run with the skill's `review_agent.py` (the harness names it). |
| D9 | 2026-12-23 | Publishing | - | Agents never run `gh release create` or change the repo's visibility; a run ends at a built and verified release zip. For v1.0 replaced by D10. |
| D10 | 2026-12-24 | Publish v1.0 | - | The owner played the build, had no reports, and told the agent to publish: GitHub release v1.0, repository public. Later releases still need the owner's word each time. |
