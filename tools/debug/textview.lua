-- Commentary string viewer: in any race with the commentators, play script ids VIEW_FROM..VIEW_TO one after another
-- through the game's own box, whatever the race does. Run by tools/debug/textview.py on top of warp.lua:
--   emu.py ROM --out D --script tools/debug/warp.lua --var "SCENE='race_crash'" --script tools/debug/textview.lua
--     --var "VIEW='2,3,40'" --frames 30000
-- V0, V1 (default 0) = the names to insert: entry n of whatever table a script uses (op 08).
-- Shots: t<id>_<page>.png just before the box is cleared. Log: "TEXT <hex id>" at each start, "VIEW DONE" at the end.
-- The commentator task (X = $93, docs/re/text.md part A): $10 = script asked for, $12 = script running, $16 = its
-- priority, $2C = frames left of an op 05 wait.
local MEM = emu.memType.snesMemory
local function rw(a) return emu.read16(a, MEM) end
local function ww(a, v) emu.write16(a, v, MEM) end
local CLEAR = 1  -- the game's own "clear the box and idle" script

local ids = {}
for n in VIEW:gmatch("%d+") do ids[#ids + 1] = tonumber(n) end
local at, now, page, texted = 0, nil, 0, false

local function shot()
  if now and now ~= CLEAR and texted then
    L.shot(string.format("t%03d_%d.png", now, page))
    page, texted = page + 1, false
  end
end

-- once per frame, before the engine looks for a request
L.on_exec(0xC27DBE, 0xC27DBE, function()
  local x = rw(0x93)
  if rw(x + 0x12) ~= 0 then return ww(x + 0x10, 0) end  -- running: drop what the race asks for
  if now ~= CLEAR and at > 0 then  -- ended: op 00 leaves its text up, so clear before the next one
    shot()
    now = CLEAR
  elseif at < #ids then
    at, page = at + 1, 0
    now = ids[at]
    L.log(string.format("TEXT %X", now))
  else
    L.log("VIEW DONE")
    ww(x + 0x10, 0)
    return L.stop()
  end
  ww(x + 0x16, 0)
  ww(x + 0x10, now)
end)
L.on_exec(0xC27E4C, 0xC27E4C, function()  -- every step of a script
  local x = rw(0x93)
  -- the two variables of op 08 (driver, course, place...): the race's own values don't fit every script
  ww(x + 0x34, V0 or 0)
  ww(x + 0x36, V1 or 0)
  -- shorten waits: the text is complete
  if rw(x + 0x2C) > 6 then ww(x + 0x2C, 6) end
end)
L.on_exec(0xC27FCB, 0xC27FCB, function() texted = true end)  -- a character is drawn
L.on_exec(0xC280CD, 0xC280CD, shot)  -- the box is about to be cleared
