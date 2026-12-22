"""The main claims of docs/re/ checked against the ROM: LZ blocks, their callers, text streams, free space."""
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import lz  # noqa: E402
import mapdump  # noqa: E402

pytestmark = pytest.mark.skipif(not lz.ROM.is_file(), reason="ROM absent")


@pytest.fixture(scope="module")
def rom():
    return lz.ROM.read_bytes()


@pytest.fixture(scope="module")
def blocks(rom):
    return {at: data for at, _, data in lz.scan(rom)}


def test_every_fixed_decompressor_call_hits_a_block(rom, blocks):
    assert len(blocks) == 372
    calls = re.findall(rb"\xf4(.)\x00\xf4(..)\x22\xb5\xae\x00", rom[:0x40000], re.S)
    starts = [(bank[0] & 0x1F) << 16 | int.from_bytes(a, "little") if bank[0] >= 0xC0
              else (bank[0] & 0x3F) << 15 | int.from_bytes(a, "little") & 0x7FFF for bank, a in calls]
    assert len(starts) == 172
    assert not [hex(s) for s in starts if s not in blocks]


def test_mode_select_help_decodes(blocks):
    text = ["".join(c or " " for c in chars) for _, _, chars in mapdump.rows(blocks[0x14373E])]
    assert any("ﾗｳﾝﾄをかちぬくﾓｰﾄてす" in t for t in text)


def test_commentary_scripts_cover_their_range():
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/vmcover.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("start,end", [(0x4D79, 0x53A6), (0x5633, 0x5B0B), (0x5D54, 0x716B), (0x8C1F, 0x8D38)])
def test_screen_text_streams_end_where_documented(rom, start, end):
    size = {0: 1, 1: 3, 2: 1, 3: 5, 4: 3, 5: 1}
    a = start
    while True:
        c = rom[0x20000 + a]
        a += size[c] if c < 0x0F else 1  # KeyError: a code the engine doesn't have
        if c in (2, 5):
            break
    assert a == end


def test_free_space_is_filled_with_its_page_number(rom):
    for at, n in ((0xC90E, 0x36F1), (0x3DDE0, 0x221F), (0xAE3D8, 0x1C27), (0x16EBEA, 0x1415), (0x17F002, 0xFFD),
                  (0x4F051, 0xFAE), (0x19F087, 0xF78), (0x1746A, 0xB95)):
        assert set(rom[at : at + n]) == {at >> 15}
