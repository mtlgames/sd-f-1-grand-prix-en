"""build.py: check the dump, take it apart, put it back together with the English of script/ as build/sd-f1-gp_en.sfc.

    python -X utf8 tools/build.py             a line without English shows its id (marker.py)
    python -X utf8 tools/build.py --marker    build/sd-f1-gp_marker.sfc: every line shows its id, for measuring boxes

build() without English gives the original ROM (tests/test_extract.py); the engine changes are in english.py."""
import sys
from pathlib import Path

import check_rom
import english
import fit
import marker
import repack
import strings
import textfmt

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "SD F-1 Grand Prix (Japan).sfc"
OUT = ROOT / "build" / "sd-f1-gp_en.sfc"
MARKER = ROOT / "build" / "sd-f1-gp_marker.sfc"


def build(everything=False, files=None):
    files = files or textfmt.load()
    marker.fill(files, everything)
    bad = fit.check(files)
    if bad:
        raise SystemExit("\n".join(f"{i}: {m}" for i, m in bad) + f"\n{len(bad)} lines do not fit")
    return english.build(ROM.read_bytes(), files)


if __name__ == "__main__":
    check_rom.check()
    out = MARKER if "--marker" in sys.argv else OUT
    out.parent.mkdir(exist_ok=True)
    out.unlink(missing_ok=True)  # a failed build must not leave a stale ROM behind
    files = textfmt.load()
    rom = build(out is MARKER, files)
    out.write_bytes(rom)
    if out is OUT:
        strings.write(rom, files)  # build/strings.tsv: what the tour has to show
    print(f"wrote {out.relative_to(ROOT)}")
