"""textfmt.py: the game's text between the ROM and script/*.json (engines and ranges: docs/re/text.md).

    python -X utf8 tools/textfmt.py dump     write the script/ files that are missing (never touches an existing one)

extract(parts) gives {file name: entries}; insert(parts, files) puts them back into the parts of repack.unpack(): a line's
English where it has some, else its Japanese. With Japanese only, the ROM comes out unchanged (tests/test_extract.py).

Entry fields: id, jp, en, and
    ptrs      pointer numbers in the file's table (commentary: the ids of tools/debug/textview.py)
    at        file offset of the original text
    priority  first byte of a commentary script
    dead      nothing points to it
    keep      already English
    run_on    the last n bytes are also the start of the next script (a name with and without its voice, 65/66, 316, 318)
    head      rolls: codes and empty rows before the text
    tail      rolls: the end of the last line, and the empty rows and end code after it
    above     rolls: per line, the codes and width of the row over it, which holds the voicing marks (width 0: empty row,
              the marks have cells of their own in the line)
    down      rolls, English only: that many rows lower, taken from the tail (tools/english.py)
    blocks, row, col    tilemaps: LZ blocks with this text, and the cell where it starts

In jp and en: [n] new line; [hira] / [kata] which kana the codes that follow mean (English needs neither); [XX] a raw byte
or tile; the other [codes] are the engine's own.
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

import repack
from debug import vmcover

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
TOKEN = re.compile(r"\[([^\]\n]*)\]|(.)", re.S)
MARKS = {"゛": "\u3099", "゜": "\u309a"}

# ---- kana: JIS X 0201 codes, one set for both scripts ----
KATA = {c: unicodedata.normalize("NFKC", bytes([c]).decode("cp932")) for c in range(0xA1, 0xDE)} | {0xDE: "゛", 0xDF: "゜"}
HIRA = {c: chr(ord(k) - 0x60) if 0xA6 <= c <= 0xDD and c != 0xB0 else k for c, k in KATA.items()}
ASCII = {c: chr(c) for c in range(0x20, 0x7F) if c != 0x5B}  # "[" opens a code


def compose(s):
    """か゛ -> が, where such a letter exists."""
    def join(m):
        c = unicodedata.normalize("NFC", m[1] + MARKS[m[2]])
        return c if len(c) == 1 else m[0]
    return re.sub("(.)([゛゜])", join, s)


def split_mark(ch):
    """が -> か, ゛; any other character -> itself, ''."""
    d = unicodedata.normalize("NFD", ch)
    return (d[0], "゛" if d[1] == "\u3099" else "゜") if len(d) == 2 and d[1] in MARKS.values() else (ch, "")


def tokens(text):
    """(code, character) pairs, one of the two empty; voiced letters come apart."""
    for m in TOKEN.finditer(text):
        if m[1] is not None:
            yield m[1], ""
        else:
            yield from (("", c) for c in split_mark(m[2]) if c)


def raw(code):
    if not re.fullmatch("[0-9A-F]{2}", code):
        raise ValueError(f"unknown code [{code}]")
    return int(code, 16)


def chars(hira):
    return ASCII | (HIRA if hira else KATA)


def put_char(ch, hira):
    for code, c in chars(hira).items():
        if c == ch:
            return code
    raise ValueError(f"{ch!r} has no code after {'[hira]' if hira else '[kata]'}")


class Bytecode:
    """Text with one-byte codes, each followed by argument bytes. `offset`: the code that picks the kana set."""

    def __init__(self, ops, offset):
        self.ops, self.offset = ops, offset
        self.codes = {name: (op, n) for op, (name, n) in ops.items()}

    def decode(self, data, hira=False):
        out, i = "", 0
        while i < len(data):
            c = data[i]
            i += 1
            if c in self.ops or c == self.offset:
                name, n = self.ops.get(c, ("ofs", 2))
                args = data[i : i + n]
                i += n
                if c == self.offset and args in (b"\x20\x00", b"\xe0\xff"):
                    out += "[hira]" if args[0] == 0x20 else "[kata]"
                elif name == "sound" and args[0] == 0x7F:
                    out += f"[voice {args[1]}]"
                else:
                    out += "[" + " ".join([name, *map(str, args)]) + "]"
                if c == self.offset:
                    hira = args[0] == 0x20
            else:
                out += chars(hira).get(c, f"[{c:02X}]")
        return compose(out)

    def encode(self, text, hira=False):
        out = bytearray()
        for code, ch in tokens(text):
            name, *args = code.split() or [""]
            args = bytes(map(int, args))
            if ch:
                out.append(put_char(ch, hira))
            elif name in ("hira", "kata", "ofs"):
                args = args if name == "ofs" else b"\x20\x00" if name == "hira" else b"\xe0\xff"
                if len(args) != 2:
                    raise ValueError(f"[{code}] takes 2 numbers")
                out += bytes([self.offset]) + args
                hira = args[0] == 0x20
            elif name == "voice":
                out += bytes([self.codes["sound"][0], 0x7F]) + args
            elif name in self.codes:
                op, n = self.codes[name]
                if len(args) != n:
                    raise ValueError(f"[{code}] takes {n} numbers")
                out += bytes([op]) + args
            else:
                out.append(raw(code))
        return bytes(out)


# ---- A: commentary ----
COMMENTARY = Bytecode({0: ("end", 0), 1: ("goto", 1), 2: ("face", 1), 3: ("sound", 2), 4: ("n", 0), 5: ("wait", 1), 7: ("clear", 0),
                       8: ("var", 2), 9: ("ret", 0), 10: ("mouth", 2)}, 6)


def _inherits_hira(at):
    return at == 0x02B4BF  # です。 (65/66) follows hiragana; the other fragments are names, called after [kata]


def commentary(rom):
    base, out, pointers = vmcover.BANK, [], vmcover.pointers(rom)
    for ids, data in repack.split_table(rom, *repack.TABLES["commentary"]):
        p = pointers[ids[0]]
        while data:
            script = vmcover.script(rom, p)
            e = {"id": f"c{ids[0]:03d}" if ids else f"c{p:04X}", "ptrs": ids, "at": f"{base + p:06X}"}
            if not ids:
                e["dead"] = True
            if not vmcover.is_fragment(p):
                e["priority"] = script[0]
            text = script[not vmcover.is_fragment(p) :]
            e["jp"] = COMMENTARY.decode(text, _inherits_hira(base + p))
            if len(script) > len(data):
                e["run_on"] = len(script) - len(data)
            out.append(e)
            p, data, ids = p + len(script), data[len(script) :], []
            assert not data or any(lo <= p < hi for lo, hi in vmcover.DEAD), f"unknown bytes at {p:04X}"
    return out


def commentary_bytes(e, text):
    if not re.search(r"\[(end|ret|goto \d+)\]$", text):
        raise ValueError("needs [end], [ret] or [goto n] last, or it runs into the next script")
    body = COMMENTARY.encode(text, _inherits_hira(int(e["at"], 16)))
    return bytes([e["priority"]] if "priority" in e else []) + body


# ---- B: staff rolls and endings ----
SPOKEN = 6  # the epilogue's lines before this one are spoken in a strip at the end of the World round (scene end_world)
ROLL = Bytecode({0: ("n", 0), 2: ("end", 0), 3: ("task", 4), 4: ("attr", 2), 5: ("stop", 0)}, 1)
ROLLS = {"staff_roll_jp": (0x024D79, 0x0253A6), "staff_roll_en": (0x025633, 0x025B0B), "endings": (0x025D54, 0x02716B),
         "epilogue": (0x028C1F, 0x028D38)}


def roll_rows(data):
    """Rows as text, each ending in [n]; the last one is the end code. The kana set goes back to katakana at each row."""
    rows, i, start = [], 0, 0
    while i < len(data):
        c = data[i]
        i += 1 + (ROLL.ops.get(c, ("", 2 if c == 1 else 0))[1])
        if c in (0, 2, 5):
            rows.append(ROLL.decode(data[start:i]))
            start = i
    assert start == len(data)
    return rows


def _codes(row):
    return "".join(m[0] for m in TOKEN.finditer(row) if m[1] is not None and m[1] != "n")


def _letters(row):
    """The row's cells: a character or a raw tile each."""
    return [m[0] for m in TOKEN.finditer(row) if m[1] is None or re.fullmatch("[0-9A-F]{2}", m[1])]


def _is_empty(row):
    return not set(_letters(row)) - {" ", "゛", "゜"}


def _fold(above, row):
    """The marks of the row above written into the row, or None when one of them has no letter under it."""
    marks = {i: c for i, c in enumerate(_letters(above)) if c != " "}
    out, cell = "", 0
    for m in TOKEN.finditer(row):
        out += m[0]
        if m[1] is None or re.fullmatch("[0-9A-F]{2}", m[1]):
            if cell in marks:
                joined = compose(out[-1] + marks.pop(cell))
                if len(joined) != 1:
                    return None
                out = out[:-1] + joined
            cell += 1
    return None if marks else out


def roll(rom, name):
    start, end = ROLLS[name]
    entries, group = [], []

    def close():
        at = f"{start + sum(len(ROLL.encode(r)) for r in done):06X}"
        first = next((i for i, r in enumerate(group) if not _is_empty(r)), None)
        if first is None:  # nothing to translate: it belongs to the line before
            entries[-1]["tail"] += "".join(group)
            return
        last = max(i for i, r in enumerate(group) if not _is_empty(r))
        lines, above, i = [], [], max(first - 1, 0)
        head, tail = "".join(group[:i]), "".join(group[last + 1 :])
        while i <= last:
            folded = _fold(group[i], group[i + 1]) if _is_empty(group[i]) and i < last and not _is_empty(group[i + 1]) else None
            if folded is not None:
                lines.append(folded)
                above.append(f"{_codes(group[i])}{len(_letters(group[i]))}")
                i += 2
            else:
                lines.append(group[i])
                above.append(None)
                i += 1
        text, stop = re.fullmatch(r"(.*)(\[(?:n|end|stop)\])", "".join(lines), re.S).groups()
        entries.append({"id": f"s{at}", "at": at, "head": head, "jp": text, "above": above, "tail": stop + tail})
        if name == "staff_roll_en":
            entries[-1]["keep"] = True

    done = []
    for i, row in enumerate(roll_rows(rom[start:end])):
        # The 14 endings are 16 rows each; one has no colour code of its own.
        if (i % 16 == 0 if name == "endings" else "[attr" in row) and group:
            close()
            done += group
            group = []
        group.append(row)
    close()
    return entries


def roll_bytes(e, text):
    lines = text.split("[n]")
    if len(lines) != len(e["above"]):
        raise ValueError(f"{e['id']}: {len(lines)} lines, the screen has {len(e['above'])}")
    out = b""
    for line, above in zip(lines, e["above"]):
        row = line
        if above is not None:
            codes, width = re.fullmatch(r"(.*?)(\d+)", above).groups()
            marks = "".join(split_mark(c)[1] or " " for c in _letters(line)) if int(width) else ""
            out += ROLL.encode(codes + marks[: int(width)].ljust(int(width)) + "[n]")
            if marks:
                row = "".join(m[0] if m[1] is not None else split_mark(m[0])[0] for m in TOKEN.finditer(line))
        out += ROLL.encode(row + "[n]")
    return ROLL.encode(e["head"]) + out[:-1] + ROLL.encode(e["tail"])  # the tail starts with the last line's end


# ---- C, D: printf strings, escapes written with a backslash ----
ESCAPE = re.compile(rb"\\(?:([*n0])|\)([01])|\[(\d+);(\d+)H|\[(\d)m|\[0(\?))|.", re.S)
NOTICES = {"n0070AA": (0x0070AA, 0x0071BE, False), "n004EFD": (0x004EFD, 0x004FF9, True),
           "n0099D4": (0x0099D4, 0x009AAC, True), "n00C731": (0x00C731, 0x00C7B8, True)}


def printf_decode(data, hira):
    out = ""
    for m in ESCAPE.finditer(data):
        simple, kana, row, col, colour, hide = m.groups()
        if simple:
            out += {b"*": "[clear]", b"n": "[n]", b"0": "[end]"}[simple]
        elif kana:
            hira = kana == b"1"
            out += "[hira]" if hira else "[kata]"
        elif row:
            out += f"[at {row.decode()} {col.decode()}]"
        elif colour:
            out += f"[colour {colour.decode()}]"
        elif hide:
            out += "[hide]"
        else:
            out += chars(hira).get(m[0][0], f"[{m[0][0]:02X}]")
    return compose(out)


def printf_encode(text, hira):
    out = b""
    for code, ch in tokens(text):
        name, *args = code.split() or [""]
        if ch:
            out += bytes([put_char(ch, hira)])
        elif name in ("hira", "kata"):
            hira = name == "hira"
            out += b"\\)1" if hira else b"\\)0"
        elif name == "at":
            out += "\\[{};{}H".format(*args).encode()
        elif name == "colour":
            out += "\\[{}m".format(*args).encode()
        else:
            out += {"clear": b"\\*", "n": b"\\n", "end": b"\\0", "hide": b"\\[0?"}.get(code) or bytes([raw(code)])
    return out


def printf_table(rom, name, prefix, hira):
    return [{"id": f"{prefix}{ids[0]:02d}", "ptrs": ids, "jp": printf_decode(data, hira)}
            for ids, data in repack.split_table(rom, *repack.TABLES[name])]


# ---- E: Grand Prix names; F: tilemaps. Tiles, not codes: katakana is code - $20, hiragana code + $20 ----
KANJI = dict(zip([*range(0x10, 0x20), 0x3A, 0x3F, 0x3B, 0x3C, 0x3D], "の万里長城香港富士火山地中海広場鈴鹿日本南"))  # tile of the lower half
# Upper halves; の (tile $10) has none, its place is the blank.
GP_CHARS = {t - 0x10: c for t, c in KANJI.items()} | {0: " "} | {c: k for c, k in ASCII.items() if c > 0x2F or c == 0x27} | KATA
SHARED = "ー・、。「」゛゜"  # drawn alike in both kana sets
TILES = {0: " ", 0x84: "、", 0xBF: "。"}  # tilemaps end their sentences with the handakuten mark


def gp_names(rom):
    return [{"id": f"g{ids[0]:02d}", "ptrs": ids, "jp": compose("".join(GP_CHARS.get(c, f"[{c:02X}]") for c in data))}
            for ids, data in repack.split_table(rom, *repack.TABLES["gp_names"])]


def gp_bytes(text):
    codes = {c: b for b, c in GP_CHARS.items()}
    return bytes(codes[ch] if ch else raw(code) for code, ch in tokens(text))


def tile_char(t, kanji, hira):
    """Tile -> (character, whether the kana set is now hiragana). A shared letter from the other set stays a raw tile."""
    if kanji and t in KANJI:
        return KANJI[t], hira
    if t in TILES:
        return TILES[t], hira
    if t in ASCII and t != 0x20:
        return ASCII[t], hira
    for is_hira, table, shift in ((False, KATA, -0x20), (True, HIRA, 0x20)):
        c = table.get(t - shift)
        if c and c not in TILES.values() and (c not in SHARED or is_hira == hira):
            return c, is_hira if c not in SHARED else hira
    return f"[{t:02X}]", hira


def char_tile(ch, kanji, hira):
    if kanji and ch in KANJI.values():
        return next(t for t, c in KANJI.items() if c == ch), hira
    if ch in TILES.values():
        return next(t for t, c in TILES.items() if c == ch), hira
    for is_hira, table, shift in ((hira, HIRA, 0x20), (False, KATA, -0x20)) if hira else ((False, KATA, -0x20), (True, HIRA, 0x20)):
        for code, c in table.items():
            if c == ch:
                return code + shift, is_hira
    if ord(ch) in ASCII:
        return ord(ch), hira
    raise ValueError(f"{ch!r} is not in the menu font")


# block(s): (kanji font loaded, lines of one text joined)
MAPS = {(0x14373E,): (False, True), (0x106C0F,): (False, True), (0x11EC23,): (False, False), (0x11ECA1,): (False, False),
        **{(b,): (True, False) for b in (0x11EE73, 0x11EF35, 0x11EFE9, 0x11F08F, 0x11F126, 0x11F1CD, 0x11F25D)}}
# The same 14 names (but for J.J.) twice, 12 cells each, voicing marks in their own cell. The second uses the font at tile $200.
NAME_MAPS = (0x1127F7, 0x112A1B)
WIDTH = 32


def _tile(data, cell):
    return int.from_bytes(data[2 * cell : 2 * cell + 2], "little") & 0x3FF


def _set_tile(data, cell, tile):
    data[2 * cell] = tile  # the high byte is palette, flips and the font's place


def _is_text(t, kanji):
    return 0x80 <= t <= 0xFF or 0x21 <= t < 0x7F or kanji and t in KANJI


def map_line(data, row, col, end, kanji):
    """Cells col..end of a row, with the voicing marks of the row above."""
    out, hira = "", False
    for x in range(col, end):
        c, hira = tile_char(_tile(data, row * WIDTH + x), kanji, hira)
        top = _tile(data, (row - 1) * WIDTH + x)
        if top in (0xBE, 0xBF):
            c = compose(c + "゛゜"[top - 0xBE])
            assert len(c) == 1, f"mark over {c} at {row},{x}"
        out += c
    return out


def maps(blocks):
    out = []
    for ats, (kanji, joined) in MAPS.items():
        data = blocks[ats[0]][1]
        for row in range(1, len(data) // (2 * WIDTH)):
            cells = [_tile(data, row * WIDTH + x) for x in range(WIDTH)]
            # Runs of text with single blanks inside. A row of marks or kanji tops only is not a line.
            runs = [m.span() for m in re.finditer(r"#+(?:\.#+)*", "".join("#" if _is_text(t, kanji) else "." for t in cells))]
            for col, end in runs:
                run = cells[col:end]
                if not any(0x80 <= t for t in run) or set(run) <= {0, 0xBE, 0xBF} or \
                        not any(0x86 <= t < 0xBE or 0xC6 <= t < 0xFE for t in run):
                    continue
                jp = map_line(data, row, col, end, kanji)
                prev = next((e for e in out if joined and e["blocks"] == [f"{ats[0]:06X}"] and e["col"] == col
                             and e["row"] + 2 * (e["jp"].count("[n]") + 1) == row), None)
                if prev:
                    prev["jp"] += "[n]" + jp
                else:
                    out.append({"id": f"m{ats[0]:06X}_{row:03d}_{col:02d}", "blocks": [f"{ats[0]:06X}"], "row": row, "col": col, "jp": jp})
    for i in range(14):
        for b in NAME_MAPS:
            tiles = [_tile(blocks[b][1], i * 12 + x) & 0xFF for x in range(12)]
            jp = compose("".join({0xFE: "゛", 0xFF: "゜"}.get(t) or tile_char(t, False, False)[0] for t in tiles))
            if b == NAME_MAPS[1] and jp == out[-1]["jp"]:
                out[-1]["blocks"].append(f"{b:06X}")
            else:
                out.append({"id": f"m{b:06X}_{i:02d}", "blocks": [f"{b:06X}"], "row": i, "col": 0, "jp": jp})
    return out


def map_put(e, text, data):
    """Clear the Japanese, then write the text over it."""
    names = int(e["blocks"][0], 16) in NAME_MAPS
    kanji = not names and MAPS[int(e["blocks"][0], 16),][0]

    def cells(s):
        """(cell, tile) of every tile the text needs."""
        for n, line in enumerate(s.split("[n]")):
            at, x, hira = e["row"] * 12 if names else (e["row"] + 2 * n) * WIDTH + e["col"], -1, False
            for code, ch in tokens(line):
                if ch in MARKS and ch and x >= 0 and split_mark(compose(last + ch))[1]:
                    if names:
                        x += 1
                        yield at + x, 0xFE + "゛゜".index(ch)
                    else:
                        yield at + x - WIDTH, 0xBE + "゛゜".index(ch)
                    continue
                x, last = x + 1, ch
                tile, hira = (raw(code), hira) if code else char_tile(ch, kanji, hira)
                yield at + x, tile
                if kanji and ch in KANJI.values():
                    yield at + x - WIDTH, tile - 0x10

    for cell, _ in cells(e["jp"]):
        _set_tile(data, cell, 0)
    for cell, tile in cells(text):
        if data[2 * cell]:
            raise ValueError(f"{e['id']}: runs into what is drawn at cell {cell}")
        _set_tile(data, cell, tile)


# ---- H: the challengers' three lines: words, each the address of a letter in the font's copy at $7F:4432; $FFFF ends ----
CHALLENGE = (0x028491, 0x0284EB)
FONT_COPY = 0x4432


def challenge(rom):
    out, at = [], CHALLENGE[0]
    while at < CHALLENGE[1]:
        end = next(i for i in range(at, CHALLENGE[1], 2) if rom[i : i + 2] == b"\xff\xff")
        tiles = [(int.from_bytes(rom[i : i + 2], "little") - FONT_COPY) // 32 for i in range(at, end, 2)]
        out.append({"id": f"h{len(out):02d}", "at": f"{at:06X}", "jp": compose("".join(HIRA.get(t - 0x20) or ASCII[t] for t in tiles))})
        at = end + 2
    return out


def challenge_bytes(text):
    codes = [put_char(ch, True) for _, ch in tokens(text)]
    return b"".join((FONT_COPY + 32 * (c + 0x20 if c >= 0x80 else c)).to_bytes(2, "little") for c in codes) + b"\xff\xff"


# ---- the whole game ----
def extract(rom, parts):
    files = {"commentary": commentary(rom), **{name: roll(rom, name) for name in ROLLS}, "challenge": challenge(rom)}
    files["notices"] = printf_table(rom, "backup_errors", "b", True) + [
        {"id": i, "at": f"{a:06X}", "jp": printf_decode(rom[a:b], True), **({"keep": True} if english else {})}
        for i, (a, b, english) in NOTICES.items()]
    files["driver_names"] = printf_table(rom, "driver_names", "d", False)
    files["driver_names_short"] = printf_table(rom, "driver_names_short", "e", False)
    files["gp_names"] = gp_names(rom)
    files["maps"] = maps(parts["blocks"])
    for entries in files.values():
        for e in entries:
            e["en"] = ""
    return files


def load():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(SCRIPT.glob("*.json"))}


def insert(parts, files):
    """Write the script into `parts`: pointer tables, tilemap blocks, and parts["texts"] = {start: (end, bytes)}."""
    def each(name, encode):
        for e in files[name]:
            try:
                yield e, encode(e, e["en"] or e["jp"])
            except (ValueError, KeyError, IndexError) as err:
                raise ValueError(f"script/{name}.json {e['id']}: {err}") from err

    tables, texts = parts["tables"], parts.setdefault("texts", {})
    scripts, following = [], b""
    for e, b in reversed(list(each("commentary", commentary_bytes))):
        n = e.get("run_on", 0)
        if n and not e["en"] and following.startswith(b[-n:]):  # else the next script is English: keep a copy of the end
            b = b[:-n]
        scripts.insert(0, (e["ptrs"], b))
        following = b + following
    tables["commentary"] = scripts
    for name, (start, end) in ROLLS.items():
        texts[start] = end, b"".join(b for _, b in each(name, roll_bytes))
    texts[CHALLENGE[0]] = CHALLENGE[1], b"".join(b for _, b in each("challenge", lambda e, text: challenge_bytes(text)))
    for e, b in each("notices", lambda e, text: printf_encode(text, True)):
        if "ptrs" not in e:
            texts[NOTICES[e["id"]][0]] = NOTICES[e["id"]][1], b
    tables["backup_errors"] = [(e["ptrs"], b) for e, b in each("notices", lambda e, text: printf_encode(text, True)) if "ptrs" in e]
    for name in ("driver_names", "driver_names_short"):
        tables[name] = [(e["ptrs"], b) for e, b in each(name, lambda e, text: printf_encode(text, False))]
    tables["gp_names"] = [(e["ptrs"], b) for e, b in each("gp_names", lambda e, text: gp_bytes(text))]
    blocks = parts["blocks"]

    def put(e, text):
        for b in e["blocks"]:
            end, data = blocks[int(b, 16)]
            data = bytearray(data)
            map_put(e, text, data)
            blocks[int(b, 16)] = end, bytes(data)

    list(each("maps", put))


if __name__ == "__main__":
    if sys.argv[1:] != ["dump"]:
        sys.exit(__doc__)
    from build import ROM
    rom = ROM.read_bytes()
    SCRIPT.mkdir(exist_ok=True)
    for name, entries in extract(rom, repack.unpack(rom)).items():
        path = SCRIPT / f"{name}.json"
        if path.exists():
            print(f"kept {path.name}")
            continue
        path.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {path.name}: {len(entries)} entries")
