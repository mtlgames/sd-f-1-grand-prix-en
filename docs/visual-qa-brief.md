# Visual-QA reviewer brief - SD F-1 Grand Prix

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only: no edits, no git, no subagents.

## How the sheets are made
- `tools/tour.py` boots the ROM, jumps to a scene and takes three frames per sheet, top to bottom, at zoom 2. Left: English. Right:
  the original at the same frames.
- `text/...`: only the commentators' text box of the English build, at zoom 3, one tile per page of text, left to right, 8 scripts a sheet.

## Judge
An `issue` is any of:
- Japanese still visible (except the title logo, see below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, letters cut in half, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence with nothing after it, a one-word last line that another
  break would avoid;
- an empty box where text belongs, or a picture, number or mark the original has there and the English lacks;
- a cursor or icon covering a letter (and not covering one in the original);
- text left over from the previous page or screen;
- a spelling mistake, or a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is never a
reason for `ok`. A matter of taste in the wording is not an issue: the text has had its own reviews.

Standing non-bugs, `ok`:
- the title logo SDF1グランプリ: the game has no official English logo, so it stays (decision D5);
- the boxes use two fonts: the game's own wide 8x8 letters in some menus, and a narrow one for commentary and names;
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink, a black frame during a change of screen;
- a race, demo or podium that is at another moment than the original: the commentary, cars and animals move at their own pace;
- anything identical in the original's sheet: spaced-out letters, headings that were English already ("Project Reader" too);
- commentary boxes that end in "..." or hold half a sentence, when the next tile goes on with it;
- two lines in a commentary box or name plate are 8 pixels apart, as in the original, so the tail of a g, j, p or comma may touch a tall letter
  below it. An issue only when a letter can no longer be read;
- the names on a file (`files_*`) start right at the plate's left edge, as in the original;
- a commentary box that is already empty while the original still shows its line (`pause_*`): the shorter English line ended earlier. The first
  tile of a script in `text/...` can be the box before its first letter;
- one frame of a new portrait beside the old name in `end_staff`: the original has the same frame;
- a driver's name alone on the last line, when the sentence with the longest name would not fit on one line;
- "Africa" and "Europe" fill their plate in round select up to its right edge: letters sit in whole 8-pixel cells there, and the font has no
  room left for shifted ones;
- "Did not qualify" (`grid_out`) in two lines, its y next to the driver's hair: it has the 16 pixels of the original's kanji;
- "SUPER" over the A of the class (`licence_s`) blinks, in the original too;
- numbers that make no sense for the scene (0 points, position 1 for everyone): the tour sets scenes up with made-up results.

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
