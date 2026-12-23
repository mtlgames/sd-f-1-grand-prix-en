"""Phase 4: script/ holds all the game's text, and the Japanese in it encodes back to the original bytes."""
import copy
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import lz  # noqa: E402
import repack  # noqa: E402
import textfmt  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="ROM absent")


@pytest.fixture(scope="module")
def rom():
    return build.ROM.read_bytes()


@pytest.fixture(scope="module")
def unpacked(rom):
    return repack.unpack(rom)


@pytest.fixture(scope="module")
def japanese(rom, unpacked):
    """script/ as the dump writes it, no English."""
    return textfmt.extract(rom, unpacked)


def wipe(rom, unpacked, files):
    """The ROM and the unpacked blocks with every extracted text gone."""
    out, blocks = bytearray(rom), {at: (end, bytearray(d)) for at, (end, d) in unpacked["blocks"].items()}
    ranges = [textfmt.CHALLENGE, *textfmt.ROLLS.values(), *(n[:2] for n in textfmt.NOTICES.values()), *((at, end) for at, (end, _) in blocks.items())]
    for table, count, start, end in repack.TABLES.values():
        ranges += [(table, table + 2 * count), (start, end)]
    for start, end in ranges:
        out[start:end] = bytes(end - start)
    for e in files["maps"]:
        for b in e["blocks"]:
            blank = "[n]".join(" " for _ in e["jp"].split("[n]"))
            textfmt.map_put(e, blank, blocks[int(b, 16)][1])
    return bytes(out), {at: (end, bytes(d)) for at, (end, d) in blocks.items()}


def test_script_files_still_hold_the_original_japanese(japanese):
    files = textfmt.load()
    assert files.keys() == japanese.keys()
    for name, entries in files.items():
        mine = [{k: v for k, v in e.items() if k in o and k != "en"} for e, o in zip(entries, japanese[name])]
        assert mine == [{k: v for k, v in o.items() if k != "en"} for o in japanese[name]], name
        assert len(entries) == len(japanese[name]) and len({e["id"] for e in entries}) == len(entries), name


def test_japanese_encodes_back_to_the_original_rom(rom, unpacked, japanese):
    """All text ranges are wiped first, so a byte that no entry holds shows up as a difference."""
    bare, blocks = wipe(rom, unpacked, japanese)
    parts = {"blocks": blocks, "tables": {}}
    textfmt.insert(parts, japanese)
    # Offsets, not `a == b`: pytest takes minutes to describe two different megabytes.
    assert not [hex(at) for at, block in parts["blocks"].items() if block != unpacked["blocks"][at]]
    new = repack.repack(bare, parts)
    assert len(new) == len(rom) and not [hex(i) for i in range(0, len(rom), 16) if new[i : i + 16] != rom[i : i + 16]]


def test_no_text_hides_in_raw_bytes(japanese):
    """A [XX] escape must not be kana that nobody will translate."""
    escapes = {(e["id"], x) for es in japanese.values() for e in es for x in re.findall(r"\[[0-9A-F]{2}\]", e["jp"])}
    # the 2x3-tile picture inside a staff name, and one comma in the other kana set
    picture = {(i, f"[{t}]") for i in ("s024E1B", "s0256A0") for t in ("18", "19", "1A", "1B", "1C", "1D")}
    assert escapes == picture | {("m14373E_054_04", "[C4]")}


def test_no_kana_left_in_the_text_maps(rom, unpacked, japanese):
    _, blocks = wipe(rom, unpacked, japanese)
    for at in [a for ats in textfmt.MAPS for a in ats] + list(textfmt.NAME_MAPS):
        data = blocks[at][1]
        assert not [hex(i) for i in range(0, len(data), 2) if data[i] >= 0x80 and at in textfmt.NAME_MAPS
                    or data[i] >= 0x80 and not data[i + 1] & 3], hex(at)


@pytest.fixture(scope="module")
def found(japanese):
    """Search a ROM and its blocks for every kana word of 5+ codes, as text codes and as tiles, with and without its marks."""
    words = {w for es in japanese.values() for e in es
             for w in re.findall("[ぁ-んァ-ヴー]+", re.sub(r"\[[^\]]*\]", " ", e["jp"]))}
    forms = {}
    for w in words:
        for marks in (True, False):
            hira = w[0] < "ァ"
            letters = [c for ch in w for c in textfmt.split_mark(ch) if c and (marks or c not in textfmt.MARKS)]
            try:
                codes = [textfmt.put_char(c, hira) for c in letters]
            except ValueError:  # both kana sets in one word: its halves are found as other words
                continue
            if len(codes) >= 5:
                forms[bytes(codes)] = w
                forms[bytes(c + (0x20 if hira else -0x20) & 0xFF for c in codes)] = w
    assert len(forms) > 300

    def search(rom, blocks):
        data = b"".join(d for _, d in blocks.values())
        # Only runs of 5+ codes from $80 up can hold a word: searching those is fast.
        runs = b"\0".join(r for p in (rom, rom[::2], rom[1::2], data, data[::2], data[1::2])
                          for r in re.findall(rb"[\x80-\xff]{5,}", p) if len(set(r)) > 2)
        return [(w, code.hex()) for code, w in forms.items() if code in runs]

    return search


def test_no_second_copy_of_a_known_word(rom, unpacked, japanese, found):
    assert len(found(rom, unpacked["blocks"])) > 150  # the search works
    assert not found(*wipe(rom, unpacked, japanese))


def test_no_japanese_word_is_left_in_the_english_rom(rom, unpacked, found):
    """Only the old places of text that moved still hold any; their readers are repointed (docs/re/engine.md, Old text)."""
    new = bytearray(build.build())
    blocks = {}
    for at in unpacked["blocks"]:
        far = new[at + 2]  # bank of a block that moved: its header is absolute, 6 bytes before the control stream
        start = (far - 0xC0 << 16) + int.from_bytes(new[at : at + 2], "little") - 6 if far else at
        blocks[at] = 0, bytes(lz.decompress(new, start)[0])
    assert not found(b"", blocks)
    assert found(new, {})
    for start, end in ((0x02A800, 0x02E32F), repack.TABLES["gp_names"][2:], *textfmt.ROLLS.values()):
        for i in range(start, end):
            if new[i] == rom[i]:
                new[i] = 0
    assert not found(bytes(new), {})


def test_english_goes_into_the_rom(rom, unpacked, japanese):
    files = copy.deepcopy(japanese)
    entry = {e["id"]: e for es in files.values() for e in es}
    entry["c067"]["en"] = "I see.[goto 1]"  # c065 ends inside it: now it needs a copy of that end
    entry["c083"]["en"] = "Mika[ret]"  # the end of c069 (voice sample, then the name), which stays Japanese here
    entry["c003"]["en"] = "Oh![end]"
    entry["g00"]["en"] = "'95 BRAZIL GP"
    entry["m11EE73_007_04"]["en"] = "USA"
    entry["m1127F7_00"]["en"] = "Mika"
    entry["s0251AF"]["en"] = "[attr 0 4]  Hira[n]  Dibu"
    parts = {"blocks": dict(unpacked["blocks"]), "tables": {}}
    textfmt.insert(parts, files)
    new = repack.repack(rom, {"blocks": {}, "tables": parts["tables"], "texts": parts["texts"]})
    pointers = textfmt.vmcover.pointers(new)
    script = [textfmt.vmcover.BANK + p for p in pointers]
    assert new[script[65] :].startswith(rom[0x02B4BF:0x02B4C5]) and new[script[67] :].startswith(b"\x01I see.\x01\x01")
    assert new[script[83] :].startswith(b"Mika\x09") and new[script[69] :].startswith(rom[0x02DED8:0x02DEDE])
    assert new[script[3] :].startswith(b"\x01Oh!\x00")
    assert repack.split_table(new, *repack.TABLES["gp_names"])[0] == ([0], b"'95\0BRAZIL\0GP")
    assert b"  Hira" in new[0x0251AF:0x0251F8]
    assert parts["blocks"][0x11EE73][1][64 * 7 + 8 : 64 * 7 + 16 : 2] == b"USA\0"
    for block in textfmt.NAME_MAPS:
        assert parts["blocks"][block][1][:24:2] == b"Mika".ljust(12, b"\0")


@pytest.mark.parametrize("name,id,text", [
    ("commentary", "c003", "[bogus][end]"), ("commentary", "c003", "[wait][end]"), ("commentary", "c003", "é[end]"),
    ("commentary", "c003", "no end"),
    ("staff_roll_jp", "s0251AF", "one line"), ("maps", "m11EE73_007_04", "A name that runs into the next"), ("gp_names", "g00", "é")])
def test_text_the_engine_cannot_draw_is_refused(unpacked, japanese, name, id, text):
    files = copy.deepcopy(japanese)
    next(e for e in files[name] if e["id"] == id)["en"] = text
    with pytest.raises(ValueError, match=f"{name}.json {id}"):
        textfmt.insert({"blocks": dict(unpacked["blocks"]), "tables": {}}, files)
