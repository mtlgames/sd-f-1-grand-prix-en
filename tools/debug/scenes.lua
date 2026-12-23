-- The scenes of warp.lua; tools/debug/scenes.tsv has each one's proof flag and length in frames.
-- go = the sequencer list to start with (docs/re/scenes.md); init = the game's own RAM setup lists to run first;
-- set = setup variables; menu = the table that must be current at the end.
-- By request (list or table address): keys = presses to queue, at = writes, after = writes n frames later,
-- swap = another list to run instead. hold = writes repeated every frame, exec = writes whenever an address runs.
-- mash = a button pressed over and over until `stop` is requested.
local NONE = 0xFFFF
-- VS Match's second variant has four drivers a side: 1P $9C30, 34, 38, 3C; 2P $9C32, 36, 3A, 3E
local TEAMS = { [0x7E9C34] = 2, [0x7E9C36] = 3, [0x7E9C38] = 4, [0x7E9C3A] = 5, [0x7E9C3C] = 6, [0x7E9C3E] = 7 }
local DOG = { 0xA76E, 0xA65D, 0xA5CB }  -- setup lists for a dog fight: the last one holds its clock

-- Final standings, as the game sorts them from the points before a podium: driver (i + first) % 14 in place i
local function standings(t, first)
  for i = 0, 13 do t[0x7E9E1E + 2 * i] = (i + first) % 14 end
  return t
end
local function crash(t)  -- Crash Race: class 0-5 = America, Asia, Europe, Africa, World, Paradise, 5 courses each
  t.p1, t.p2, t.mode, t.class = t.p1 or 0, t.p2 or NONE, 0, t.class or 0
  t.course = t.course or 0x20 + 5 * t.class
  return t
end
local function gp(t)  -- World GP: class and course are both the round, 0-15
  t.p1, t.p2, t.mode, t.class = t.p1 or 0, t.p2 or NONE, 1, t.class or 0
  t.course = t.course or t.class
  return t
end
local function other(mode, t)  -- 2 Time Attack, 3 Dog Fight, 4 and 5 VS Match
  t.p1, t.p2, t.mode, t.class, t.course = t.p1 or 0, mode == 2 and NONE or t.p2 or 1, mode, 0, t.course or 0
  return t
end
-- Player 1 crosses the line with this lap time (hundredths, seconds, minutes; the better of the two counts).
-- Works only once the race has started: 1200 frames after the fade-in is safe.
local function finish(min, sec)
  return { [0x69ED] = sec << 8, [0x69EF] = min, [0x69F5] = sec << 8, [0x69F7] = min,
    [0x6A26] = function(v) return v | 0x1000 end }
end
local OK = "4 b;176 -"
local function presses(first, ...) return first .. " -;" .. table.concat({ ... }, ";") end

-- Fade-in requests of the race lists: qualifying, race, dog fight
local QUALI, RACE, FIGHT = 0xA9B1, 0xA9E5, 0xA927
local PAUSE = "500 -;6 start;200 -"

local S = {
  -- boot and title
  logo_video = { go = 0x9B04, menu = 0xC7BA },
  logo_fuji = { go = 0x9B04, menu = 0xC7BA },
  title = { go = 0x9B59, menu = 0xC7CA },
  title_menu = { go = 0x9B59, menu = 0xC7CE, keys = { [0xC7CA] = "120 -;6 start" } },
  demo = { go = 0x9B77, menu = 0xC6D2 },
  best_time = { go = 0x9C4E, menu = 0xC8A2 },
  best_time_1 = { go = 0x9C4E, menu = 0xC8A2, keys = { [0xC8A2] = presses(150, "4 b") } },
  best_time_2 = { go = 0x9C4E, menu = 0xC8A2, keys = { [0xC8A2] = presses(150, "4 down;45 -", "4 b") } },
  options = { go = 0x9BFF, menu = 0xC7D2 },
  the_end = { go = 0x9C30, menu = 0xC88A },
  sample = { go = 0x9864 },  -- developers' leftover notice, never shown by the game

  -- menus
  mode_crash = { go = 0x9C8B, menu = 0xC7D6 },
  mode_gp = { go = 0x9C8B, menu = 0xC7D6, keys = { [0xC7D6] = "120 -;4 right" } },
  mode_time = { go = 0x9C8B, menu = 0xC7D6, keys = { [0xC7D6] = "120 -;4 right;45 -;4 right" } },
  mode_dog = { go = 0x9CDB, menu = 0xC7DA, keys = { [0xC7DA] = "120 -;4 right;45 -;4 right" } },
  mode_vs = { go = 0x9CDB, menu = 0xC7DA, keys = { [0xC7DA] = "120 -;4 right;45 -;4 right;45 -;4 right" } },
  files = { go = 0x9E42, menu = 0xC8A6 },
  player_1p = { go = 0x9E66, menu = 0xC88E },
  player_2p = { go = 0x9ED2, menu = 0xC896 },
  save_menu = { go = 0xA051, set = crash { class = 2 }, menu = 0xC8AA },
  save_slots = { go = 0xA051, set = crash { class = 2, p1 = 3, p2 = 6 }, menu = 0xC8AA, keys = { [0xC8AA] = presses(120, OK) } },
  save_ok = { go = 0xA051, set = crash { class = 2, p1 = 3, p2 = 6 }, menu = 0xC8AA, keys = { [0xC8AA] = presses(120, OK, OK) } },
  time_course = { go = 0x9D43, set = other(2, {}), menu = 0xC89E },
  time_course_1 = { go = 0x9D43, set = other(2, {}), menu = 0xC89E, keys = { [0xC89E] = presses(150, "4 b") } },
  time_course_2 = { go = 0x9D43, set = other(2, {}), menu = 0xC89E, keys = { [0xC89E] = presses(150, "4 down;45 -", "4 b") } },
  shop_1p = { go = 0xA08D, set = crash { money1 = 5000 }, menu = 0xC7E4 },
  shop_hello = { go = 0xA08D, set = crash { money1 = 5000 }, menu = 0xC7E4 },  -- same, while the welcome bubble is up
  shop_2p = { go = 0xA08D, set = crash { p1 = 3, p2 = 6, money1 = 5000, money2 = 9999 }, menu = 0xC7E8, keys = { [0xC7E4] = "120 -" }, mash = "start" },

  -- races
  race_crash = { go = 0xA0C3, set = crash {}, menu = 0xC6E0 },
  race_gp = { go = 0xA2CB, set = gp {}, menu = 0xC6E0 },
  qualify = { go = 0xA267, set = gp {}, menu = 0xC6DC },
  grid = { go = 0xA267, set = gp {}, menu = 0xC802, after = { [QUALI] = { 300, finish(1, 10) } },
    at = { [0xA276] = finish(0, 10) }, mash = "b", stop = 0xA276 },
  grid_out = { go = 0xA267, set = gp {}, menu = 0xC808, after = { [QUALI] = { 300, finish(9, 10) } }, mash = "b", stop = 0xA276 },
  pause_1p = { go = 0xA0C3, set = crash {}, menu = 0xC6E0, keys = { [RACE] = PAUSE } },
  pause_time = { go = 0x9D61, set = other(2, {}), menu = 0xC6E0, keys = { [RACE] = PAUSE } },
  pause_dog = { go = 0xA3FC, init = DOG, set = other(3, {}), menu = 0xC6D8, keys = { [FIGHT] = PAUSE } },
  pause_vs = { go = 0xA468, set = other(4, {}), menu = 0xC6E0, keys = { [RACE] = PAUSE } },
  time_result = { go = 0x9D61, set = other(2, {}), menu = 0xC6E4, after = { [RACE] = { 500, finish(1, 10) } }, mash = "b", stop = 0x9DBF },
  time_menu = { go = 0x9DDE, set = other(2, {}), menu = 0xC844 },
  result = { go = 0xA0E8, set = crash {}, menu = 0xC7EC },
  ranking = { go = 0xA0E8, set = crash {}, menu = 0xC7EC, keys = { [0xC7EC] = presses(120, OK) } },

  -- two players
  field = { go = 0xA3DE, set = other(3, {}), menu = 0xC7F0 },
  vs_setup = { go = 0xA44A, set = other(4, {}), menu = 0xC7F4 },
  vs_result = { go = 0xA504, set = other(4, {}), menu = 0xC8AE },
  vs_menu = { go = 0xA53B, set = other(4, {}), menu = 0xC7F8 },
  vs2_setup = { go = 0xA4B6, set = other(5, TEAMS), menu = 0xC7F4 },
  vs2_result = { go = 0xA504, set = other(5, TEAMS), menu = 0xC8AE },  -- eight portraits: more video memory in use than vs_result
  vs2_menu = { go = 0xA53B, set = other(5, TEAMS), menu = 0xC7F8 },
  dog_menu = { go = 0xA53B, init = DOG, set = other(3, {}), menu = 0xC7F8 },

  -- class results and endings, each through its podium. The lists are the answers 1, 3-6 after a class (table C5E6)
  -- and the World GP's two (C63E).
  podium = { go = 0xA039, set = standings(crash { class = 1 }, 0), menu = 0xC80E },
  podium_b = { go = 0xA039, set = standings(crash { class = 1 }, 5), menu = 0xC80E },
  podium_c = { go = 0xA039, set = standings(crash { class = 1 }, 10), menu = 0xC80E },
  gp_podium = { go = 0xA36B, set = standings(gp { class = 15 }, 3), menu = 0xC82A },
  gp_licence = { go = 0xB452, set = gp { class = 15 } },
  crash_licence = { go = 0xB452, set = crash { class = 3 } },  -- the class comment slides in under the card
  field_select = { go = 0x9D43, init = DOG, set = other(3, {}), menu = 0xC89E },
  end_class = { go = 0xB1B4, set = crash { class = 3 }, menu = 0xC82C },  -- staff roll in Japanese
  end_first = { go = 0x9FF1, set = standings(crash { class = 3 }, 0), menu = 0xC830, mash = "b", stop = 0xC830 },
  end_world = { go = 0xA009, set = standings(crash { class = 4 }, 0), menu = 0xC834, mash = "b", stop = 0xC834 },
  end_paradise = { go = 0xA021, set = standings(crash { class = 5 }, 0), menu = 0xC838, mash = "b", stop = 0xC838 },
  end_note = { go = 0xB3F7, set = crash { class = 5 }, menu = 0xC83A },
  end_staff = { go = 0xB431, set = standings(crash { class = 5 }, 0), menu = 0xC83C },  -- staff roll in English; the 14 drivers' thanks, 420 frames each, the player's last
  -- the same, but whoever is thanking is the champion: $C2:5CD3 compares the speaker with the first place
  end_staff_won = { go = 0xB431, set = standings(crash { class = 5 }, 0), menu = 0xC83C,
    exec = { [0xC25CD3] = { [0x7E9E1E] = function() return emu.getState()["cpu.a"] & 0xFF end } } },
}
-- file load, copy and erase, with a file to show: save in slot 1 first, then back to the file menu, n rows down
for i, n in ipairs { "load", "copy", "erase" } do
  local down = presses(150, table.unpack({ "4 down;45 -", "4 down;45 -", "4 down;45 -" }, 1, i))
  S["file_" .. n] = { go = 0xA051, set = crash { class = 2, p1 = 3, p2 = 6 }, menu = 0xC8A6, swap = { [0x9F1A] = 0x9E42 },
    keys = { [0xC8AA] = presses(120, OK, OK, OK),[0xC8A6] = down .. ";" .. OK .. ";4 b" } }  -- ends on the slot's page; one more b does it
end
-- the list of saved files with the drivers' names, one key press before file_load
S.file_list = { go = S.file_load.go, set = S.file_load.set, menu = 0xC8A6, swap = S.file_load.swap,
  keys = { [0xC8AA] = S.file_load.keys[0xC8AA], [0xC8A6] = presses(150, "4 down;45 -", OK) } }
-- the six pages of round select, one per class
for i, n in ipairs { "america", "asia", "europe", "africa", "world", "paradise" } do
  -- the screen opens on the first class not won yet; bits 6 and 7 add World and Paradise
  S["round_" .. n] = { go = 0x9F1A, set = crash { class = i - 1, won = ({ 0, 1, 3, 7, 0x4F, 0xCF })[i] }, menu = 0xC89E }
end
-- all 20 names of the World GP's course select, one after the other: row by row, right then left
do
  local row = { ("4 right;100 -;"):rep(3), ("4 left;100 -;"):rep(3) }  -- the name slides in, then stays
  S.gp_names = { go = 0x9D43, set = other(2, {}), menu = 0xC89E,
    keys = { [0xC89E] = presses(150, "4 b;190 -", (row[1] .. "4 down;100 -;" .. row[2] .. "4 down;100 -;"):rep(2) .. row[1] .. "100 -") } }
end
-- the assistant's goodbye: the shop opens with the cursor on EXIT
S.shop_bye = { go = 0xA08D, set = crash { money1 = 5000 }, menu = 0xC7E4, keys = { [0xC7E4] = "250 -;4 b" } }
-- the licence card with the comments for Super A to D (crash_licence has E's): points, wins, two more counts that must be 0,
-- where $C2:469A compares them with its table at $C2:472D
for i, t in ipairs { { "s", 300, 24 }, { "a", 200, 12 }, { "b", 150, 4 }, { "c", 90, 0 }, { "d", 40, 0 } } do
  -- without the player in the standings the card loads a picture for a rank that doesn't exist: garbage, in the original too
  S["licence_" .. t[1]] = { go = 0xB452, set = standings(crash { class = 3, p1 = i }, i),
    exec = { [0xC2469A] = { [0x7EA122] = t[2], [0x7EA124] = t[3], [0x7EA12A] = 0, [0x7EA12C] = 0 } } }
end
-- the ten backup-data errors: at the end of the boot check ($C3:D0CE) $00 = message, $02 = how many blocks were bad
-- (no `go`: the screen comes before the first list)
for i = 0, 9 do
  S["backup_" .. i] = { menu = 0xC886, exec = { [0xC3D0CE] = { [0x00] = i, [0x02] = 1 } } }
end
return S
