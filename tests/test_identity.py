"""Phase 3: unpack and repack with no edits gives the original ROM, and an edit moves the pointers after it."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import lz  # noqa: E402
import repack  # noqa: E402

needs_rom = pytest.mark.skipif(not build.ROM.is_file(), reason="ROM absent")


@needs_rom
def test_repack_without_edits_is_the_original():
    rom = build.ROM.read_bytes()
    parts = repack.unpack(rom)
    assert len(parts["blocks"]) == 372
    # Wipe all that repack() must write, so that nothing passes by being left alone.
    wiped = bytearray(rom)
    ranges = [(at, end) for at, (end, _) in parts["blocks"].items()] + [(0x7FDC, 0x7FE0)]
    for table, count, start, end in repack.TABLES.values():
        ranges += [(table, table + 2 * count), (start, end)]
    for start, end in ranges:
        wiped[start:end] = bytes(end - start)
    assert repack.repack(wiped, parts) == rom


@needs_rom
def test_edited_text_moves_the_pointers_and_overflow_is_refused():
    rom = build.ROM.read_bytes()
    tables = {"gp_names": repack.unpack(rom)["tables"]["gp_names"]}
    (ids0, first), (ids1, second) = tables["gp_names"][:2]
    tables["gp_names"][0] = ids0, first[:-2]
    new = repack.repack(rom, {"blocks": {}, "tables": tables})
    moved = repack.split_table(new, *repack.TABLES["gp_names"])
    assert moved[0] == (ids0, first[:-2]) and moved[1] == (ids1, second)
    tables["gp_names"][0] = ids0, first + b"!"
    with pytest.raises(ValueError, match="1 bytes too long"):
        repack.repack(rom, {"blocks": {}, "tables": tables})


@pytest.mark.parametrize("data", [b"", b"a", b"ab" * 700, bytes(9000), bytes(range(256)) * 40,
                                  b"xy" + bytes(range(256)) * 32 + b"xy" + b"q" * 5], ids=len)
def test_any_data_survives_the_packer(data):
    packed = lz.compress(data)
    assert lz.decompress(packed + bytes(4), 0) == (data, len(packed))
