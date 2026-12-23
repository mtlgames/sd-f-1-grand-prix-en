"""The debug warp's scene table against the ROM's scene lists, and scenes.tsv against scenes.lua."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import lz  # noqa: E402
import scenelists  # noqa: E402

LUA = (ROOT / "tools/debug/scenes.lua").read_text(encoding="utf-8")
TSV = [ln.split("\t") for ln in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines() if ln[:1] != "#"]


@pytest.mark.skipif(not lz.ROM.is_file(), reason="ROM absent")
def test_scenes_start_at_real_lists_and_end_on_real_tables():
    rom = lz.ROM.read_bytes()
    lists, tables = scenelists.lists(rom), scenelists.tables(rom)
    assert not [g for g in re.findall(r"go = 0x(\w+)", LUA) if int(g, 16) not in lists]
    assert not [m for m in re.findall(r"menu = 0x(\w+)", LUA) if int(m, 16) not in tables]


def test_no_two_scenes_have_the_same_proof_shot():
    """The flag proves only which menu is open: a scene that shows its neighbour's page still passes it."""
    seen = {}
    for name, *_ in TSV:
        shot = ROOT / f"work/states/{name}.png"
        if shot.is_file():
            seen.setdefault(shot.read_bytes(), []).append(name)
    if not seen:
        pytest.skip("no proof shots: run scene_states.py regen")
    # both end on the champion's thanks; end_staff_won differs in the 13 drivers before
    assert not [names for names in seen.values() if len(names) > 1 and names != ["end_staff", "end_staff_won"]]


def test_every_scene_is_in_the_list_with_its_own_flag():
    flags = {name: flag for name, flag, _ in TSV}
    assert len(flags) == len(TSV)
    fixed = dict(re.findall(r"^  (\w+) = \{ go = ((?:.|\n(?!  \w+ = |\}))*)", LUA, re.M))
    assert len(fixed) > 50
    for name, body in fixed.items():
        menu = re.search(r"menu = 0x\w\w(\w\w)", body)
        assert name in flags, f"{name} is missing from scenes.tsv"
        assert not menu or flags[name] == f"7E06FB={menu[1]}", name
