-- Log every decompressor call ($00:AEB5) with its source block and destination, and every VRAM DMA that follows.
-- Tells which LZ block feeds which screen and VRAM address (docs/re/graphics.md).
--   emu.py ROM ... --script tools/debug/lzlog.lua
local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
L.on_exec(0x00AEB5, 0x00AEB5, function()
  local s = emu.getState()["cpu.sp"]  -- args pushed by the caller: source (24-bit) at S+4, destination at S+8
  L.log(string.format("f%d lz src=%02X%02X%02X off=%06X dst=%02X%02X%02X", L.frame, rd(s + 6), rd(s + 5), rd(s + 4),
    L.rom_off(rd(s + 6) << 16 | rd(s + 5) << 8 | rd(s + 4)), rd(s + 10), rd(s + 9), rd(s + 8)))
end)
L.on_write(0x420B, 0x420B, function(_, value)
  for ch = 0, 7 do
    local b = 0x4300 + ch * 16
    if value & (1 << ch) ~= 0 and rd(b + 1) == 0x18 then
      local src = rd(b + 4) << 16 | rd(b + 3) << 8 | rd(b + 2)
      L.log(string.format("f%d   vram=%04X src=%06X n=%04X", L.frame, emu.getState()["ppu.vramAddress"], src,
        rd(b + 6) << 8 | rd(b + 5)))
    end
  end
end)
