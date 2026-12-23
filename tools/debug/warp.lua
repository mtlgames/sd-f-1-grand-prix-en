-- Debug warp: from a cold boot, land on any scene by name. The game asks its sequencer for every next screen through
-- $00:AE34 (docs/re/scenes.md); this rewrites those requests, writes the setup the skipped menus would have made, and
-- plays the scene's own key presses. The scenes are in tools/debug/scenes.lua.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='mode_1p'" --frames 900 --sheet
--   --var VERBOSE=1 logs every request, --var DRIVER=n (0-13) and CLASS=n (0-5), COURSE=n override the scene's own setup,
--   --var "POKE='7E9C44*14=270F,...'" writes 14 words of $270F from $7E:9C44 on (after the setup)
--   scene_states.py regen also passes SCENE_FLAG/SCENE_VAL (the RAM byte proving the scene is reached): this logs
--   "SCENE_OK <scene>" / "SCENE_FAIL <scene>" each time that check flips, and the last line must be SCENE_OK.
local MEM = emu.memType.snesMemory
local function peek(a) return emu.read(a, MEM) end
local function rw(a) return emu.read16(a, MEM) end
local function ww(a, v) emu.write16(a, v, MEM) end

local BOOT = 0x9B04    -- the first list after the hardware setup: replaced to skip the logos and the title
local MENU = 0x7E06FB  -- the sequencer task's current table: one per screen

-- Setup variables (docs/re/scenes.md), names used by scenes.lua
local VARS = { p1 = 0x7E9C30, p2 = 0x7E9C32, class = 0x7E9C2C, course = 0x0069CC, mode = 0x0069CA, won = 0x7E9C2E,
  money1 = 0x7E9C40, money2 = 0x7E9C42 }

local sc = {}
if SCENE and SCENE ~= "" then
  sc = dofile(ROOT .. "tools/debug/scenes.lua")[SCENE] or error("warp.lua: no scene " .. tostring(SCENE))
end

-- Run one of the game's own RAM setup lists (task $00:CD6A): entries of length, 24-bit address, data; length 0 ends.
local function init(list)
  local p = 0x010000 + list
  while peek(p) ~= 0 do
    local n, dst = peek(p), rw(p + 1) | peek(p + 3) << 16
    for i = 0, n - 1 do emu.write(dst + i, peek(p + 4 + i), MEM) end
    p = p + 4 + n
  end
end

local function press(keys)
  for n, spec in keys:gmatch("(%d+)%s+([%w%+%-]+)") do L.press(spec, tonumber(n)) end
end

local function setvars(t)
  for k, v in pairs(t) do
    local a = VARS[k] or k
    ww(a, type(v) == "function" and v(rw(a)) or v)
  end
end
local timed = {}  -- { frame, writes } of the `after` entries whose request came

local warped = sc.go == nil
local mashing = sc.mash ~= nil
L.on_exec(0x00AE34, 0x00AE34, function()
  local s = emu.getState()["cpu.sp"]
  local to = rw(s + 6)
  if to == BOOT and not warped then
    warped = true
    for _, l in ipairs(sc.init or { 0xA76E, 0xA65D }) do init(l) end
    if sc.set then setvars(sc.set) end
    if DRIVER then ww(VARS.p1, DRIVER) end
    if CLASS then ww(VARS.class, CLASS) end
    if COURSE then ww(VARS.course, COURSE) end
    for a, n, v in (POKE or ""):gmatch("(%x+)%*(%d+)=(%x+)") do  -- n words from address a on
      for i = 0, tonumber(n) - 1 do ww(tonumber(a, 16) + 2 * i, tonumber(v, 16)) end
    end
    ww(s + 6, sc.go)
    ww(s + 8, 0)
    L.log(string.format("WARP %s frame %d list %04X", SCENE, L.frame, sc.go))
  end
  local new = warped and sc.swap and sc.swap[to]
  if new then
    ww(s + 6, new)
    ww(s + 8, 0)
  end
  if VERBOSE then L.log(string.format("f%d request %04X kind %d", L.frame, rw(s + 6), rw(s + 8))) end
  if sc.at and sc.at[to] then setvars(sc.at[to]) end
  local af = sc.after and sc.after[to]
  if af then timed[#timed + 1] = { L.frame + af[1], af[2] } end
  if sc.keys and sc.keys[to] then press(sc.keys[to]) end
  if to == sc.stop then mashing = false end
end)

for a, t in pairs(sc.exec or {}) do L.on_exec(a, a, function() setvars(t) end) end

local last
L.on_frame(function(n)
  if mashing and warped and L.route_done() then press("4 " .. sc.mash .. ";90 -") end
  for _, t in ipairs(timed) do if t[1] == n then setvars(t[2]) end end
  if sc.hold and warped then setvars(sc.hold) end
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL and (not sc.menu or rw(MENU) == sc.menu)
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
