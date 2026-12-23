"""english.py: the ROM with the English of script/ and the engine changes of asm/engine.asm (docs/re/engine.md).

The ROM grows to 4 MB; what no longer fits its old place moves up:
    $E0      commentary: 352 pointers, then the scripts
    $E1      the narrow font at 8 offsets, its widths, the Grand Prix names as strips of tiles
    $E2      28 ending sheets: what each driver says when they win, and when they don't
    $E3 up   LZ blocks that outgrew their slot
    $C2:B000 the rolls, where the commentary was
"""
import re
import subprocess
import tempfile
from pathlib import Path

import fit
import graphics
import menufont
import repack
import textfmt
import thinfont
from bps import snes_checksum

ROOT = Path(__file__).resolve().parents[1]
ASM = ROOT / "asm/engine.asm"
SIZE = 0x400000
COMMENTARY, GLYPHS, ADVANCES, BLANK, GP_STRIPS, CHALLENGE = 0x200000, 0x210000, 0x21C000, 0x21C100, 0x21C300, 0x21E100
ENDINGS, SPARE = 0x220000, 0x230000
ROLLS, ROLLS_END = 0x02B000, 0x02E32F
FONT = 0x0082A0          # LZ block: a word, then 256 tiles; the kana ($80 up) make room for the driver names
KANJI_FONT = 0x11DA13    # LZ block: tiles $00-$3F of the round and field select screens; its kanji make room for long names
DRAWN = set(map(ord, "'.0123456789"))  # of those tiles, the ones the Best Time screens need: times and round numbers
GP_CELLS = 12
FULL_CELLS, SHORT_CELLS = 12, 5
ENDING_CELLS, NAME_CELLS = 13, 6


def put(out, at, end, data, what):
    if len(data) > end - at:
        raise ValueError(f"{what}: {len(data) - (end - at)} bytes too long for {at:06X}-{end:06X}")
    out[at : at + len(data)] = data


def pointer_table(entries, count, base):
    """[(ids, bytes)] as `count` 16-bit pointers and the text behind them."""
    pointers, text = {}, b""
    for ids, data in entries:
        pointers.update(dict.fromkeys(ids, base + 2 * count + len(text) & 0xFFFF))
        text += data
    return b"".join(pointers[i].to_bytes(2, "little") for i in range(count)) + text


def names(files, font):
    """Draw the driver names over the font's kana. {entry id: tile numbers}; equal tiles are stored once."""
    numbers, codes = {bytes(32): 0x20}, {}
    for name, cells in (("driver_names", FULL_CELLS), ("driver_names_short", SHORT_CELLS)):
        for e in files[name]:
            text = e["en"].removesuffix("[end]").strip()
            strip = thinfont.strip(text, cells) if text else b""
            row = [numbers.setdefault(strip[i : i + 32], 0x80 + len(numbers) - 1) for i in range(0, len(strip), 32)]
            as_long = len(textfmt.printf_encode(e["jp"], False)) - 2  # the original wrote over the same cells
            codes[e["id"]] = bytes(n & 0xFF for n in row).ljust(as_long, b"\x20")
    if len(numbers) - 1 > 128:
        raise ValueError(f"driver names: {len(numbers) - 1} different tiles, the font has room for 128")
    for tile, n in numbers.items():
        if n != 0x20:
            font[2 + 32 * n : 34 + 32 * n] = tile
    return codes


def squeezed(maps, blocks):
    """Draw the course and area names that are too long for 8x8 letters over the kanji. {entry id: (column, tile numbers)}"""
    limits, long, used, out = fit.boxes(), [], {0}, {}
    for e in maps:
        g = fit.group("maps", e)
        if g in menufont.SQUEEZED:
            if len(e["en"]) > limits[g][1]:
                long.append((g, e))
            else:
                used |= set(map(ord, e["en"]))
        elif g.startswith("which_mode"):  # the same font
            used |= set(map(ord, e["en"]))
    used |= {ord(c) for g, e in long for c in menufont.strip(e["en"], g, blocks[FONT][1][2:])[0]}
    kanji = blocks[KANJI_FONT][1]
    for t in used & set(range(0x21, 0x40)) - DRAWN:  # a kanji may have the place of a "?"
        kanji[32 * t : 32 * t + 32] = blocks[FONT][1][2 + 32 * t : 34 + 32 * t]
    free = [t for t in range(0x40) if t not in used | DRAWN]
    numbers = {bytes(32): 0}
    for g, e in long:
        own, data = menufont.strip(e["en"], g, blocks[FONT][1][2:])
        row = [0 if c == " " else ord(c) for c in own]
        for i in range(0, len(data), 32):
            tile = data[i : i + 32]
            if tile not in numbers:
                if not free:
                    raise ValueError(f"maps.json {e['id']}: no tile left for {e['en']!r}, use a name that fits in {limits[g][1]} letters")
                numbers[tile] = free.pop(0)
                kanji[32 * numbers[tile] : 32 * numbers[tile] + 32] = tile
            row.append(numbers[tile])
        out[e["id"]] = e["col"] - menufont.SQUEEZED[g][1], row
    return out


def endings(entries, short):
    """(sheets, rows): 4 lines of 13 tiles and the name for each half, and the map rows that show them."""
    sheets, rows = b"", b""
    for n, e in enumerate(entries):
        lines = e["en"].split("[n]")
        if len(lines) > 8:
            raise ValueError(f"endings.json {e['id']}: {len(lines)} lines, 4 for a win and 4 for the rest")
        lines += [""] * (8 - len(lines))
        for half in (0, 4):
            sheets += b"".join(thinfont.strip(s.strip(), ENDING_CELLS) for s in lines[half : half + 4])
            sheets += thinfont.strip(short[n], NAME_CELLS)
            for i in range(4):
                name = bytes(range(0x80 + 4 * ENDING_CELLS, 0x80 + 4 * ENDING_CELLS + NAME_CELLS)) if i == 3 else b" " * NAME_CELLS
                text = bytes(range(0x80 + i * ENDING_CELLS, 0x80 + (i + 1) * ENDING_CELLS))
                rows += b"\0\x01\0\0  " + name + text + b"\0"
    return sheets, b"\x04\0\x08" + rows + b"\x02"  # 04: palette 2, for all rows; 02: end


def challenge_cells(e):
    """The line's sprites: one a letter in the original."""
    return len(textfmt.challenge_bytes(e["jp"])) // 2 - 1


def centred(e, first=0):
    """Lines of a roll, from line `first` on, in the middle of the 32 columns, unless the translator placed them."""
    def place(line):
        cells = len(textfmt._letters(line))
        if cells > 32:
            raise ValueError(f"{cells} letters, the screen has 32")
        return line if line.startswith(" ") else " " * ((32 - cells) // 2) + line
    return "[n]".join(place(s) if s and i >= first else s for i, s in enumerate(e["en"].split("[n]")))


def lowered(e):
    """An entry with "down": that many rows lower, taken from the empty rows after it. The original's heading and name overlap
    side by side, centred ones would touch."""
    down = e.get("down", 0)
    if not down:
        return e
    if not e["tail"].startswith("[n]" * (down + 1)):
        raise ValueError(f"no {down} empty rows after it")
    return {**e, "head": e["head"] + "[n]" * down, "tail": e["tail"][3 * down :]}


def text(rom, files):
    """(ROM with all text in place, the places the assembly needs). Every entry must have English."""
    parts = repack.unpack(rom)
    blocks = {at: (end, bytearray(data)) for at, (end, data) in parts["blocks"].items()}
    entry = {e["id"]: e for es in files.values() for e in es}

    def each(name, encode):
        for e in files[name]:
            try:
                yield e, encode(e)
            except (ValueError, KeyError, IndexError) as err:
                raise ValueError(f"script/{name}.json {e['id']}: {err}") from err

    codes = names(files, blocks[FONT][1])
    tight = squeezed(files["maps"], blocks)

    def put_map(e, clear):
        for b in e["blocks"]:
            data = blocks[int(b, 16)][1]
            if clear:
                textfmt.map_put(e, "", data)
            elif int(b, 16) in textfmt.NAME_MAPS:  # the same 14 names again
                for x, tile in enumerate(codes[f"d{e['row']:02d}"]):
                    textfmt._set_tile(data, e["row"] * 12 + x, 0 if tile == 0x20 else tile)
            elif e["id"] in tight:
                col, row = tight[e["id"]]
                for x, tile in enumerate(row, col):
                    textfmt._set_tile(data, e["row"] * textfmt.WIDTH + x, tile)
            else:
                textfmt.map_put({**e, "jp": ""}, e["en"], data)

    for clear in (True, False):  # all the Japanese goes first: English may start where another line's kana were
        list(each("maps", lambda e: put_map(e, clear)))
    pictures = graphics.draw(rom, blocks)
    changed = {at: (end, bytes(data)) for at, (end, data) in blocks.items() if data != parts["blocks"][at][1]}

    notices = [(e, b) for e, b in each("notices", lambda e: textfmt.printf_encode(e["en"] or e["jp"], True))]
    texts = {textfmt.NOTICES[e["id"]][0]: (textfmt.NOTICES[e["id"]][1], b) for e, b in notices if "ptrs" not in e}
    tables = {"backup_errors": [(e["ptrs"], b) for e, b in notices if "ptrs" in e]}
    for name in ("driver_names", "driver_names_short"):
        tables[name] = [(e["ptrs"], codes[e["id"]] + b"\\0") for e in files[name]]

    big = bytearray(rom.ljust(SIZE, b"\xff"))
    big[0x7FD7] = 0x0C  # ROM size in the header: 4 MB
    out = bytearray(repack.repack(big, {"blocks": changed, "tables": tables, "texts": texts}, SPARE))
    for at, data in pictures.items():
        out[at : at + len(data)] = data

    scripts = [(e["ptrs"], b) for e, b in each("commentary", lambda e: textfmt.commentary_bytes(e, e["en"]))]
    put(out, COMMENTARY, GLYPHS, pointer_table(scripts, 352, 0), "commentary")
    put(out, GLYPHS, ADVANCES, thinfont.shifted(), "font")
    put(out, ADVANCES, BLANK, thinfont.advances(), "font widths")
    put(out, BLANK, GP_STRIPS, bytes(512), "blank line")
    put(out, GP_STRIPS, CHALLENGE, b"".join(b for _, b in each("gp_names", lambda e: thinfont.strip(e["en"], GP_CELLS))), "gp_names")

    strips, lists = b"", b""
    for e, strip in each("challenge", lambda e: thinfont.strip(e["en"], challenge_cells(e))):
        lists += b"".join((CHALLENGE + len(strips) + i & 0xFFFF).to_bytes(2, "little") for i in range(0, len(strip), 32)) + b"\xff\xff"
        strips += strip
    put(out, CHALLENGE, ENDINGS, strips, "challenge")
    put(out, *textfmt.CHALLENGE, lists, "challenge")

    sheets, rows = endings(files["endings"], [entry[f"e{i:02d}"]["en"].removesuffix("[end]").strip() for i in range(14)])
    put(out, ENDINGS, SPARE, sheets, "ending sheets")
    rolls = {"StaffJp": b"".join(b for _, b in each("staff_roll_jp", lambda e: textfmt.roll_bytes(lowered(e), centred(e)))),
             "StaffEn": b"".join(b for _, b in each("staff_roll_en", lambda e: textfmt.roll_bytes(e, e["jp"]))),
             "EndingRows": rows,
             "Epilogue": b"".join(b for _, b in each("epilogue", lambda e: textfmt.roll_bytes(e, centred(e, textfmt.SPOKEN))))}
    places, at = {}, ROLLS
    for name, data in rolls.items():
        put(out, at, ROLLS_END, data, f"rolls ({name})")
        places[name], at = at & 0xFFFF, at + len(data)
    return bytes(out), places


def assemble(rom, places):
    defines = {k: v + 0xC00000 for k, v in (("Glyphs", GLYPHS), ("Advances", ADVANCES), ("Blank", BLANK), ("GpStrips", GP_STRIPS),
                                            ("Challenge", CHALLENGE), ("Endings", ENDINGS))} | places
    asar = next((ROOT / "tools/asar").glob("asar*"), None)
    if asar is None:
        raise FileNotFoundError("tools/asar/asar: python tools/skill.py fetch_emu.py asar")
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "game.sfc"
        path.write_bytes(rom)
        r = subprocess.run([str(asar), "--fix-checksum=off", *(f"-D{k}=${v:X}" for k, v in defines.items()), str(ASM), str(path)],
                           capture_output=True, text=True)
        if r.returncode or re.search("warning", r.stdout + r.stderr):
            raise RuntimeError(r.stdout + r.stderr)
        return path.read_bytes()


def build(rom, files):
    return snes_checksum(assemble(*text(rom, files)))[0]
