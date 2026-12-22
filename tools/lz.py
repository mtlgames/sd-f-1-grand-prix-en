"""lz.py: the game's LZ codec (decompressor at $00:AEB5). Format: docs/re/compression.md.

    python -X utf8 tools/lz.py scan OUTDIR     find every block in the ROM, write OUTDIR/<offset>.bin and index.tsv
    python -X utf8 tools/lz.py dump HEX OUT    decompress one block (ROM file offset)
"""
import sys
from pathlib import Path

ROM = Path(__file__).resolve().parents[1] / "rom" / "SD F-1 Grand Prix (Japan).sfc"


class BadBlock(ValueError):
    pass


def decompress(rom, at, limit=0x10000):
    """Return (data, end of the block's data stream). Raises BadBlock when the bytes at `at` are no block."""
    if at + 6 > len(rom) or rom[at + 2]:
        raise BadBlock("no relative header")
    ctrl = at + int.from_bytes(rom[at : at + 2], "little")
    data = data0 = at + int.from_bytes(rom[at + 3 : at + 5], "little")
    out = bytearray()
    bits = left = 0

    def bit():
        nonlocal bits, left, ctrl
        if not left:
            if ctrl >= data0:  # an unused last byte is not stored: the word then ends in the data stream's first byte
                raise BadBlock("control stream runs into the data stream")
            bits, left = int.from_bytes(rom[ctrl : ctrl + 2], "big"), 16
            ctrl += 2
        left -= 1
        return bits >> left & 1

    while True:
        if data + 3 > len(rom) or len(out) > limit:
            raise BadBlock("runs past the end")
        if bit():
            out.append(rom[data])
            data += 1
            continue
        if bit():
            v = int.from_bytes(rom[data : data + 2], "little")
            data += 2
            if v >> 13:
                n = (v >> 13) + 2
            else:
                n = rom[data]
                data += 1
                if not n:
                    break
                n += 1
            dist = 0x2000 - (v & 0x1FFF)
        else:
            n = bit() << 1
            n = (n | bit()) + 2
            dist = 0x100 - rom[data]
            data += 1
        if dist > len(out):
            raise BadBlock("copy from before the start")
        for _ in range(n):
            out.append(out[-dist])
    if data0 - ctrl > 1:
        raise BadBlock("control stream ends early")
    return bytes(out), data


def scan(rom, start=0):
    """Every block with a relative header, in ROM order: (offset, end, data). Blocks never overlap."""
    at = start
    while at < len(rom) - 6:
        if rom[at + 2] == 0 and rom[at + 1] == 0 and rom[at] in (5, 6):
            try:
                out, end = decompress(rom, at)
            except BadBlock:
                pass
            else:
                if len(out) >= 16:
                    yield at, end, out
                    at = end
                    continue
        at += 1


if __name__ == "__main__":
    rom = ROM.read_bytes()
    if sys.argv[1] == "dump":
        data, end = decompress(rom, int(sys.argv[2], 16))
        Path(sys.argv[3]).write_bytes(data)
        print(f"{len(data):#x} bytes, block ends at {end:#x}")
    else:
        out = Path(sys.argv[2])
        out.mkdir(parents=True, exist_ok=True)
        rows = ["offset\tend\tpacked\tunpacked\thead"]
        for at, end, data in scan(rom):
            (out / f"{at:06X}.bin").write_bytes(data)
            rows.append(f"{at:06X}\t{end:06X}\t{end - at:X}\t{len(data):X}\t{data[:8].hex(' ')}")
        (out / "index.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
        print(len(rows) - 1, "blocks")
