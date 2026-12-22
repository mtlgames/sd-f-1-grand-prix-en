"""build.py: check the dump, then write build/sd-f1-gp_en.sfc. No edits exist yet, so the output is the original ROM."""
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "SD F-1 Grand Prix (Japan).sfc"
OUT = ROOT / "build" / "sd-f1-gp_en.sfc"


def build():
    return ROM.read_bytes()


if __name__ == "__main__":
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    OUT.unlink(missing_ok=True)  # a failed build must not leave a stale ROM behind
    OUT.write_bytes(build())
    print(f"wrote {OUT.relative_to(ROOT)}")
