"""The words that are pictures (tools/graphics.py)."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import graphics  # noqa: E402
import lz  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="ROM absent")


@pytest.fixture(scope="module")
def drawn():
    rom = build.ROM.read_bytes()
    before = {at: data for at, _, data in lz.scan(rom)}
    blocks = {at: (0, bytearray(data)) for at, data in before.items()}
    patches = graphics.draw(rom, blocks)
    new = bytearray(rom)
    for at, data in patches.items():
        new[at : at + len(data)] = data
    return rom, new, before, {at: bytes(data) for at, (_, data) in blocks.items()}, patches


def sprites(rom, at):
    out = []
    while True:
        x, y, tile, _, following = struct.unpack_from("<hhHBH", rom, at)
        out.append((x, y, tile & 0x1FF))
        if not following:
            return out
        at = 0x10000 + (following & 0x7FFF)


def test_every_surveyed_block_is_redrawn_and_only_two_grow(drawn):
    _, _, before, after, _ = drawn
    assert {at for at in before if before[at] != after[at]} == {
        graphics.MENUS, graphics.POPUP, graphics.POPUP_RIGHT, graphics.FUJI, graphics.SIGN, graphics.PAUSE, graphics.OPTIONS,
        graphics.SHOP, graphics.SHOP_MAP, graphics.SPEECH}
    grown = {at for at in before if len(before[at]) != len(after[at])}
    assert grown == {graphics.SHOP, graphics.MENUS}
    assert all(int.from_bytes(after[at][:2], "little") == len(after[at]) - 2 for at in grown)


def test_sprite_lists_only_gain_the_new_sprites(drawn):
    rom, new, *_ = drawn
    two_player, field, score = 0x012D70, 0x012E63, 0x01541C
    assert set(sprites(new, two_player)) - set(sprites(rom, two_player)) == {(88, 168, 0xC4)}
    assert len(sprites(new, field)) == len(sprites(rom, field)) + 1
    assert sorted(s[:2] for s in sprites(new, score)) == [(0, 0), (0, 16), (0, 32), (16, 0), (16, 16), (16, 32)]
    assert all(s[2] >= 0x180 for s in sprites(new, score))  # below: the Relay's eight portraits


def test_dog_fight_rows_say_what_they_do(drawn):
    """The row of seconds is tiles $C6 (タイム), the row that starts the fight $CA (ファイト)."""
    menus = drawn[3][graphics.MENUS]
    for first, text in ((0xC6, "Time"), (0xCA, "Fight")):
        assert menus[2 + 32 * first :][:128] == graphics.thinfont.strip(text, 4)


def test_added_sprites_use_free_space(drawn):
    rom, _, _, _, patches = drawn
    added = [at for at in patches if at >= graphics.SPRITES and at < graphics.SPRITES_END]
    assert added and all(set(rom[at : at + 9]) == {2} for at in added)  # the page's filler


def test_lettering_too_wide_is_refused():
    p = graphics.sheet(bytearray(32 * 32), 0, 0, 4, 2)
    with pytest.raises(ValueError, match="leaves its"):
        p.ink(graphics.word("Best Time"), 0, 0, lambda row: 1)
