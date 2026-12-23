# Playtester brief - SD F-1 Grand Prix

You play the English build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- The ROM, a session dir of your own, a goal, and how the session starts (cold boot or `--state`).
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- `glossary.md` for names, the genre notes below, and `docs/bugs.md` if it exists: known bugs. Don't report an open one
  again; do report a ticked one that is back.

## The loop
Run from the repo root.
```
python -X utf8 tools/skill.py play.py SESSION --rom build/sd-f1-gp_en.sfc --script tools/debug/cheat.lua --wait 1900   # once: cold boot, step 0000
python -X utf8 tools/skill.py play.py SESSION b --wait 200                      # press B, wait 200 frames
python -X utf8 tools/skill.py play.py SESSION down down b --gap 45 --wait 200   # three presses
python -X utf8 tools/skill.py play.py SESSION --wait 900 --every 75             # no presses: watch, one sheet per 12 frames
python -X utf8 tools/skill.py play.py SESSION --back 2                          # undo 2 steps
```
The first call of a session takes no presses. Each call prints PNG paths. Read the PNG, then decide the next press. Never read
a PNG in the same batch of tool calls as the command that makes it.
- A call takes 10 to 60 seconds, because emulators queue for slots shared with other projects. Give the Bash call a timeout of
  600000 and wait; never start a second call on the same session, never change `EMU_SLOTS`, never kill an emulator.
- On a new screen press once and look. Batch presses only on screens you understand; then always with `--every 60` to `100`, and
  read every sheet it prints.
- A press while a menu is still sliding in is lost: keep `--gap 45` or more, `--wait 200` after a screen change.
- `--back` then a replay overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try B, A, Start, then `--back` and take another path. Note it if a
  real player would get stuck too.
- A tool result over about 4 KB may come back cut: read long files in parts.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the
  option does (check by choosing it), commentary that contradicts what happens in the race (wrong driver, wrong position).
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes
- **B confirms and accelerates.** Start opens the title popup and pauses a race. The logos run by themselves for about 1900 frames.
- **Flow of a Crash Race:** title popup > MODE SELECT > DATA FILES > PLAYER SELECT (B twice) > ROUND SELECT > shop > race > result >
  ranking > shop > next race. Five races make a round, then podium, licence and save. Four rounds won bring the challengers and
  the World Round, and for the best the Paradise Round and the endings. World GP: qualifying and race on each of 16 courses.
- **A race** opens with some 900 frames of commentary before the lights. Watch the opening with `--every 75`. The commentary goes
  on through the race: read it. It types out, so a half-written line in a frame is normal; the next frame has the rest.
- **The cheat** (`tools/debug/cheat.lua`, set on the new session): once the race clock runs, `"l+r+select*10"` makes player 1
  cross the line, so you win if nobody finished before. The kart then drives itself; watch 300 frames or so, then B skips to the
  result. It works in qualifying too. A 10-second lap in a table of records comes from the cheat. Don't use it in a race your goal
  tells you to drive yourself.
- With `--var PAD2=1` on the new session, a press with Select held goes to player 2: `"select+b"`, `"select+right"`.
- To lose on purpose, press nothing after the start and wait (`--wait 3000 --every 250`), or drive into walls.

**Not bugs, don't report:** the title logo in Japanese; the commentators' voices in Japanese (you can't hear them, nothing is missing);
headings that were English in the original (MODE SELECT, HiSPEED, "Project Reader"); a wide 8x8 font in some menus beside a narrow
one; commentary lines ending in "..." that the next page goes on with; a letter's tail touching the line below; "Position 3" instead of
"3rd" in the commentary; the spelling of names as in the glossary; the choice of words where the meaning is clear (the text is final).

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.mss`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned, for the next playtester.
