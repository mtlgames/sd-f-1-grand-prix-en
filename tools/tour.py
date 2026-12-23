"""tour.py: every scene of tools/debug/scenes.tsv and the CASES below, on the English and the original ROM, as sheets for review.

    python -X utf8 tools/tour.py [CASE..] [--jobs 7] [--jp]     --jp: the original ROM, once: the reviewers compare with it
    python -X utf8 tools/tour.py --text                         sheets of the commentary boxes (runs textview.py --names)

work/qa/cover/<case>/     the run: log.txt has a TEXT line for every text the game read or showed (tools/strings.py)
work/qa/tour/<case>/      sheets p1.png.. of three frames, for the skill's qa_gate.py and vqa.py. cover_jp/, tour_jp/: the original
A case that already ran on this very ROM with these settings is skipped. Exit 1 when a scene was not reached.
"""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

import build
import lz
import strings
import textfmt
from debug import textview
from skill import SKILL

SCRIPTS = Path(SKILL) / "scripts"
sys.path.append(str(SCRIPTS))
from pool import run_cmd, run_pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "work/qa"
DEBUG = ROOT / "tools/debug"
PER_SHEET = 3

# Shots: three near the end; for scenes that move on, every STEP frames from FROM to the end.
MOVING = {"demo": (180, 60), "grid": (400, 120), "grid_out": (400, 120), "podium": (240, 60), "gp_podium": (240, 60), "end_class": (200, 100),
          "end_first": (300, 120), "end_world": (300, 120), "end_paradise": (300, 120), "end_note": (200, 60), "end_staff": (200, 100), "end_staff_won": (760, 140),
          "time_result": (600, 90), "the_end": (380, 30), "shop_hello": (245, 30), "gp_licence": (300, 100), "crash_licence": (300, 100), "gp_names": (492, 104), "shop_bye": (380, 15),
          "ranking": (440, 40), "result": (240, 45)}

# Other set-ups of a scene: name -> (scene, warp.lua settings)
CASES = {f"files_d{n:02d}": ("file_list", {"DRIVER": n}) for n in range(14) if n != 3}  # file_list itself: 3, and 6 as player 2
CASES |= {f"licence_d{n:02d}": ("crash_licence", {"DRIVER": n, "POKE": f"'7E9E1E*1={n:X}'"}) for n in range(6, 14)}  # in 1st place; licence_s to licence_d: 1-5
CASES["end_staff_lost"] = "end_staff", {"POKE": "'7E9E1E*1=1'"}  # Mika, thanking last, as one who did not win
# Stress: money and points with every digit in use
MANY = {"POKE": "'7E9C40*16=270F,7E9C60*98=03E7'"}
CASES |= {f"{s}_max": (s, MANY) for s in ("shop_1p", "shop_2p", "ranking", "save_ok", "crash_licence", "podium")}


def cases():
    out = {}
    for line in (DEBUG / "scenes.tsv").read_text(encoding="utf-8").splitlines():
        if line[:1] != "#":
            scene, flag, frames = line.split("\t")
            out[scene] = scene, {}, flag, int(frames)
    return out | {name: (scene, settings, *out[scene][2:]) for name, (scene, settings) in CASES.items()}


def frames_of(scene, end):
    if scene in MOVING:
        start, step = MOVING[scene]
        return list(range(start, end, step))
    return [end - 180, end - 90, end - 2]


def map_rows(rom, files):
    """{key: [tiles of each line]} of the tilemap text, as the built ROM's blocks have it."""
    out, blocks = {}, {}
    for e in files["maps"]:
        for b in e["blocks"]:
            at = int(b, 16)
            if at not in blocks:
                far = rom[at + 2]  # a block that moved keeps its header here (docs/re/engine.md)
                start = (far - 0xC0 << 16) + int.from_bytes(rom[at : at + 2], "little") - 6 if far else at
                blocks[at] = lz.decompress(rom, start)[0]
            data = blocks[at]
            if at in textfmt.NAME_MAPS:
                cells = [(e["row"] * 12, 12)]
            else:
                # two cells more than the text: "Great Wall" is not "Great Wall 1"
                cells = [((e["row"] + i) * textfmt.WIDTH + e["col"], min(len(s) + 2, textfmt.WIDTH - e["col"])) for i, s in enumerate(e["en"].split("[n]"))]
                if e["en"] == "Round":  # the same word on six pages: look for it with the course beside it
                    cells = [(cells[0][0], textfmt.WIDTH - e["col"] - 2)]
            out[strings.map_key(at, e["row"], e["col"])] = [
                tuple(int.from_bytes(data[2 * c : 2 * c + 2], "little") & 0x3FF for c in range(at_, at_ + n)) for at_, n in cells]
    return out


def shown_maps(run, rows):
    found = set()
    for dump in run.glob("*.vram.bin"):
        vram = dump.read_bytes()
        words = [int.from_bytes(vram[i : i + 2], "little") & 0x3FF for i in range(0, len(vram), 2)]
        text = "," + ",".join(map(str, words)) + ","
        found |= {k for k, lines in rows.items() if all("," + ",".join(map(str, r)) + "," in text for r in lines)}
    return found


def text_ranges():
    """The text's addresses as a few ranges: the emulator looks at every hook on every read, 200 of them made it five times slower."""
    lines = (strings.BUILD / "strings.tsv").read_text(encoding="utf-8").splitlines()
    starts = sorted(int(a, 16) for a in (line.split("\t")[1] for line in lines) if len(a) == 6)  # longer ones: tilemap cells
    out = []
    for a in starts:
        if out and a - out[-1][1] < 0x800:
            out[-1][1] = a
        else:
            out.append([a, a])
    return ",".join(f"{lo:X}-{hi:X}" for lo, hi in out)


def sheet(files, out, *options):
    subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "sheet.py"), *map(str, files), *options, "--out", str(out)],
                   check=True, stdout=subprocess.DEVNULL)


def tour(rom_path, todo, jobs, jp):
    rom = rom_path.read_bytes()
    runs, sheets = (QA / "cover_jp", QA / "tour_jp") if jp else (QA / "cover", QA / "tour")
    ranges = text_ranges()
    rows = {} if jp else map_rows(rom, textfmt.load())
    digest = hashlib.sha1(rom + (DEBUG / "warp.lua").read_bytes() + (DEBUG / "tour.lua").read_bytes()).hexdigest()
    setups = (DEBUG / "scenes.lua").read_text(encoding="utf-8").splitlines()

    def key(name):
        scene, _, _, end = todo[name]
        return f"{digest} {todo[name]} {frames_of(scene, end)} {[s for s in setups if scene in s] or setups}"  # not named: made in a loop

    def run(name):
        scene, settings, flag, end = todo[name]
        d, shots = runs / name, frames_of(scene, end)
        d.mkdir(parents=True, exist_ok=True)
        for f in [*d.glob("f*.png"), *(sheets / name).glob("p*.png")]:
            f.unlink()
        addr, val = flag.split("=")
        env = {"SCENE": f"'{scene}'", "SCENE_FLAG": f"0x{addr}", "SCENE_VAL": f"0x{val}", **settings}
        probes = [] if jp else ["--script", SCRIPTS / "lua/probes/textcover.lua", "--var", f"RANGES='{ranges}'", "--script", DEBUG / "tour.lua"]
        rc = run_cmd([sys.executable, "-X", "utf8", str(SCRIPTS / "emu.py"), str(rom_path), "--out", str(d), "--script", str(DEBUG / "warp.lua"),
                      *(x for k, v in env.items() for x in ("--var", f"{k}={v}")), *map(str, probes),
                      "--shots", ",".join(map(str, shots)), "--frames", str(end), "--smoke"], d.with_suffix(".log"), 900)
        log = (d / "log.txt").read_text(encoding="utf-8")
        flips = [ln for ln in log.splitlines() if ln.startswith("SCENE_")]
        if rc or not flips or not flips[-1].startswith("SCENE_OK"):
            return rc or 1
        with (d / "log.txt").open("a", encoding="utf-8", newline="\n") as f:
            f.writelines(f"TEXT {k:X}\n" for k in sorted(shown_maps(d, rows)))
        for f in [*d.glob("v*.bin"), *d.glob("v*.txt")]:
            f.unlink()
        for i in range(0, len(shots), PER_SHEET):
            sheet([d / f"f{n:06d}.png" for n in shots[i : i + PER_SHEET]], sheets / name / f"p{i // PER_SHEET + 1:02d}.png", "--cols", "1", "--zoom", "2")
        return 0

    res = run_pool(list(todo), run, workers=jobs, key=key, marker=lambda n: runs / n / "done",
                   cost=lambda n: todo[n][3])
    bad = {n: r for n, r in res.items() if r.startswith("FAIL")}
    print(f"{len(res)} cases, {sum(r == 'skipped' for r in res.values())} unchanged, failed: {bad}")
    return bool(bad)


def text_sheets(jobs):
    """The commentary boxes, 8 scripts a sheet. No twins of the original: its scripts have other pages."""
    runs, sheets = QA / "cover/text", QA / "tour/text"
    failed = subprocess.run([sys.executable, "-X", "utf8", str(DEBUG / "textview.py"), str(build.OUT), "--names", "--out", str(runs),
                             "--jobs", str(jobs)]).returncode
    for f in sheets.glob("*.png"):
        f.unlink()
    views = {}
    for f in sorted(runs.glob("*/t*.png")):
        views.setdefault((f.parent.name[0], f.stem.rsplit("_", 1)[0]), []).append(f)
    for box, crop in textview.BOXES.items():
        some = [k for k in views if k[0] == box]
        for i in range(0, len(some), 8):
            part = some[i : i + 8]
            sheet([f for k in part for f in views[k]], sheets / f"{part[0][1]}.png", "--crop", crop, "--cols", "2", "--zoom", "3")
    return bool(failed)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("case", nargs="*")
    ap.add_argument("--jobs", type=int, default=7)
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--text", action="store_true")
    a = ap.parse_args()
    if a.text:
        sys.exit(text_sheets(a.jobs))
    every = cases()
    # The names on a file or a card need no twin; the stress cases do.
    names = [n for n in every if not (a.jp and n.startswith(("files_d", "licence_d")))]
    sys.exit(tour(build.ROM if a.jp else build.OUT, {n: every[n] for n in a.case or names}, a.jobs, a.jp))
