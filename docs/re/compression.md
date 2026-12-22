# Compression

One LZ format for graphics, tilemaps and course data. Decompressor `$00:AEB5`, codec `tools/lz.py`.

**Verified**: `tools/lz.py scan` decompresses 372 blocks to their end code with the control stream ending where the data stream
starts, and all 172 call sites that push a fixed address push the start of one of them (`tests/test_re.py`).
`lz.compress` packs all 372 again to the same bytes (`tests/test_identity.py`).

- Call: push destination (24-bit), source (24-bit), `JSL $00:AEB5`. Returns the end of the output.
- Header, 5 bytes: `u16` control stream offset, `u8` 0, `u16` data stream offset, both from the block start. A third byte other
  than 0 is a bank, and the two words are then addresses in it (in the code, no such block found).
- Byte 5 is padding, so the control stream starts at 6. Its bits are read from big-endian 16-bit words, high bit first. When the
  last byte would hold no used bit it is not stored, and the word then ends in the data stream's first byte.

| Bits | Data | Meaning |
|---|---|---|
| `1` | byte | literal |
| `0 0 a b` | byte d | copy (ab + 2) bytes from `256 - d` back |
| `0 1` | word w, top 3 bits not 0 | copy (w >> 13) + 2 bytes from `0x2000 - (w & 0x1FFF)` back |
| `0 1` | word w, top 3 bits 0, byte n | copy n + 1 bytes, same distance; n = 0 ends the block |

- How the original packer chose: at each byte the longest copy, the nearest one of that length; no looking ahead. A copy is 255 bytes
  at most, starts 8191 back at most and never overlaps the byte being written (a run doubles: 2, 4, 8...). When the longest is 2 bytes
  from more than 256 back, both bytes go out as literals. From its code the decompressor also takes overlapping copies from 2 or
  more back, 256 bytes and 8192 back (not tried in the game), so a tighter packer is possible if a redrawn picture does not fit its
  slot. Never 1 back: it copies 16-bit words (`$00:AFB3`), so the second byte would be read before it is written.
- Many blocks start with a 2-byte header that the caller skips: it unpacks to `$7F:0000` and transfers from `$7F:0002`.
- Table-driven callers use 4-byte pointers (24-bit + 0): `0x112D00` (28 driver pictures), `0x0AB040` and `0x0FA840` (62 each).
  Two callers (`0x001310`, `0x0308C4`-`0x0309C8`) read other tables: not worked out.
