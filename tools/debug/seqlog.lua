-- Log every scene list the sequencer starts ($00:AC89) and every scene-change request ($00:AE34): the game's own
-- names for its screens (docs/re/scenes.md).
--   emu.py ROM ... --script tools/debug/seqlog.lua
local function rw(a) return emu.read16(a, emu.memType.snesMemory) end
L.on_exec(0x00AC89, 0x00AC89, function()
  local s = emu.getState()["cpu.sp"]
  L.log(string.format("f%d list %02X:%04X group=%04X task=%04X", L.frame, rw(s + 8) & 0xFF, rw(s + 6), rw(s + 4), rw(0x93)))
end)
L.on_exec(0x00AE34, 0x00AE34, function()
  local s = emu.getState()["cpu.sp"]
  L.log(string.format("f%d seq to=%04X kind=%d handle=%04X", L.frame, rw(s + 6), rw(s + 8), rw(s + 4)))
end)
