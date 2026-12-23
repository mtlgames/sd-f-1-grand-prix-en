# Bugs

What the agent playtests found (phase 9), ticked when fixed or ruled. Evidence: `work/playtest/<session>/NNNN.png`, resume from `NNNN.mss`.

## 2026-12-23, build of phase 8

- [x] a_america 0067: the sign for driving the wrong way was Japanese (逆走). Missed by the survey: a raw picture at an odd offset. Redrawn
  (`wrong_way()` in `tools/graphics.py`); all 200 raw pictures of that kind were looked at, no other has Japanese.
- [x] a_america 0048: a new line typed over the old one ("Williams ht now?"). With no task free in a busy race the clearing of the box never
  started; the original has the same fault. Now it asks again each frame (`ClearStarted` in `asm/engine.asm`).
- [x] d_two 0054: V.S. Match, Relay: pieces of portraits in place of Wins, Losses, Draws. The eight portraits lie over the tiles the words were in; moved.
- [x] d_two 0065: Dog Fight set-up: "Time" and "Fight" were swapped.
- [x] d_time 0018: "retire hangs in Time Attack": it waits for Start, as everywhere. Not a bug.
- [x] a_america 0039, b_finale 0002: "the American Round" in speech, "America Round" on the menu. Ruled: speech and label, both right.
- [x] a_america 0040: "has made a change: Engine." Ruled: the part comes in by itself from a list, and has to stand alone.
- [x] b_finale 0029: "comes to you from right here: / Mediterranean." Ruled: the course name comes in by itself, as above.
- [x] b_finale 0037: Phoenix's box uses the wide 8x8 letters. Ruled: the two fonts are decided in `docs/re/engine.md`.
- [x] b_finale 0027: grey letters on the South Pole's grey band. Ruled: the original's colours; every letter can be read.
- [x] c_gp 0027: "Chu Kamikaze" starts at the edge of its plate on a file. Ruled: as in the original (`docs/visual-qa-brief.md`).
- [x] e_drive 0012: "And now they're green!" while only the red light is on. Ruled: the original's timing (script c312).

## 2026-12-24, build of v1.0

- [x] g_asia 0031: "The Suzuka is getting under way!" in Crash Race. The start lines are shared with World GP. "The" is now part of the Grand Prix
  names (`c125`-`c144`), so a course name comes without it. Seen right in both modes.
- [x] g_asia 0075: the "j" of "Kilimanjaro" is hard to read in the small menu font. Ruled: right letter, 8x8 font (`docs/re/engine.md`).

f_rest and f_save found nothing. The sign, the Relay labels and Time/Fight were seen right in play. The clearing of the box: two races of 6000 frames,
a shot every 45, no line over another. The presses of b_finale and c_gp were played again on this build from start to end: every step reached the same
screen as before.
