# Engine changes for the English text

Code: `asm/engine.asm`. Data and layout: `tools/english.py`. Font: `tools/thin_font.txt` (edit the picture, the tools do the rest).
Tests: `tests/test_engine.py` (what may change in the first 2 MB, moved blocks, fit checks).

## Decisions

- **Two fonts.** A narrow proportional font (about 4.3 pixels a letter, coloured like the kana) where the game draws kana one by one or
  where tiles can be made in advance: commentary, all names, endings. The game's own 8x8 letters in the tilemap screens, the rolls
  and the notices, which already mix them with English headings.
- **4 MB ROM.** Banks `$E0`-`$FF` are at their reset place (nothing writes `$2220`-`$2223`). Map: head of `tools/english.py`.
- **LZ blocks that grow** move to `$E3` up. Their header stays and uses the decompressor's own far form (bank byte + two addresses),
  so no caller changes. No block may cross a bank.
- **The font's kana are gone.** Tiles `$80`-`$FF` of block `0082A0` hold the driver names as strips (`names()`; 14 full and 14 short names
  share 128 tiles, equal tiles once). The build stops when a new spelling needs more.

## Hooks

| Address | Change | Why |
|---|---|---|
| `$C27DDE` `7DE3` `7E67` `7E73` `7EAC` `7EBF` `7F5A` `7F86` `7F9B` `803E` `8047` `8081` | bank `$C2` -> `$E0`, table at `$E00000` | commentary moved, room for 64 KB |
| `$C27FCB` -> `DrawLetter` | variable-width letter into a two-tile buffer (`$7F:6332`, kana tiles nobody copies), 1-2 tiles sent a frame | 14 cells hold about 26 letters |
| `$C27F74`, `$C27F79` | new line at pixel 128 instead of cell 14; clears only from pixel 130 | task variable `$2A` counts pixels now; 129 is "line 1 exactly full" (128 and the gap after the last letter), where a new line must not clear the box |
| `$C280DA` -> `ClearBox` | clears a line a frame (was a cell) | 16 cells a line |
| `$C27FC7` -> `ClearStarted` | asks again next frame when no task was free for the clear | the original typed on over the old text |
| `$C11324` | x of the box's 8th sprite 208 -> 224 | it lay on top of the 7th: the race box is 128 pixels wide now; the podium's has 7 sprites, 112 pixels |
| `$C25D0A` -> `EndingSheet` | sends the speaker's sheet of 58 tiles to VRAM `$0800` with the map rows | last staff roll: 4 lines of 104 pixels each for a win and for no win |
| `$C24ADC` `$C255BC` `$C255C2` `$C286EA` | roll addresses | rolls moved to `$C2:B000`, where the commentary was |
| `$C37C22` -> `GpName` | 12 ready-made tiles to VRAM `$5E00` (sprite tiles `$1E0`-`$1EB`) each frame | Grand Prix names |
| `$C2016E` `$C201CC` `$C23345` `$C233A7` (+6, +15) | kana offsets -> 0 | driver name strings are tile numbers |

## Old text (checked 2026-12-23)

- Japanese is still in the ROM at `$02:A800`-`E32F` (commentary; the rolls overwrote part of it), `$02:4D79`-`716B` and `$02:8C1F`-`8D38`
  (rolls, endings, epilogue) and `$03:917F`-`9292` (Grand Prix names). Nothing reads it: every `LDA long`, `PEA`, `LDA/LDX/LDY #` and
  indexed read of those places in the code banks is one of the hooks above. The one left, `LDA $9157,y` at `$C37C26`, sits behind the `JML` to `GpName`.
- `tests/test_extract.py` finds no other Japanese word (5+ kana) in the English ROM and none in its 372 blocks. Shorter words are not searched.
- No branch, `JMP` or `JSR` within 4 KB lands inside the three hooks that replace more than one instruction (`$C27FCB`, `$C280DA`, `$C37C22`).

## Limits for the text

`docs/boxes.tsv` has the measured width of every box; `tools/fit.py` checks each line and `tools/build.py` refuses a misfit.

- Commentary: `[n]` goes to line 2; before a third line there must be a `[wait n]` or `[clear]`. The box no longer wraps by itself.
- A `[var i base]` line is measured with the longest name of its table. A name on a line of its own is the safe layout.
- `endings.json`: 8 lines, no indents, no name: 4 for the driver who won, 4 for one who did not. The name comes from `driver_names_short`.
- `epilogue`, `staff_roll_jp`: lines are centred, unless they start with a space. The number of lines is fixed.
- The first three lines with text of `epilogue` are spoken in a strip at the end of the World round (`end_world`): 23 cells, not centred.
- `maps.json`: starts at the cell of the Japanese; `driver_file` names come from `driver_names.json`, their `en` is not read.
- Kana can no longer be shown: a line without English shows its id (`tools/marker.py`).
