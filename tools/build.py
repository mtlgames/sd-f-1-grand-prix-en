"""build.py: check the dump, take it apart, put it back together with the text of script/ as build/sd-f1-gp_en.sfc.

A line without English keeps its Japanese; with no English at all the output is the original ROM (tests/test_extract.py)."""
from pathlib import Path

import check_rom
import repack
import textfmt

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "SD F-1 Grand Prix (Japan).sfc"
OUT = ROOT / "build" / "sd-f1-gp_en.sfc"


def build():
    rom = ROM.read_bytes()
    parts = repack.unpack(rom)
    textfmt.insert(parts, textfmt.load())
    return repack.repack(rom, parts)


if __name__ == "__main__":
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    OUT.unlink(missing_ok=True)  # a failed build must not leave a stale ROM behind
    OUT.write_bytes(build())
    print(f"wrote {OUT.relative_to(ROOT)}")
