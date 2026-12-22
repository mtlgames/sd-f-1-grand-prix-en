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
        if dist > len(out) or dist == 1:  # the game copies words: from 1 back it reads a byte not written yet
            raise BadBlock("copy from before the start or from 1 back")
        for _ in range(n):
            out.append(out[-dist])
    if data0 - ctrl > 1:
        raise BadBlock("control stream ends early")
    return bytes(out), data


def _match(data, p):
    """(length, distance) of the longest copy for position p, the nearest one of that length. As in the original
    packer a copy never overlaps p, is 255 bytes at most and starts 8191 back at most."""
    n, dist = 1, 0
    while n < 255 and p + n < len(data):
        i = data.rfind(data[p : p + n + 1], max(0, p - 0x1FFF), p)
        if i < 0:
            break
        n += 1
        while n < 255 and i + n < p and p + n < len(data) and data[i + n] == data[p + n]:
            n += 1
        dist = p - i
    return n, dist


def compress(data):
    """Pack `data` as the game's own packer did: byte-identical for every block in the ROM."""
    data = bytes(data)
    bits, stream = [], bytearray()
    p = 0
    while p < len(data):
        n, dist = _match(data, p)
        if n == 1 or n == 2 and dist > 0x100:  # a far copy of 2 costs more than its bytes: both go out as they are
            bits += [1] * n
            stream += data[p : p + n]
        elif n < 6 and dist <= 0x100:
            bits += [0, 0, n - 2 >> 1, n - 2 & 1]
            stream.append(0x100 - dist)
        else:
            bits += [0, 1]
            stream += (0x2000 - dist | (n - 2 << 13 if n < 10 else 0)).to_bytes(2, "little")
            if n >= 10:
                stream.append(n - 1)
        p += n
    bits += [0, 1]
    stream += bytes(3)
    ctrl = bytearray()
    for i in range(0, len(bits), 8):
        ctrl.append(int("".join(map(str, bits[i : i + 8])).ljust(8, "0"), 2))
    return b"\x06\x00\x00" + (6 + len(ctrl)).to_bytes(2, "little") + b"\x00" + bytes(ctrl) + bytes(stream)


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
