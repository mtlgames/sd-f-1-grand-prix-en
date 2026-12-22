"""menufont.py: names a little too long for the round and field select screens, set tighter in the game's own 8x8 letters.

Those screens draw 14 cells for a course and 6 for the area. "California Park" has 15 letters: its last ones move together
(1 or 2 pixels between them instead of a whole cell) and become tiles of their own, in the place of the kanji (block 11DA13).
"""
import thinfont

# Columns with ink (first, last) in the letters where they are not 1-6; tests/test_engine.py compares them with the font
INK = {" ": (0, 2)} | dict.fromkeys("cnortuv", (1, 5)) | dict.fromkeys("fl", (2, 5)) | dict.fromkeys("Ii", (3, 5))
SQUEEZED = {"round_course": (14, 0), "field_name": (14, 0), "round_area": (7, 1)}  # box: cells, how many of them left of the text


def ink(ch):
    return INK.get(ch, (1, 6))


def width(text, gap):
    """Pixels with the black outline on both sides."""
    return sum(ink(c)[1] - ink(c)[0] + 1 + gap for c in text) - gap + 2


def layout(text, box):
    """(how many letters stay in cells of their own, gap between the others, first pixel of those)."""
    cells, left = SQUEEZED[box]
    if left:  # the area: its tab begins 2 pixels into the extra cell, the name goes in the middle
        room = 8 * cells - 2
        for gap in (2, 1):
            if width(text, gap) <= room:
                return 0, gap, 2 + (room - width(text, gap)) // 2
    else:
        for gap in (2, 1):
            for own in range(len(text), -1, -1):
                if own < cells and width(text[own:], gap) <= 8 * (cells - own):
                    return own, gap, 0
    raise ValueError(f"{text!r} is {width(text, 1)} px wide, the box has {8 * cells}")


def cells(text, box):
    """Cells the text takes of the ones measured for the box (docs/boxes.tsv); raises when it has no room."""
    layout(text, box)
    return SQUEEZED[box][0] - SQUEEZED[box][1]


def strip(text, box, font):
    """(letters that keep their own cell, the rest as a row of tiles); font: the 256 tiles of block 0082A0."""
    own, gap, x = layout(text, box)
    out = [[0] * (8 * (SQUEEZED[box][0] - own)) for _ in range(8)]
    for ch in text[own:]:
        a, b = ink(ch)
        for y, row in enumerate(thinfont.untile(font[32 * ord(ch) : 32 * ord(ch) + 32])):
            for c in range(a - 1, b + 2):
                if ch != " " and row[c] and out[y][x + c - a + 1] in (0, 15):  # an outline never covers a letter
                    out[y][x + c - a + 1] = row[c]
        x += b - a + 1 + gap
    return text[:own], thinfont.tiles(out)
