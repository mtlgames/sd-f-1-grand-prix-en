import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import check_rom  # noqa: E402


@pytest.mark.skipif(not build.ROM.is_file(), reason="ROM absent")
def test_rom_matches_sha1_and_header():
    check_rom.check()
    rom = build.ROM.read_bytes()
    assert rom[0x7FC0:0x7FD5] == b"SD F1 GRAND PRIX     "
    assert rom[0x7FD5:0x7FD7] == b"\x23\x35"  # SA-1 map mode, SA-1 + RAM + battery
