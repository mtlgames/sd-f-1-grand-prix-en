-- Log which code reads which text range, on both CPUs (S-CPU and SA-1). One line per (cpu, PC, 256-byte ROM page).
--   emu.py ROM ... --script tools/debug/textreads.lua [--var TR_LO=0x24C00 --var TR_HI=0x2E200] [--var TR_FROM=1900]
-- Ranges are ROM file offsets; the default covers every known text block (docs/re/text.md).
local ranges = TR_LO and { { TR_LO, TR_HI } }
  or { { 0x24C00, 0x271A0 }, { 0x28C00, 0x28D30 }, { 0x2AA00, 0x2E200 }, { 0x39160, 0x392A0 }, { 0x3D240, 0x3DE00 }, { 0x101C00, 0x101E00 } }
local seen = {}
local function add(name, cpu, pre)
  for _, r in ipairs(ranges) do
    emu.addMemoryCallback(L.safe(function(off, value)
      if L.frame < (TR_FROM or 0) or seen[cpu .. ":" .. off] then return end
      seen[cpu .. ":" .. off] = true  -- getState is slow: look at each byte once per CPU
      local s = emu.getState()
      local pc = (s[pre .. "k"] << 16) | s[pre .. "pc"]
      local key = pc << 16 | off >> 8
      if seen[key] then return end
      seen[key] = true
      L.log(string.format("f%d %s pc=%06X off=%06X val=%02X A=%04X X=%04X Y=%04X DB=%02X D=%04X", L.frame, name, pc,
        off, value, s[pre .. "a"], s[pre .. "x"], s[pre .. "y"], s[pre .. "dbr"], s[pre .. "d"]))
    end), emu.callbackType.read, r[1], r[2] - 1, cpu, emu.memType.snesPrgRom)
  end
end
add("snes", emu.cpuType.snes, "cpu.")
add("sa1", emu.cpuType.sa1, "cart.coprocessor.cpu.")
