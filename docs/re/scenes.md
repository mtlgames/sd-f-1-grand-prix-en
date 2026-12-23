# Screen flow: the sequencer

**Verified** unless marked: `tools/debug/warp.lua` drives every screen through it, `tools/debug/seqlog.lua` logs it.

- One task (the sequencer, `$06EB`) runs the whole game as **scene lists** in bank `$01`. Boot list `$9580`.
- List = 6-byte entries (24-bit handler, 24-bit parameter), end `FF FF FF`. Each entry becomes a task (`$00:AC89` starts a list).
- Table = 16-bit list addresses. `python -X utf8 tools/debug/scenelists.py` prints all tables and lists (643).
- Every change of screen is a call of **`$00:AE34`** (stack: handle, target, kind): kind 0 = go to list; 1 = this screen's
  table; 2 = the screen's answer (low byte: entry of its table to run, high byte: result); 3 = pick a list from a table by that result.
- A screen ends itself with `PEA $rree; JSL $00:BC8A` (result, entry), which becomes a kind 2 request.
- The current table is at `$7E:06FB` (word): one value per screen. That is the warp's proof flag.

| Handler | Meaning | Handler | Meaning |
|---|---|---|---|
| `00BE16` | go to list | `00CBB5` | call the routine in the parameter |
| `00BDAF` | same, once all other tasks ended | `00CD6A` | copy a RAM setup list: length, 24-bit address, data; 0 ends |
| `00BDE1` | after n frames go to list (parameter: frames, list) | `00975D` | sound command |
| `00BE9D` | run what follows as a sub-flow, then this list | `00CCDF` | fade |
| `00BE43` | this screen's table | `00BEFC` | end of sub-flow |
| `00BE70` | pick from a table by the result | others | the screen's own code |

## Setup variables

| Address | Meaning |
|---|---|
| `$69CA` | mode: 0 Crash Race, 1 World GP, 2 Time Attack, 3 Dog Fight, 4 VS Match, 5 VS Match with four drivers a side (`$9C30`-`$9C3E`, 1P and 2P in turn), 6 attract demo |
| `$69CC` | course: World GP 0-15; Crash Race `$20` + 5 x class + round |
| `$7E:9C2C` | Crash Race class 0-5 (America, Asia, Europe, Africa, World, Paradise); World GP round 0-15 |
| `$7E:9C2E` | Crash Race: bits 0-3 America to Africa won (round select opens on the first one not won), bits 6 and 7 World and Paradise unlocked (`$C3:7590`) |
| `$7E:9C30`, `$9C32` | driver of player 1, player 2 (0-13, `$FFFF` none) |
| `$7E:9C40`, `$9C42` | money; `$9C44` + 2 x driver: everyone's money |
| `$7E:9C60` | points: World GP + driver; Crash Race + 14 x class + driver |
| `$7E:9CB4`, `$9CD2` | each course's finishing place of player 1, 2, one byte per course (from 0; `$FF`: 8 and up; written at `$C3:DD8B`) |
| `$7E:9CF0`, `$9CF2` | grid place of player 1, 2 (8 and up: did not qualify); `$9CF4` drivers in grid order |
| `$7E:9E1E` | final standings for the podium: driver of each place, one word each (sorted from the points at `$C4:EE7D`) |
| `$69CE` | laps; `$69ED`-`$69EF`, `$69F5`-`$69F7` lap times (hundredths, seconds, minutes) |
| `$6A26`, `$6ACC` | state bits of car 1, car 2: `$1000` finished (the CPU then drives on, B skips to the result), `$8000` wrecked. In a warped race the CPU drives from the start and `$1000` ends nothing: play races from the menus (`tools/debug/cheat.lua`) |
| `$9E`, `$A0` | the pads, filled from `$4218`/`$421A` at `$00:BFCE` (bits stay until the game takes them) |
| `$6002`-`$601D` | options in battery RAM: button setup, `$6016` game level, `$601A`/`$601C` what is unlocked |
| `$6200` (`$2D0` bytes), `$64D4`, `$65A8`, `$667C`... (`$D2` each) | records (24 bytes a race: five best times and the fastest lap, 4 bytes each; Crash Race records at `$6020`), save files; the checksum is the word before (`$00:B8E0`, check at `$C3:CF6A`) |

## Developer leftovers

The selector (list `$9969`, table `C550`) picks between the real game and three developers' own flows. Nothing starts it.
Useful ones: `$AAE5` race launcher (MODE / COURSE / MACHINE), `$9864` sample cassette notice, `$B50A` (endings one after
the other), `$BB6B` (every course's result).
