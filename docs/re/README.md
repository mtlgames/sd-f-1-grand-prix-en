# Reverse-engineering notes

One file per subsystem. Mark every finding with how far it is proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `engine.md` | the English version: hooks, fonts, where the data went, limits for the text | verified on screen, see `docs/boxes.tsv` |
| `text.md` | font and encoding, the eight kinds of text, commentary VM opcodes, control codes, pointer tables, text ranges | verified, bar the notes marked guess |
| `scenes.md` | the sequencer (every screen change), its lists and tables, setup variables, developer leftovers | verified |
| `compression.md` | the LZ format, where its blocks and callers are | verified |
| `memory-map.md` | SA-1 mapping, free ROM and WRAM | map verified, free WRAM a guess |
| `graphics.md` | every Japanese label drawn as tiles, and which block feeds which screen | survey done; rows marked "sweep" not seen on screen yet |

Tools: `tools/lz.py` (decompress, compress, scan), `tools/repack.py` (all LZ blocks and pointer tables out of and into the ROM), `tools/textfmt.py` (all text between ROM and `script/`), `tools/mapdump.py` (tilemap as text), `tools/debug/vmcover.py` (commentary scripts),
`tools/debug/textreads.lua` (who reads which text), `tools/debug/lzlog.lua` + `lzsum.py` (block to screen).
`tests/test_re.py` re-checks the main claims against the ROM.
