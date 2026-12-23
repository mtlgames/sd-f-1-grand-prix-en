-- For tools/tour.py: at every frame of SHOTS, dump video memory as v<frame>.vram.bin (what the tilemap text is looked for in).
local at = {}
for _, f in ipairs(SHOTS) do at[f] = true end
L.on_frame(function(n) if at[n] then L.dump_ppu(string.format("v%06d", n)) end end)
