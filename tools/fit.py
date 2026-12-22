"""fit.py: which box each text lands in, and whether its English fits.

    python -X utf8 tools/fit.py [--marker] [--tsv OUT.tsv]    exit 1 when an English line is too wide or has too many lines

The width of each box is line_max in docs/boxes.tsv: pixels of the narrow font (tools/thin_font.txt) where wrap is "px",
else cells of the game's 8x8 font. --tsv writes the table for the skill's boxes.py; --marker checks the marker text.
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

import menufont
import textfmt
import thinfont

ROOT = Path(__file__).resolve().parents[1]
BOXES = ROOT / "docs/boxes.tsv"
CODE = re.compile(r"\[([^\]\n]*)\]")

# Lines a box has room for, where that is not simply the number of lines in the original
LINES = {"mode_help": 2, "class_result": 2, "ending": 8}


def group(name, e):
    """The box (row of docs/boxes.tsv) an entry of script/<name>.json is drawn in."""
    if name == "commentary":  # the podium and the endings start scripts 2-68 only, the races the others
        return "comm_podium" if not e["ptrs"] or e["ptrs"][0] < 69 else "comm_race"
    if name == "notices":
        return "backup_error" if e["id"][0] == "b" else "sample_notice"
    if name == "challenge":  # as many sprites as the original has letters
        return f"challenge_{e['id'][-1]}"
    if name == "maps":
        block, row = e["blocks"][0], e["row"]
        return {"14373E": "mode_vs_type" if e["col"] != 4 else "mode_vs_help" if row == 150 else "mode_help", "106C0F": "class_result",
                "11EC23": "which_mode" if e["col"] == 8 else "which_mode_option",
                "11ECA1": "which_mode" if e["col"] == 8 else "which_mode_option", "11F25D": "field_name", "1127F7": "driver_file",
                "112A1B": "driver_file"}.get(block) or ("round_area" if e["col"] == 4 else "round_course")
    return {"driver_names": "driver_full", "driver_names_short": "driver_short", "gp_names": "gp_name", "endings": "ending",
            "epilogue": "epilogue", "staff_roll_jp": "staff_roll"}[name]


def line_group(g, i):
    """The box of line i: the epilogue starts in another one."""
    return "epilogue_spoken" if g == "epilogue" and i < textfmt.SPOKEN else g


def boxes():
    out = {}
    for line in BOXES.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            g, wrap, line_max, *_ = line.split("\t")
            out[g] = wrap, int(line_max)
    return out


def plain(text):
    return CODE.sub("", text)


def commentary_lines(text, fragments, seen=()):
    """The lines a script draws: (pixels, text) each, with the longest name a [var] can insert. Ends at its last code."""
    lines, now, row = [], "", 0

    def close():
        nonlocal now
        lines.append((thinfont.width(now), now))
        now = ""

    for code, ch in textfmt.tokens(text):
        op, *args = code.split() or [""]
        if ch:
            now += ch
        elif op == "n":
            close()
            row += 1
            if row == 2:
                raise ValueError("third line: [wait n] or [clear] has to come first")
        elif op in ("wait", "clear", "goto"):
            close()
            row = 0
        elif op == "var":
            base = int(args[1])
            if base in seen:
                raise ValueError(f"[{code}] calls itself")
            variants = [commentary_lines(t, fragments, (*seen, base)) for t in table(base, fragments)]
            if not variants:
                raise ValueError(f"[{code}]: no English in that table yet")
            before, ends = now, []
            for (_, first), *more in variants:  # the first line joins this one, the last one goes on after the code
                lines.append((thinfont.width(before + first), before + first))
                lines += more
                ends.append(more[-1][1] if more else before + first)
            now = max(ends, key=thinfont.width)
    close()
    return lines


VAR_TABLES = [69, 83, 97, 105, 119, 125, 145, 175, 191, 206, 214, 226, 237, 248, 256]  # first script of each (docs/re/text.md)


def table(base, fragments):
    end = next(b for b in VAR_TABLES if b > base) if base in VAR_TABLES[:-1] else base + 1
    return [fragments[i] for i in range(base, end) if i in fragments]


def fragments_of(commentary):
    """{script number: English} of the names and numbers a [var] inserts."""
    return {p: e["en"] for e in commentary for p in e["ptrs"] if e["en"] and "priority" not in e}


def misfits(name, e, en, limits, fragments):
    """What is wrong with `en` in the box of entry e of script/<name>.json."""
    g = group(name, e)
    if g not in limits:
        return [f"no row for {g} in {BOXES.name}"]
    wrap, limit = limits[g]
    try:
        lines = commentary_lines(en, fragments) if name == "commentary" else \
            [(thinfont.width(s) if wrap == "px" else len(s), s) for s in map(plain, re.split(r"\[n\]", en))]
        if g in menufont.SQUEEZED:
            lines = [(w if w <= limit else menufont.cells(s, g), s) for w, s in lines]
    except ValueError as err:
        return [str(err)]
    wide = {(w, s) for i, (w, s) in enumerate(lines) if w > limits[line_group(g, i)][1]}
    if any("[var" in en for _ in wide):  # one line with each name of a table: the widest says it all
        wide = {max(wide)}
    bad = [f"{w} > {limit} {'px' if wrap == 'px' else 'cells'}: {s}" for w, s in sorted(wide)]
    if name != "commentary" and len(lines) > LINES.get(g, e["jp"].count("[n]") + 1):
        bad.append(f"{len(lines)} lines")
    return bad


def check(files):
    """Every misfit as (id, message)."""
    limits, fragments = boxes(), fragments_of(files["commentary"])
    return [(e["id"], m) for name, entries in files.items() for e in entries if e["en"] and not e.get("keep")
            for m in misfits(name, e, e["en"], limits, fragments)]


HALF = {unicodedata.normalize("NFKC", chr(c)): chr(c) for c in range(0xFF61, 0xFF9E)}


def one_cell(text):
    """Kana as half-width katakana without voicing marks: boxes.py counts full-width letters as two cells, but this game's
    kana take one, like its Latin letters, and the marks sit in the row above."""
    text = "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in text)
    return "".join(HALF.get(c, c) for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


def tsv(files):
    """id, group, jp, en as the skill's boxes.py wants them. The Japanese is cut where the original engines wrap."""
    rows = []
    for name, entries in files.items():
        for e in entries:
            if e.get("keep"):
                continue
            g = group(name, e)
            jp, en = ([s.rstrip() for s in plain(re.sub(r"\[(n|wait \d+|clear)\]", "\n", e[k])).split("\n")] for k in ("jp", "en"))
            if name in ("epilogue", "staff_roll_jp"):  # spaces in front only place a line, and the build centres the English
                jp = [s.lstrip() for s in jp]
            if g in menufont.SQUEEZED:  # boxes.py counts letters; a name set tighter takes fewer cells than it has letters
                en = ["x" * menufont.cells(s, g) if len(s) > boxes()[g][1] else s for s in en]
            cut = textfmt.SPOKEN if g == "epilogue" else 0
            for i, part in enumerate((slice(cut, None), slice(0, cut))[: 2 if cut else 1]):
                rows.append("\t".join((e["id"] + "#2" * i, line_group(g, part.start), one_cell("\\n".join(jp[part])), "\\n".join(en[part]))))
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--tsv", type=Path)
    a = ap.parse_args()
    files = textfmt.load()
    if a.marker:
        import marker
        marker.fill(files, True)
    if a.tsv:
        a.tsv.parent.mkdir(parents=True, exist_ok=True)
        a.tsv.write_text(tsv(files), encoding="utf-8", newline="\n")
    bad = check(files)
    for i, m in bad:
        print(f"{i}: {m}")
    print(f"{sum(bool(e['en']) for es in files.values() for e in es)} English entries, {len(bad)} misfits")
    sys.exit(bool(bad))
