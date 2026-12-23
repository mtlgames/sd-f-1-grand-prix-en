# Text engines and text ranges

Offsets are ROM file offsets; `$C2:xxxx` = file `0x02xxxx` (see `memory-map.md`). All text code runs on the S-CPU.

## Font and encoding

**Verified** (LZ block + tilemap decoded to a known on-screen string).

- One 8x8 4bpp menu font, 256 tiles: LZ block `0082A0` (2-byte size header not part of the tiles when loaded to
  `$7F:4430`: tiles start at `$7F:4432`).
- Tile numbers: `$20-$5F` ASCII (capitals, digits, punctuation), `$60-$7E` a second ASCII set, `$80-$BF` katakana =
  JIS X 0201 code - $20, `$C0-$FF` hiragana = JIS X 0201 code + $20. `$BE`/`$BF` are the voicing marks, drawn as their own cell.
- 8-bit strings store **JIS X 0201 halfwidth katakana for both scripts**; an offset (+$20 hiragana, -$20 = `$FFE0`
  katakana) is added to codes >= $80. Codes below $80 are drawn as they are.
- Course and round select screens load LZ block `11DA13` over tiles `$00-$3F`: kanji `$10-$1F` =
  の万里長城香港富士火山地中海広場 (tops at tile - $10), 鈴鹿 = `$3A`,`$3F`, 日本南 = `$3B`,`$3C`,`$3D`.
  The Best Time screens use the same block for more than names: `'`, `.` and `0`-`9` come from the maps `11F2F6`, `11F387` and from the
  record printer `$C3:8B73` (digits only), so those 12 tiles must stay (`DRAWN` in `tools/english.py`). Verified in 13 scenes of the original.

## The eight kinds of text (the Japanese ROM; English version: `engine.md`)

| # | Text | Where | Engine |
|---|---|---|---|
| A | Race commentary, driver/team/item/course names used inside it | `0x02AAC0-0x02E32E`, pointers `0x02A800` (352 x 16-bit, bank $C2) | commentary VM, `$C2:7DD6-$81EA` |
| B | Staff roll (Japanese), staff roll (English), character endings, post-race note | streams at `0x024D79-0x0253A5`, `0x025633-0x025B0A`, `0x025D54-0x02716A`, `0x028C1F-0x028D37` | screen-text builder `$C2:01F8` / `$C2:01EB` |
| C | 10 backup-data errors, sample-cassette notice; in English already: region warning, two debug menus | `0x03D268-0x03DD73` (pointers `0x03DD74`, 10 x 16-bit), `0x0070AA-0x0071BD`; `0x004EFD-0x004FF8`, `0x0099D4-0x009AAB`, `0x00C731-0x00C7B7` | terminal printf `$00:A403` |
| D | Driver names, full (14 and a blank one) and short (14) | full `0x101C5E-0x101D2A`, pointers `0x101C40` (15 x 16-bit, bank $D0); short `0x101D47-0x101DA8`, pointers `0x101D2B` (14) | strings end in the two characters `\0`, as in C; full names read at `$C2:0152` (called for the licence card at `$C2:41E4`, and at `$C2:369C`, `$C2:36DB`) and `$C2:3329`, short ones at `$C2:01AD` (podium, from `$C2:731F`) and `$C2:338B` |
| E | Grand Prix names ('95 ブラジルGP...) | `0x03917F-0x039291`, 20 x 16-bit pointers at `0x039157` (read at `$C3:7C26`), no end code | `$C3:7C22` loop, 12 cells |
| F | Mode help, class results, file driver names, mode question, round and field names | tilemaps inside LZ blocks (list below) | none: whole screens as BG maps |
| H | Three lines of the challengers before the World round | `0x028491-0x0284EA` | words = addresses of font tiles, see below |
| G | Options, shop, title popup, race pause menus | letters in private tile sets | graphics, see `graphics.md` |

### A. Commentary VM - verified

`python -X utf8 tools/debug/vmcover.py` (exit 0) walks all 352 pointers and covers the whole range. The read probe
`tools/debug/textreads.lua` caught `$C2:7DE7` and the opcode handlers reading it in the attract race.

- A script is started by index. Its **first byte is a priority**: a higher one interrupts the line being shown.
- Fragments (names, numbers, some course comments) have no priority byte; op 08 calls them and op 09 returns.
- Opcodes (jump table `$C2:7E8C`), everything `>= $0B` is a character:

| Op | Args | Meaning |
|---|---|---|
| 00 | - | stop, leave the text up |
| 01 | n | clear the box and start script n (n = 1: idle; `$C2:7EAC`). Also stops the caller of a fragment |
| 02 | n | show face picture n (0-6 one commentator, 7-14 the other, 15+ both; from the compare values, not checked on screen) |
| 03 | lo hi | play sound `hi lo` (`03 7F nn` = voice sample nn, a spoken word that matches the text after it) |
| 04 | - | new line (go to cell 14; when already on line 2: clear) |
| 05 | n | wait n frames, then clear the box |
| 06 | lo hi | character offset for codes >= $80 (`20 00` hiragana, `E0 FF` katakana) |
| 07 | - | clear the box |
| 08 | n v | call script `variable[n] + v` as a fragment (n: slot at `$34,x`, e.g. a driver; v: base id of the table) |
| 09 | - | return from a fragment |
| 0A | a b | mouth animation: faces a and b alternate while text prints; `00 00` = off |

- Box: **2 lines of 14 cells**, one 8x8 4bpp tile per character per frame, DMA from `$7F:4432 + code * 32` to VRAM
  `$6400` + 16 words per cell (second line `$6500`). Cells 14-15 of each line (`$64E0`, `$65E0`) are not used by text.
  After cell 28 the engine waits 120 frames and clears. The tiles are written one at a time, so a VWF can draw there.
- Voicing marks `DE`/`DF`, `2C` and `A4` always get +$20, whatever the offset.
- Variables of op 08: slot 0 or 1 plus the base id of a table: 69 drivers with voice, 83 drivers, 97 items, 105 teams, 119 regions,
  125 Grand Prix, 145 courses, 226, 237 and 248 whole remarks, 175, 206 and 214 numbers, 191 shop parts. `tools/debug/textview.py --v0 n --v1 n` picks entry n.
- **To see a script on screen:** `python -X utf8 tools/debug/textview.py ROM --ids 300-310 --sheet`.
- Dead scripts nothing points to: `$B15C-$B1B7` (11th-14th place), `$BCA1-$BCC1`.
- Scripts share bytes: a pointer can land inside another script. Names with a voice sample (69-82, 206-213) end in the same name
  without it; 317 and 319 are the second halves of 316 and 318 (no priority byte: started as scripts they would read priority 10, `01 00` = stop; who
  uses them is not checked).
  `run_on` in `script/commentary.json` marks all 25; `textfmt.insert` keeps the sharing only while the bytes still match.
- Two pointer pairs share bytes across an end: scripts 65/66 (`$B4BF`) end with `01 06`, which are also the first two bytes of scripts 67/68
  (`$B4C3`: priority 1, then op 06). So 65/66 really go on to script 6; give each its own copy when text moves.

### B. Screen-text builder - verified (disassembly, all four streams walk to their end code)

Writes tile words to `$7F:0000`, 32 per row. `$01F8` clears first; `$01EB` appends from row $B4. Codes below $0F
(jump table `$C2:025D`): `00` next row and reset the offset, `01 lo hi` offset, `02` end, `03` + 4 bytes call a task,
`04 lo hi` attribute word ORed into each tile, `05` write $FF end marker and stop. Voicing marks sit on the row above the text
as spaces, so an English line can drop that row.

- `$4D79` staff roll in Japanese: after a class or the World GP is won (scene `end_class`).
- `$5633` staff roll in English, then `$5D54`, the 14 drivers' lines, in one scroll: the last ending (scene `end_staff`).
  Lines are laid out as name in columns 2-6 and speech from column 8.
- `$8C1F` epilogue text over the sky before that last staff roll (scene `end_note`).

### C. Terminal printf - verified (disassembly; warning and backup text decoded)

`PEA bank; PEA address; JSL $00:A403`. Draws into the map buffer `$7E:3426`, voicing marks one row up and one column left
by themselves. Escapes start with a real backslash (`$5C`, table `$00:A4A0`): `\0` end, `\n` new line, `\[r;cH` cursor,
`\[nm` colour, `\*` clear, `\)0` katakana, `\)1` hiragana, `\[0?` cursor off (guess).
Callers: `0023EF`, `004A12` (a task that takes the string's address), `004EC8` (warning), `007065` (sample cassette),
`03D0EF` (backup errors).

**Leftover debug menus** (nothing in the game starts them; the launcher runs from list `$01:AAE5`, see `scenes.md`): `0x0099D4` "PROGRAM CHECK SELECTOR" with branches
0 seqUser, 1 seqSample, 2 seqKaneda, 3 seqMiyoshi, 4 seqMasaaki; `0x00C731` "-MODE CWTDVR, -COURSE, -PLAYER1 MACHINE,
-PLAYER2 MACHINE", which looks like a race launcher. A pointer list to handlers follows the second.

### E. Grand Prix names - verified (read probe on the course select screen, `$C3:7C36`)

Up to 12 cells. Codes >= $80 are katakana with voicing marks in their own code; `00` = blank; codes `$01-$2F` are
two-row kanji tiles (`2B 2C` 日本, `2D` 南, `07 08` 富士), with the lower half at code + $10.

### F. Tilemap text in LZ blocks - verified (`tools/mapdump.py` prints them)

| Block | Screen | Notes |
|---|---|---|
| `14373E` | mode select help, 5 pages of 0x800 bytes | Crash Race, World GP, Time Attack, Dog Fight, VS Match |
| `106C0F` | Crash Race class result, 0x900 bytes | スーパーA to E class lines |
| `1127F7`, `112A1B` | file screen driver names, two palettes | 14 names, 7 columns x 2 rows. The screen loads `112A1B` (`$C3:96DA`); nothing in the ROM points to `1127F7` |
| `11EC23`, `11ECA1` | "which mode's records / which mode to play" | |
| `11EE73` `11EF35` `11EFE9` `11F08F` `11F126` `11F1CD` | round select: America, Asia, Europe, Africa, World, Paradise | 5 course names each |
| `11F25D` | field select (2P) | |

A bigram scan of every kana run in the ROM and in all 372 blocks found no other 8-bit or tilemap text.

### H. The challengers' lines - verified (seen in `end_first`, tiles found in VRAM, table read by `$C2:845F`)

Before the World round three challengers speak (`0x028491-0x0284EA`, `script/challenge.json`). Each letter is a word: the address of its
tile in the font's copy at `$7F:4432`; `$FFFF` ends a line. The code sends 8, 15 and 19 tiles to sprites (layouts `$02:A7D9`, `$02:A821`,
`$02:A8A8`), voicing marks as letters of their own. A byte or tile scan cannot see this form; a sweep of the ROM for words `base + 32 * kana`,
with every place the font is unpacked to as base, found no others.

## Widths

`docs/boxes.tsv` (measured), rules in `engine.md`.
