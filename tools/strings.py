"""strings.py: where the finished ROM keeps each English text, for the coverage gate (the skill's textcover.py, tools/tour.py).

write(rom, files) makes build/strings.tsv (id, hex address) and build/text.tsv (id, en; the skill's qa_gate.py scope).
The address is the first byte the game reads for the text, in $C0-$FF, except:
    commentary    its entry in the pointer table at $E0:0000. An id per pointer: c065, then c065_66 for its other numbers
    maps          no address, they are cells of an unpacked block: block, row, column as one number (14373E 16 04)
                  tour.py logs it when it finds the cells in video memory
"""
from pathlib import Path

import english
import fit
import repack
import textfmt

BUILD = Path(__file__).resolve().parents[1] / "build"


def map_key(block, row, col):
    return block << 16 | row << 8 | col


def addresses(rom, files):
    """[(id, address, English)] of every text the build put in."""
    out = []

    def add(i, at, en):
        out.append((i, at, en))

    for e in files["commentary"]:
        if fit.plain(e["en"]).strip():
            for n, p in enumerate(e["ptrs"]):
                add(e["id"] + f"_{p}" * (n > 0), 0xC00000 + english.COMMENTARY + 2 * p, e["en"])
    for name in ("driver_names", "driver_names_short", "notices"):
        table, count, *_ = repack.TABLES["backup_errors" if name == "notices" else name]
        for e in files[name]:
            if e.get("keep") or not fit.plain(e["en"]).strip():
                continue
            if "ptrs" in e:
                at = table + 2 * e["ptrs"][0]
                add(e["id"], 0xC00000 + (table & ~0xFFFF) + int.from_bytes(rom[at : at + 2], "little"), e["en"])
            else:
                add(e["id"], 0xC00000 + textfmt.NOTICES[e["id"]][0], e["en"])
    for n, e in enumerate(files["gp_names"]):
        add(e["id"], 0xC00000 + english.GP_STRIPS + 32 * english.GP_CELLS * n, e["en"])
    at = 0xC00000 + textfmt.CHALLENGE[0]
    for e in files["challenge"]:
        add(e["id"], at, e["en"])
        at += 2 * english.challenge_cells(e) + 2
    half = 32 * (4 * english.ENDING_CELLS + english.NAME_CELLS)
    for n, e in enumerate(files["endings"]):  # what the driver says as champion, and else
        for k, what in enumerate(("won", "lost")):
            add(f"{e['id']}_{what}", 0xC00000 + english.ENDINGS + (2 * n + k) * half, e["en"])
    at = english.ROLLS
    for name in ("staff_roll_jp", "epilogue"):
        for e in files[name]:
            data = textfmt.roll_bytes(english.lowered(e), english.centred(e, textfmt.SPOKEN if name == "epilogue" else 0))
            at = rom.index(data, at, english.ROLLS_END)
            add(e["id"], 0xC00000 + at, e["en"])
            at += len(data)
    for e in files["maps"]:
        for b in e["blocks"]:
            add(e["id"] + f"_{b}" * (b != e["blocks"][0]), map_key(int(b, 16), e["row"], e["col"]), e["en"])
    return out


def write(rom, files):
    rows = addresses(rom, files)
    assert len({a & 0xFFFFFFFF for _, a, _ in rows}) == len(rows), "two texts at one address"  # textcover.py keeps 32 bits
    (BUILD / "strings.tsv").write_text("".join(f"{i}\t{a:X}\n" for i, a, _ in rows), encoding="utf-8", newline="\n")
    (BUILD / "text.tsv").write_text("id\ten\n" + "".join(f"{i}\t{en}\n" for i, _, en in rows), encoding="utf-8", newline="\n")
