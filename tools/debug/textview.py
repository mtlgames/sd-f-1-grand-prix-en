"""Show commentary strings by id in the game's own box (tools/debug/textview.lua), in blocks of parallel cold boots.

    python -X utf8 tools/debug/textview.py ROM [--ids 2,3,40-60] [--out work/qa/textview] [--jobs 4] [--sheet]

Default ids: every script but the fragments (names and numbers, which only show inside other scripts). Fragments can
be asked for by id: they have no priority byte, so the first character is missing.
Exit 1 when an id was not shown to its end or left no shot. --sheet: contact sheets of the text box in OUT/sheet*.png.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import vmcover  # noqa: E402
from pool import run_cmd, run_pool  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
BLOCKS = {"a": 9, "b": 24}  # ids a run; the podium goes on to DATA FILES by itself after about 13


def parse_ids(s):
    out = []
    for part in s.split(","):
        lo, _, hi = part.partition("-")
        out += range(int(lo), int(hi or lo) + 1)
    return out


def has_text(b):
    """Does a script print anything (op arguments skipped)?"""
    i = 1
    while i < len(b):
        if b[i] > 10:
            return True
        i += vmcover.OPLEN[b[i]]
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("--ids", type=parse_ids)
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/textview")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--v0", type=int, default=0, help="which driver, course... op 08 inserts for variable 0")
    ap.add_argument("--v1", type=int, default=0, help="the same for variable 1")
    ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args()
    jp = vmcover.ROM.read_bytes()
    ptrs = vmcover.pointers(jp)
    # the clear script (1) is what the viewer uses between strings; id 0 means "nothing asked for"
    ids = a.ids or [i for i, p in enumerate(ptrs) if i > 1 and not vmcover.is_fragment(p)]
    silent = {i for i in ids if not has_text(vmcover.script(jp, ptrs[i]))}
    podium, race = [i for i in ids if i < 69], [i for i in ids if i >= 69]  # two boxes: 112 pixels at the left, 128
    blocks = {f"{s}{n // BLOCKS[s]:02d}": part[n:n + BLOCKS[s]] for s, part in (("a", podium), ("b", race)) for n in range(0, len(part), BLOCKS[s])}

    def run(name):
        d = a.out / name
        d.mkdir(parents=True, exist_ok=True)
        for f in d.glob("t*.png"):
            f.unlink()
        view = ",".join(map(str, blocks[name]))
        rc = run_cmd([sys.executable, "-X", "utf8", str(SCRIPTS / "emu.py"), a.rom, "--out", str(d),
                      "--script", str(ROOT / "tools/debug/warp.lua"), "--var",
                      "SCENE='podium'" if name[0] == "a" else "SCENE='race_crash'",
                      "--script", str(ROOT / "tools/debug/textview.lua"), "--var", f"VIEW='{view}'",
                      "--var", f"V0={a.v0}", "--var", f"V1={a.v1}", "--frames", "20000"], a.out / f"{name}.log", 900)
        return rc or ("VIEW DONE" not in (d / "log.txt").read_text(encoding="utf-8"))

    a.out.mkdir(parents=True, exist_ok=True)
    res = run_pool(list(blocks), run, workers=a.jobs)
    shots = sorted(f for n in blocks for f in (a.out / n).glob("t*.png"))
    shown = {int(re.match(r"t(\d+)_", f.name)[1]) for f in shots}
    missed = [i for i in ids if i not in shown and i not in silent]
    bad = [n for n, r in res.items() if r != "ok"]
    for box, crop, sheet in (("a", "0,206,156,24", "sheet_podium.png"), ("b", "100,202,156,24", "sheet.png")):
        some = [str(f) for f in shots if f.parent.name[0] == box]
        if a.sheet and some:
            subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "sheet.py"), *some, "--crop", crop, "--cols", "4",
                            "--zoom", "2", "--max", "96", "--out", str(a.out / sheet)], check=True, stdout=subprocess.DEVNULL)
    print(f"{len(ids)} ids, {len(silent)} without text, {len(shots)} shots, blocks failed: {bad}, not shown: {missed}")
    return bool(missed or bad)


if __name__ == "__main__":
    sys.exit(main())
