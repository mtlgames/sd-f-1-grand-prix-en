# Reviewer brief - SD F-1 Grand Prix

You read one chapter of a Japanese->English fan translation from start to end, the way a player meets it, and judge both the single
lines and the chapter as a whole (this game is small: one review does both jobs).
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs
- The chapter file named in your dispatch: `>> id | speaker | JP` / `EN` for each entry. Read ALL of it (Read with offset/limit, about
  60 lines at a time) up to its last line, `## END - N entries`, and state N in your report.
- `docs/synopsis.md` (what the game is), `glossary.md` (rulings, style rules, names and what each character is like).

## How the text works
- Commentary: `[n]` new line, `[wait n]` pause that clears the box, `[mouth a b]` who talks: 8/9/10/11 = Miyake, 0/1/2/3 = Imamiya,
  17/18 = Kawai. `[var i base]` puts in a name or number. `[voice n]` plays a spoken Japanese word; the order of `[voice]` and `[var]`
  codes is fixed by the engine, so a line may have to be built around it.
- The box holds 2 lines of about 28 letters (podium: 24). A tool has already checked codes, widths, glossary spellings: do not
  report those, and keep each suggestion as short as the line it replaces.
- Entries with id cXXX and no Japanese sentence are names and numbers that `[var]` inserts.
- Endings: 4 lines for a driver who won, then 4 for the same driver who did not; the name in the Japanese is printed by the game.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker, reversed meaning. Quote the Japanese and say what it means.
- Voice: each character's quirks, register and strength of feeling (old man's じゃ, rough ぜ, childish speech, Jean's foreign accent).
- Jokes, wordplay and running gags keep their punch.
- Terms for the same thing agree across the chapter; no abbreviated names; natural English, as a TV commentator would say it.

## Report
### Issues
#### Critical (meaning reversed, broken grammar once a name or number is put in, wrong speaker)
#### Important (clear mistranslation, inconsistency, flattened voice, dead joke)
#### Minor (style)
Each: `id - Japanese gist - problem - suggested English`.
(A section without findings holds the single word `None.` and nothing else: a script reads this.)
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
