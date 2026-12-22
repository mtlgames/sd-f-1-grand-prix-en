"""mapdump.py: read a tilemap (16-bit BG entries) as text through the 8x8 menu font (docs/re/text.md).

    python -X utf8 tools/mapdump.py FILE.bin.. [--at HEX] [--w 32]    print every row that holds letters or kana
"""
import argparse
import unicodedata


# Block $11DA13 replaces tiles $00-$3F of the font on the course and round select screens (read off the tiles).
# $3A/$3F (tops at $2A/$2F) are 鈴鹿, used only for the Suzuka row.
KANJI = dict(zip(range(0x10, 0x20), "の万里長城香港富士火山地中海広場"))


def tile_char(t):
    if t in KANJI and t < 0x20:
        return KANJI[t]
    if 0x21 <= t < 0x7F:
        return chr(t)
    if 0x80 < t < 0xC0:  # katakana: JIS X 0201 - $20 ($BE/$BF = dakuten/handakuten)
        return bytes([t + 0x20]).decode("cp932")
    if 0xC0 < t <= 0xFF and t - 0x20 >= 0xA1:  # hiragana: JIS X 0201 + $20
        half = bytes([t - 0x20]).decode("cp932")
        if t < 0xC6 or t == 0xD0 or t > 0xFD:  # 。「」、・ー and the voicing marks are the same in both sets
            return half
        return chr(ord(unicodedata.normalize("NFKC", half)) - 0x60)
    return None


def rows(data, at=0, w=32):
    for r in range((len(data) - at) // (w * 2)):
        cells = [int.from_bytes(data[at + (r * w + c) * 2 :][:2], "little") for c in range(w)]
        chars = [tile_char(x & 0x3FF) if x & 0x300 == 0 else None for x in cells]
        yield r, cells, chars


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--at", type=lambda s: int(s, 16), default=0)
    ap.add_argument("--w", type=int, default=32)
    a = ap.parse_args()
    for f in a.files:
        data = open(f, "rb").read()
        print(f"== {f} {len(data):#x}")
        for r, cells, chars in rows(data, a.at, a.w):
            if sum(c is not None for c in chars) >= 2:
                print(f"{r // 32}:{r % 32:02d} {''.join(c or ' ' for c in chars).rstrip()}")
