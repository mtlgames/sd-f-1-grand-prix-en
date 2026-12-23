-- Playtest cheats, for a session that starts from the game's own menus (a warped race has no human driver):
--   play.py SESSION --rom ROM --script tools/debug/cheat.lua [--var PAD2=1] [--var "POKE='7E9C2E=0007,...'"]
-- L+R+Select in a race or in qualifying: player 1 crosses the line now, with a 10-second lap. Needs the race to have started.
--   The others who crossed before are still ahead. Afterwards the kart drives itself; B skips to the result.
-- PAD2=1: headless Mesen has no second pad, so a press with Select held goes to player 2 instead ("select+b", "select+left").
-- POKE: words written on every step (to pin money or won rounds).
local MEM = emu.memType.snesMemory
local function rw(a) return emu.read16(a, MEM) end
local function ww(a, v) emu.write16(a, v, MEM) end
local RACING = { [0xC6E0] = true, [0xC6DC] = true }  -- the sequencer's table during a race, qualifying (warp.lua, MENU)
local BITS = { b = 0x8000, y = 0x4000, start = 0x1000, up = 0x0800, down = 0x0400, left = 0x0200, right = 0x0100,
  a = 0x80, x = 0x40, l = 0x20, r = 0x10 }

L.on_frame(function(n)
  if n == 1 then
    for a, v in (POKE or ""):gmatch("(%x+)=(%x+)") do ww(tonumber(a, 16), tonumber(v, 16)) end
  end
  local pad = emu.getInput(0)
  if pad.l and pad.r and pad.select and RACING[rw(0x7E06FB)] then
    for _, a in ipairs { 0x69ED, 0x69F5 } do  -- lap times: hundredths, seconds, minutes (docs/re/scenes.md)
      ww(a, 10 << 8)
      ww(a + 2, 0)
    end
    ww(0x6A26, rw(0x6A26) | 0x1000)
    L.log("CHEAT finish, frame " .. n)
  end
end)

if PAD2 then
  -- $00:BFCE copies both pads into $9E and $A0 (TSB: bits stay until the game takes them)
  L.on_exec(0x00BFD8, 0x00BFD8, function()
    local pad = emu.getInput(0)
    if not pad.select then return end
    local mask = 0
    for k, v in pairs(BITS) do if pad[k] then mask = mask | v end end
    ww(0x9E, rw(0x9E) & ~(mask | 0x2000) & 0xFFFF)
    ww(0xA0, rw(0xA0) | mask)
  end)
end
