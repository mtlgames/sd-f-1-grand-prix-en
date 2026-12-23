-- Commentary string viewer: in any race with the commentators, play the scripts of VIEW one after another through the
-- game's own box, whatever the race does. Run by tools/debug/textview.py on top of warp.lua:
--   emu.py ROM --out D --script tools/debug/warp.lua --var "SCENE='race_crash'" --script tools/debug/textview.lua
--     --var "VIEW='2,3,40,297:5:3'" --frames 30000
-- 297:5:3 = script 297 with name 5 for its variable 0 and 3 for variable 1: entry n of whatever table it uses (op 08).
-- Shots: t<id>_<v0>_<v1>_<page>.png just before the box is cleared. Log: "SCRIPT <id:v0:v1>" at each start, "VIEW DONE".
-- The commentator task (X = $93, docs/re/text.md part A): $10 = script asked for, $12 = script running, $16 = its
-- priority, $2C = frames left of an op 05 wait.
local MEM = emu.memType.snesMemory
local function rw(a) return emu.read16(a, MEM) end
local function ww(a, v) emu.write16(a, v, MEM) end
local CLEAR = { 1, 0, 0 }  -- the game's own "clear the box and idle" script

local views = {}
for item in VIEW:gmatch("[%d:]+") do
  local id, v0, v1 = item:match("(%d+):?(%d*):?(%d*)")
  views[#views + 1] = { tonumber(id), tonumber(v0) or 0, tonumber(v1) or 0 }
end
local at, now, page, texted = 0, nil, 0, false

local function shot()
  if now and now ~= CLEAR and texted then
    L.shot(string.format("t%03d_%02d_%02d_%d.png", now[1], now[2], now[3], page))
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
  elseif at < #views then
    at, page = at + 1, 0
    now = views[at]
    L.log("SCRIPT " .. table.concat(now, ":"))
  else
    L.log("VIEW DONE")
    ww(x + 0x10, 0)
    return L.stop()
  end
  ww(x + 0x16, 0)
  ww(x + 0x10, now[1])
end)
L.on_exec(0xC27E4C, 0xC27E4C, function()  -- every step of a script
  local x = rw(0x93)
  -- the two variables of op 08 (driver, course, place...): the race's own values don't fit every script
  ww(x + 0x34, now and now[2] or 0)
  ww(x + 0x36, now and now[3] or 0)
  -- shorten waits: the text is complete
  if rw(x + 0x2C) > 6 then ww(x + 0x2C, 6) end
end)
L.on_exec(0xC27FCB, 0xC27FCB, function() texted = true end)  -- a character is drawn
L.on_exec(0xC280CD, 0xC280CD, shot)  -- the box is about to be cleared
