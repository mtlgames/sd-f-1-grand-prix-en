"""graphics.py: the words that are pictures, drawn in English (survey: docs/re/graphics.md, rows 2-11).

draw(rom, blocks) paints the tiles of the LZ blocks and returns {file offset: bytes} for what is not packed: two raw tilemaps
and the sprite lists that needed room for longer words. tools/english.py puts both into the ROM.
Letters: tools/thin_font.txt (as in the commentary) and tools/bold_font.txt.
"""
import struct
from pathlib import Path

import thinfont

BOLD_SHEET = Path(__file__).with_name("bold_font.txt")
MENUS, POPUP, POPUP_RIGHT, FUJI, SIGN, PAUSE = 0x12D997, 0x14E046, 0x14E2C2, 0x1005C6, 0x05CAC0, 0x12E8B6
OPTIONS, OPTIONS_MAP, FUJI_MAP = 0x13C280, 0x13D284, 0x1013F5
SHOP, SHOP_MAP, SPEECH = 0x10E100, 0x10F8E2, 0x10F465
SPRITES, SPRITES_END = 0x01746A, 0x017FFF  # unused end of page $02, for the added sprites
WRONG_WAY = 0x05EAE6
SCORE = 0x180, 0x184, 0x188  # tiles of Wins, Losses, Draws in the menus block
SHOP_TILES = 0xF0 # the block's own tiles; video memory is empty from here to tile $3FF on this screen


def load_bold():
    """{name: 11 rows of '#' and '.'}"""
    glyphs = {}
    text = "\n".join(line for line in BOLD_SHEET.read_text(encoding="utf-8").splitlines() if not line.startswith(";"))
    for block in filter(None, (b.strip().splitlines() for b in text.split("\n\n"))):
        names, *rows = (line.split() for line in block)
        if len(rows) != 11 or any(len(r) != len(names) for r in rows):
            raise ValueError(f"{BOLD_SHEET.name}: block {' '.join(names)!r} is not 11 rows of {len(names)} glyphs")
        for name, *glyph in zip(names, *rows):
            if len({len(r) for r in glyph}) != 1:
                raise ValueError(f"{BOLD_SHEET.name}: rows of {name!r} differ in width")
            glyphs[" " if name == "SP" else name] = glyph
    return glyphs


BOLD = load_bold()


def word(names, gap=1, font=BOLD):
    """(ink pixels, width) of a text, or of a list of glyph names."""
    ink, x = set(), 0
    for name in names:
        ink |= {(x + c, y) for y, row in enumerate(font[name]) for c, p in enumerate(row) if p == "#"}
        x += len(font[name][0]) + gap
    return ink, x - gap


def thin(text):
    return word(text, font=thinfont.GLYPHS)


class Picture:
    """A rectangle of pixels over tiles; cell(column, row) gives (bytearray, offset of the 32-byte tile)."""

    def __init__(self, columns, rows, cell):
        self.columns, self.rows, self.cell = columns, rows, cell
        self.px = [[0] * (8 * columns) for _ in range(8 * rows)]
        for cy in range(rows):
            for cx in range(columns):
                data, at = cell(cx, cy)
                for y, row in enumerate(thinfont.untile(bytes(data[at : at + 32]).ljust(32, b"\0"))):
                    self.px[8 * cy + y][8 * cx : 8 * cx + 8] = row

    def fill(self, x0, y0, x1, y1, colour):
        for y in range(y0, y1):
            self.px[y][x0:x1] = [colour] * (x1 - x0)

    def ink(self, art, x, y, colour, around=None):
        """Draw (ink, width) at x, y. colour(row of the letter) gives the ink; `around` also paints the 8 pixels around it."""
        points = {(x + a, y + b): colour(b) for a, b in art[0]}
        if min(a for a, _ in points) < 0 or max(a for a, _ in points) >= len(self.px[0]) or max(b for _, b in points) >= len(self.px):
            raise ValueError(f"lettering {art[1]} px wide at {x},{y} leaves its {len(self.px[0])}x{len(self.px)} picture")
        if around is not None:
            for a, b in points:
                for c in range(max(a - 1, 0), min(a + 2, len(self.px[0]))):
                    for d in range(max(b - 1, 0), min(b + 2, len(self.px))):
                        self.px[d][c] = around
        for (a, b), c in points.items():
            self.px[b][a] = c

    def save(self):
        for cy in range(self.rows):
            for cx in range(self.columns):
                data, at = self.cell(cx, cy)
                tile = thinfont.tiles([row[8 * cx : 8 * cx + 8] for row in self.px[8 * cy : 8 * cy + 8]])
                if at + 32 <= len(data):
                    data[at : at + 32] = tile
                elif any(tile):
                    raise ValueError(f"tile at {at:X} is past the end of its block")


def sheet(data, skip, first, columns, rows, stride=16):
    return Picture(columns, rows, lambda x, y: (data, skip + 32 * (first + stride * y + x)))


def white(row):  # the game's kana in menus: light above, grey below
    return 14 if row < 4 else 13


def menus(data):
    """Block 12D997: qualifying, 2-player set-up, score, race-end menus."""
    def label(first, cells, text, rows=1, y=0):
        p = sheet(data, 2, first, cells, rows)
        p.fill(0, 0, 8 * cells, 8 * rows, 0)
        if thinfont.width(text) > 8 * cells:
            raise ValueError(f"{text!r} is wider than {cells} cells")
        p.px[y : y + 8] = thinfont.pixels(text, 8 * cells)
        p.save()

    label(0xC0, 6, "Handicap")
    label(0xC6, 4, "Time")
    label(0xCA, 6, "Fight")
    label(0xE0, 10, "Change Driver")
    label(0xEA, 5, "Race:")
    label(0xF0, 10, "Change Course")
    label(0x100, 10, "Change Driver")
    label(0x10A, 4, "Lap")
    label(0x110, 10, "Change Field")
    label(0x120, 4, "Retry")
    label(0x130, 4, "Quit")
    label(0x147, 1, "")  # a voicing mark
    label(0x150, 15, "Go to the item shop?")
    label(0x170, 2, "Yes")
    label(0x172, 3, "No")
    # the score's words: too wide for the kanji's 16 pixels at $A0, so behind the block's own tiles. Its blank tiles below $180
    # won't do: the Relay's eight portraits go over $100-$17F
    del data[2 + 32 * 0x180 :]
    data.extend(bytes(32 * 0x1C))
    data[:2] = (len(data) - 2).to_bytes(2, "little")  # the loader's transfer length
    for first, text in zip(SCORE, ("Wins", "Losses", "Draws")):
        label(first, 4, text, 2, 4)

    p = sheet(data, 2, 0x26, 6, 2)
    p.fill(0, 0, 48, 16, 0)
    for text, y in (("Did not", 0), ("qualify", 8)):
        art = thin(text)
        p.ink(art, (48 - art[1]) // 2, y, white, 15)
    p.save()


def popup(left, right):
    """The title screen's four choices: two blocks side by side, each choice in its own colour."""
    p = Picture(20, 6, lambda x, y: (left, 2 + 32 * (16 * y + x)) if x < 16 else (right, 2 + 32 * (16 * y + x - 16)))
    p.fill(16, 18, 150, 44, 0)
    for text, x, y, shade, around in (("1 Player", 28, 18, 3, 2), ("2 Players", 28, 32, 7, 6),
                                      ("Best Time", 94, 18, 9, 8), ("Options", 94, 32, 5, 4)):
        p.ink(word(text), x, y + 1, lambda row, shade=shade: 14 if row < 6 else shade, around)
    p.save()


def fuji(data, rom):
    """The television station's name beside its emblem; the red darkens downwards as in the original."""
    at = lambda x, y: 32 * ((struct.unpack_from("<H", rom, FUJI_MAP + 64 * (13 + y) + 2 * (11 + x))[0] & 0x3FF) - 0x11)
    p = Picture(14, 3, lambda x, y: (data, at(x, y)))
    p.fill(4, 0, 112, 18, 2)
    ink, width = word("FUJI TELEVISION", gap=2)
    tall = {(x, y) for x, row in ink for y in range(14) if y * 9 // 14 == row}
    p.ink((tall, width), 4 + (108 - width) // 2, 2, lambda y: 12 if y < 3 else 11 if y < 6 else 10 if y < 10 else 9)
    p.save()


def sign(data):
    """おしまい on the wooden sign (front, half turned) and loose."""
    front, turned, loose = sheet(data, 0, 0xF6, 6, 3), sheet(data, 0, 0xFC, 4, 3), sheet(data, 0, 0x1A0, 6, 2)
    for p, words in ((front, (("The End", 6, 7),)), (turned, (("The", 6, 1), ("End", 6, 12))), (loose, (("The End", 4, 3),))):
        p.px = [[(0 if p is loose else 8) if c == 15 else c for c in row] for row in p.px]  # 8 is the wood
        for text, x, y in words:
            p.ink(word(text), x, y, lambda row: 15)
        p.save()


def retire(data):
    p = sheet(data, 2, 10, 4, 2, 14)
    p.fill(0, 0, 32, 16, 0)
    p.ink(word(["R4", "E4", "T4", "I4", "R4", "E4"]), 2, 3, lambda row: 4 if row < 5 else 5, 15)
    p.save()


SMALL = {name: rows.split() for name, rows in {  # capitals small enough for a road sign
    "W": "#...# #...# #.#.# #.#.# ##.## #...#", "R": "###. #..# ###. #.#. #..# #..#", "O": ".##. #..# #..# #..# #..# .##.",
    "N": "#...# ##..# #.#.# #..## #...# #...#", "G": ".### #... #.## #..# #..# .###", "A": ".##. #..# #..# #### #..# #..#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.."}.items()}


def wrong_way(rom):
    """逆走 on the sign that takes the portrait's place in a race: a raw picture of 32x32 pixels, no block."""
    data = bytearray(rom[WRONG_WAY : WRONG_WAY + 512])
    p = sheet(data, 0, 0, 4, 4, 4)
    p.fill(2, 2, 30, 17, 7)  # the kanji reached over the red rim
    p.fill(3, 3, 29, 17, 14)
    for text, y in (("WRONG", 3), ("WAY", 10)):
        art = word(text, font=SMALL)
        p.ink(art, (32 - art[1]) // 2, y, lambda row: 1 if row < 4 else 2, 15)
    p.save()
    return {WRONG_WAY: bytes(data)}


def speech(data):
    """The shopkeeper's two bubbles; the first one's halves are 16 tiles apart."""
    for left, right, text in ((0x2C, 0x40, "Welcome!"), (0x44, 0x48, "Thank you!")):
        p = Picture(8, 2, lambda x, y: (data, 2 + 32 * ((left + x if x < 4 else right + x - 4) + 16 * y)))
        p.fill(2, 1, 62, 15, 15)
        art = thin(text)
        p.ink(art, (64 - art[1]) // 2, 4, lambda row: 12 if row < 4 else 11)
        p.save()


def place(tiles, skip, tilemap, free, labels, draw, blank):
    """Write labels (map row, column, cells, text) into a 32-column tilemap, over the tiles in `free`; `blank` is the empty tile."""
    def at(row, column):
        return 2 * (32 * row + column)

    made = {bytes(tiles[skip + 32 * blank :][:32]): blank}
    for row, column, cells, text in labels:
        base = struct.unpack_from("<H", tilemap, at(row, column))[0] & 0xFC00
        strip = draw(text, cells)
        for i in range(cells):
            tile = strip[32 * i : 32 * i + 32]
            if tile not in made:
                if not free:
                    raise ValueError(f"no tile left for {text!r}")
                made[tile] = free.pop(0)
                put = skip + 32 * made[tile]
                tiles.extend(bytes(max(put + 32 - len(tiles), 0)))
                tiles[put : put + 32] = tile
            struct.pack_into("<H", tilemap, at(row, column + i), base | made[tile])


def options(tiles, tilemap):
    """Row, column, cells. A line's first cell (its dot) stays."""
    labels = [(10, 13, 5, "  Easy"), (10, 19, 5, "Exciting"), (10, 25, 5, "Thrilling")]
    labels += [(row, 4, 9, text) for row, text in ((7, "Difficulty"), (13, "Button layout"), (19, "Erase all data"), (22, "Stereo or mono"),
                                                   (25, "Listen to music"), (28, "Back to title"))]
    labels += [(12, 14, 6, "Accelerate"), (13, 14, 5, "Brake"), (14, 14, 5, "Item"), (15, 14, 5, "Boost"), (16, 14, 5, "Vulcan"),
               (18, 17, 9, "Are you sure?"), (19, 20, 2, "Yes"), (19, 25, 3, "  No"), (22, 18, 4, "Stereo"), (22, 25, 4, "  Mono")]
    old = {(row, column + i) for row, column, cells, _ in labels for i in range(cells)}
    use = lambda cells: {struct.unpack_from("<H", tilemap, 2 * (32 * r + c))[0] & 0x3FF for r, c in cells}
    free = sorted(use(old) - use({(r, c) for r in range(32) for c in range(32)} - old) - {0})
    place(tiles, 2, tilemap, free, labels, lambda text, cells: thinfont.strip(text, cells), 0)


def shop(tiles, tilemap):
    """What each part does. The panel is drawn into the letters' tiles: colours 3, 4 and 5 are its wood."""
    def draw(text, cells):
        rows = [[3 if y == 0 else 5 if y == 7 else 4] * (8 * cells) for y in range(8)]
        ink, width = thin(text)
        if width > 8 * cells - 2:
            raise ValueError(f"{text!r} is {width} px wide, the shop's column has {8 * cells - 2}")
        for x, y in ink:
            rows[y][x] = 14 if y < 4 else 13
        return thinfont.tiles(rows)

    texts = {4: "High top speed", 5: "Well balanced", 6: "High acceleration", 9: "Fast, corners well", 10: "Corners well", 11: "Slides well",
             14: "Light but fragile", 15: "Medium weight", 16: "Heavy but tough"}
    free = [*range(0xC0, 0xDE), *range(SHOP_TILES, 0x130)]
    place(tiles, 2, tilemap, free, [(row, 15, 10, text) for row, text in texts.items()], draw, 0x0B)
    tiles[:2] = (len(tiles) - 2).to_bytes(2, "little")  # the loader's transfer length


def sprite_lists(rom):
    """{offset: bytes}: lists of 9-byte records (x, y, tile word, size, address of the next) with a third or fourth sprite added."""
    out, at = {}, SPRITES

    def record(a):
        return list(struct.unpack_from("<hhHBH", rom, a))

    def store(a, r):
        out[a] = struct.pack("<hhHBH", *r)

    def insert(after, x, y, tile):
        """A 16x16 sprite behind record `after`."""
        nonlocal at
        r = out_record(after)
        store(at, [x, y, r[2] & 0xFE00 | tile, r[3], r[4]])
        store(after, [*r[:4], at & 0x7FFF | 0x8000])
        at += 9

    def out_record(a):
        return list(struct.unpack("<hhHBH", out[a])) if a in out else record(a)

    def retile(a, tile):
        r = out_record(a)
        store(a, [*r[:2], r[2] & 0xFE00 | tile, *r[3:]])

    two_player, field, score = 0x012D70, 0x012E63, 0x01541C
    for first in (two_player, field):
        if record(first)[:2] != [56, 168]:
            raise ValueError(f"no sprite list at {first:06X}")
        insert(first + 9, 88, 168, 0xC4)
    for i, tile in enumerate((0xC6, 0xC8, 0xCA, 0xCC), 2):  # "Time", "Fight"
        retile(field + 9 * i, tile)
    for i, tile in enumerate(SCORE):
        retile(score + 9 * i, tile)
    for i, tile in enumerate(SCORE):
        insert(score + 18, 16, 16 * i, tile + 2)
    if at > SPRITES_END:
        raise ValueError("added sprites do not fit")
    return out


def draw(rom, blocks):
    """`blocks`: {address: (slot end, bytearray)}, changed in place."""
    tiles = {at: blocks[at][1] for at in (MENUS, POPUP, POPUP_RIGHT, FUJI, SIGN, PAUSE, OPTIONS, SHOP, SHOP_MAP, SPEECH)}
    menus(tiles[MENUS])
    popup(tiles[POPUP], tiles[POPUP_RIGHT])
    fuji(tiles[FUJI], rom)
    sign(tiles[SIGN])
    retire(tiles[PAUSE])
    speech(tiles[SPEECH])
    options_map = bytearray(rom[OPTIONS_MAP : OPTIONS_MAP + 0x800])
    options(tiles[OPTIONS], options_map)
    shop(tiles[SHOP], tiles[SHOP_MAP])
    return {OPTIONS_MAP: bytes(options_map), **wrong_way(rom), **sprite_lists(rom)}
