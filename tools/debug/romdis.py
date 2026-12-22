"""Disassemble at a CPU address, whichever of the cartridge's two views it is in ($C0+ linear, $00-$3F 32 KB pages).

    python -X utf8 tools/debug/romdis.py ADDR COUNT [--m8] [--x8] [--rom build/sd-f1-gp_en.sfc]    three columns, compact
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

args = sys.argv[1:]
rom = str(ROOT / "rom/SD F-1 Grand Prix (Japan).sfc")
if "--rom" in args:
    i = args.index("--rom")
    rom = args[i + 1]
    del args[i : i + 2]
view = "hirom" if int(args[0].replace(":", ""), 16) >= 0xC00000 else "lorom"
out = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/dis65816.py"), rom, args[0].replace(":", ""),
                      *args[1:], "--map", view], capture_output=True, text=True, encoding="utf-8")
if out.returncode:
    sys.exit(out.stderr)
lines = [re.sub(r"^\w\w:(\w{4})  \w+  (?:[0-9a-f]{2} )+ *", r"\1 ", s).split("  ; ->")[0].rstrip() for s in out.stdout.splitlines()]
n = -(-len(lines) // 3)
for i in range(n):
    print("".join(s.ljust(26) for s in lines[i::n]).rstrip())
