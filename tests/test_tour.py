"""The coverage gate's string list, and the centring of the words the game shows in a frame."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import build  # noqa: E402
import strings  # noqa: E402
import textfmt  # noqa: E402
import textview  # noqa: E402
import tour  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="ROM absent")


def test_every_text_has_an_address_where_the_rom_has_it():
    files = textfmt.load()
    rom = build.build(files=files)
    rows = {i: a for i, a, _ in strings.addresses(rom, files)}
    drawn = {e["id"] for es in files.values() for e in es if e["en"].replace("[end]", "").strip() and not e.get("keep") and not e.get("dead")}
    listed = {i.removesuffix("_won").removesuffix("_lost") for i in rows}
    drawn -= {e["id"] for e in files["commentary"] if not strings.fit.plain(e["en"]).strip()}
    drawn |= {e["id"] for e in files["maps"]}  # the names in the files take their English from driver_names.json
    assert drawn <= listed
    notice = next(e for e in files["notices"] if e["id"] == "n0070AA")
    assert rom[rows["n0070AA"] - 0xC00000 :].startswith(textfmt.printf_encode(notice["en"], True)[:8])
    assert len(tour.map_rows(rom, files)) == sum(len(e["blocks"]) for e in files["maps"])


def test_the_viewer_shows_every_name_a_script_can_insert():
    commentary = textfmt.load()["commentary"]
    views = textview.with_names(commentary)
    fragments = strings.fit.fragments_of(commentary)
    assert len(views) >= len(fragments) - 4  # docs/text_unshown.tsv


@pytest.mark.parametrize("scene,box", [("shop_hello", "106,155,58,8"), ("shop_bye", "106,155,58,8")])
def test_words_in_a_frame_are_centred(scene, box):
    shots = sorted((ROOT / "work/qa/cover" / scene).glob("f*.png"))
    if not shots:
        pytest.skip("no tour: python -X utf8 tools/tour.py")
    inkbox = str(tour.SCRIPTS / "inkbox.py")
    assert any(subprocess.run([sys.executable, "-X", "utf8", inkbox, str(s), box], capture_output=True).returncode == 0 for s in shots)
