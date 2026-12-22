"""thinfont.py: the narrow proportional font (tools/thin_font.txt) as SNES tiles, for the commentary's variable-width
renderer (asm/engine.asm) and for the names drawn as tile strips.

    python -X utf8 tools/thinfont.py "Some text"      its width in pixels

Colours as in the game's own kana: ink 14 above and 13 below, shadow 15 to the right and under it.
"""
import sys
from pathlib import Path

SHEET = Path(__file__).with_name("thin_font.txt")
FIRST, COUNT = 0x20, 0x60  # the codes the renderer knows


def load():
    """{character: 8 rows of '#' and '.'}"""
    glyphs, block = {}, []
    for line in [*SHEET.read_text(encoding="utf-8").splitlines(), ""]:
        if line.startswith(";"):
            continue
        if line.strip():
            block.append(line.split())
        elif block:
            names, *rows = block
            if len(rows) != 8 or any(len(r) != len(names) for r in rows):
                raise ValueError(f"{SHEET.name}: block {' '.join(names)!r} is not 8 rows of {len(names)} glyphs")
            for name, *glyph in zip(names, *rows):
                if len({len(r) for r in glyph}) != 1 or len(glyph[0]) > 7:
                    raise ValueError(f"{SHEET.name}: rows of {name!r} differ in width or are over 7 wide")
                glyphs[" " if name == "SP" else name] = glyph
            block = []
    return glyphs


GLYPHS = load()


def advance(ch):
    if ch not in GLYPHS:
        raise ValueError(f"{ch!r} is not in {SHEET.name}")
    return len(GLYPHS[ch][0]) + 1


def width(text):
    """Pixels the text takes, without the empty column after its last letter."""
    return max(sum(map(advance, text)) - 1, 0)


def pixels(text, columns, left=0):
    """8 rows of `columns` colour numbers with the text starting at pixel `left`."""
    ink, x = set(), left
    for ch in text:
        advance(ch)
        ink |= {(x + c, y) for y, row in enumerate(GLYPHS[ch]) for c, p in enumerate(row) if p == "#"}
        x += advance(ch)
    out = [[0] * columns for _ in range(8)]
    for dx, dy in ((1, 1), (1, 0), (0, 1), (0, 0)):
        for x, y in ink:
            if y + dy < 8 and x + dx < columns:
                out[y + dy][x + dx] = 15 if dx or dy else 14 if y < 4 else 13
    return out


def tiles(rows):
    """8 rows of colour numbers -> 4bpp tiles, left to right."""
    out = b""
    for x in range(0, len(rows[0]), 8):
        planes = [[sum((row[x + i] >> b & 1) << 7 - i for i in range(8)) for row in rows] for b in range(4)]
        out += bytes(p for pair in (planes[:2], planes[2:]) for y in range(8) for p in (pair[0][y], pair[1][y]))
    return out


def untile(tile):
    """One 4bpp tile -> 8 rows of colour numbers."""
    return [[sum((tile[2 * y + p % 2 + 16 * (p // 2)] >> 7 - x & 1) << p for p in range(4)) for x in range(8)] for y in range(8)]


def strip(text, cells):
    """The text as `cells` tiles."""
    if width(text) > 8 * cells:
        raise ValueError(f"{text!r} is {width(text)} px wide, the box has {8 * cells}")
    return tiles(pixels(text, 8 * cells))


def shifted():
    """For the renderer: each glyph at each of the 8 offsets in a tile, 2 tiles each. Offset first, then the code."""
    return b"".join(tiles(pixels(ch if ch in GLYPHS else "?", 16, s)) for s in range(8)
                    for ch in map(chr, range(FIRST, FIRST + COUNT)))


def advances():
    return bytes(advance(ch if ch in GLYPHS else "?") for ch in map(chr, range(FIRST, FIRST + COUNT)))


if __name__ == "__main__":
    print(width(sys.argv[1]))
