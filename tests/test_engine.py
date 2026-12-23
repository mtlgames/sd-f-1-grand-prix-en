"""Phase 5: the English ROM holds what the engine changes read, touches nothing else, and refuses text that does not fit."""
import copy
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import english  # noqa: E402
import fit  # noqa: E402
import graphics  # noqa: E402
import lz  # noqa: E402
import marker  # noqa: E402
import repack  # noqa: E402
import romdiff  # noqa: E402
import textfmt  # noqa: E402
import thinfont  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="ROM absent")


@pytest.fixture(scope="module")
def rom():
    return build.ROM.read_bytes()


@pytest.fixture(scope="module")
def files():
    f = textfmt.load()
    marker.fill(f, True)
    return f


@pytest.fixture(scope="module")
def new(rom, files):
    return english.build(rom, files)


def entry(files, i):
    return next(e for es in files.values() for e in es if e["id"] == i)


@pytest.mark.parametrize("marked", [False, True])
def test_only_the_planned_places_change(rom, new, files, marked):
    if not marked:
        new, files = build.build(), textfmt.load()
    allowed = [(0x200000, 0x240000),  # banks $E0-$E3; the rest of the new 2 MB stays $FF
               (0x7FD7, 0x7FD8), (0x7FDC, 0x7FE0), (0x011324, 0x011326),
               (0x02A800, 0x02E32F), (0x03DDE0, 0x03DE80),                       # new code, rolls
               *((a, a + 4) for a in (0x027DDE, 0x027DE3, 0x027E67, 0x027E73, 0x027EAC, 0x027EBF, 0x027F5A, 0x027F86, 0x027F9B,
                                      0x02803E, 0x028047, 0x028081, 0x025D0A, 0x037C22)),
               textfmt.CHALLENGE, *((a, a + 3) for a in (0x028470, 0x027F74, 0x027F79, 0x027FC7, 0x027FCB, 0x0280DA, 0x024ADC, 0x0255BC, 0x0255C2, 0x0286EA)),
               *((a + n, a + n + 1) for a in (0x02016E, 0x0201CC, 0x023345, 0x0233A7) for n in (6, 15)),
               *((s, e) for t in ("backup_errors", "driver_names", "driver_names_short") for s, e in [repack.TABLES[t][2:]]),
               *((t, t + 2 * n) for t, n, *_ in (repack.TABLES[k] for k in ("backup_errors", "driver_names", "driver_names_short"))),
               textfmt.NOTICES["n0070AA"][:2]]
    blocks = {at: end for at, end, _ in lz.scan(rom)}
    allowed += [(b, blocks[b]) for b in {english.FONT, english.KANJI_FONT, *(int(b, 16) for e in files["maps"] for b in e["blocks"])}]
    unpacked = {at: (end, bytearray(data)) for at, end, data in lz.scan(rom)}
    allowed += [(at, at + len(data)) for at, data in graphics.draw(rom, unpacked).items()]
    allowed += [(at, unpacked[at][0]) for at, _, data in lz.scan(rom) if unpacked[at][1] != data]
    assert len(new) == 0x400000 and not romdiff.check(rom, new, [range(s, e) for s, e in allowed], [])[0]


def test_scripts_and_font_are_where_the_code_reads_them(new, files):
    for e in files["commentary"]:
        for p in e["ptrs"]:
            at = english.COMMENTARY + int.from_bytes(new[english.COMMENTARY + 2 * p : english.COMMENTARY + 2 * p + 2], "little")
            data = textfmt.commentary_bytes(e, e["en"])
            assert new[at : at + len(data)] == data
    for ch in "Agj.":
        n = ord(ch) - 0x20
        assert new[english.ADVANCES + n] == thinfont.advance(ch)
        for shift in range(8):
            at = english.GLYPHS + (shift * 96 + n) * 64
            assert new[at : at + 64] == thinfont.tiles(thinfont.pixels(ch, 16, shift))


def test_a_block_that_outgrew_its_slot_unpacks_from_its_new_place(rom, new):
    ctrl, bank, data = (int.from_bytes(new[english.FONT + a : english.FONT + b], "little") for a, b in ((0, 2), (2, 3), (3, 5)))
    assert bank >= 0xE3
    base = (bank - 0xC0 << 16) + ctrl - 6  # the packer puts the control stream 6 bytes in
    out, _ = lz.decompress(new, base)
    old, _ = lz.decompress(rom, english.FONT)
    assert len(out) == len(old) and out[: 2 + 32 * 0x80] == old[: 2 + 32 * 0x80]  # letters and digits as they were
    assert out[2 + 32 * 0x80 : 2 + 32 * 0x82] == thinfont.strip("Mika Bowwow", 12)[:64]


@pytest.mark.parametrize("marked", [False, True])
def test_long_names_leave_the_tiles_of_the_best_times_alone(rom, files, marked):
    maps = files["maps"] if marked else textfmt.load()["maps"]
    blocks = {at: (end, bytearray(data)) for at, (end, data) in repack.unpack(rom)["blocks"].items()}
    old = bytes(blocks[english.KANJI_FONT][1])
    assert english.squeezed(maps, blocks) or marked
    new = blocks[english.KANJI_FONT][1]
    assert marked or new != old
    assert not [ch for ch in "'.0123456789" if new[32 * ord(ch) : 32 * ord(ch) + 32] != old[32 * ord(ch) : 32 * ord(ch) + 32]]


def test_moved_blocks_never_cross_a_bank(rom):
    noise = random.Random(1).randbytes(9000)
    out = repack.repack(rom.ljust(0x400000, b"\xff"), {"blocks": {0x11F25D: (0x11F2A0, noise)}, "tables": {}}, 0x23F000)
    assert out[0x11F25F] == 0xE4 and lz.decompress(out, 0x240000)[0] == noise
    with pytest.raises(ValueError, match="too long"):
        repack.repack(rom, {"blocks": {0x11F25D: (0x11F2A0, noise)}, "tables": {}})


@pytest.mark.parametrize("i,text,why", [
    ("c003", "[face 0]" + "W" * 25 + "[end]", "px"),
    ("c003", "One[n]two[n]three[end]", "third line"),
    ("c263", "Oh, a very long remark about [var 0 69][goto 1]", "px"),
    ("g00", "'95 Great Britain and Ireland GP", "px"),
    ("m11EE73_005_13", "A course with a long name", "px"),
    ("s028C1F", "This is too long for the strip", "cells"),  # fits the epilogue's later lines
    ("s025D54", "[n]".join("123456789"), "9 lines")])
def test_text_that_does_not_fit_is_reported(files, i, text, why):
    assert not fit.check(files)
    f = copy.deepcopy(files)
    entry(f, i)["en"] = text
    assert [(e, why in m) for e, m in fit.check(f)] == [(i, True)]


def test_a_wait_or_clear_makes_room_for_new_lines(files):
    f = copy.deepcopy(files)
    entry(f, "c003")["en"] = "One[n]two[wait 60]three[n]four[clear]five[end]"
    assert not fit.check(f)


def test_too_many_driver_name_tiles_are_refused(files):
    f = copy.deepcopy(files)
    for n, e in enumerate(f["driver_names"][:14]):
        e["en"] = chr(65 + n) * 6 + chr(97 + n) * 9
    with pytest.raises(ValueError, match="128"):
        english.names(f, bytearray(2 + 32 * 256))


def test_the_marker_build_shows_every_glyph_in_both_boxes(files):
    for i in marker.TORTURE:
        assert set(fit.plain(entry(files, i)["en"])) == set(thinfont.GLYPHS)


def test_every_box_is_measured():
    rows = [s.split("\t") for s in fit.BOXES.read_text(encoding="utf-8").splitlines() if s and not s.startswith("#")]
    assert not [r[0] for r in rows if not r[4].startswith("measured")]


def test_every_marker_shows_its_id(files):
    for name, entries in files.items():
        for e in entries:
            if name in ("commentary", "gp_names"):
                assert e["id"] in e["en"] or not re.search("[ぁ-ヿ0-9]", fit.plain(e["jp"])), e["id"]
            if not e.get("keep"):
                assert not re.search("[ぁ-ヿ]", e["en"]), e["id"]
