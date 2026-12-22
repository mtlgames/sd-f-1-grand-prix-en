"""Walk every commentary script through the pointer table at $C2:A800 and report coverage (docs/re/text.md).

Exit 0 when the scripts fill $C2:AAC0-$E32E but for the DEAD scripts, spare end codes and single stray bytes.
--list prints every script.
"""
import sys
from pathlib import Path

ROM = Path(__file__).resolve().parents[2] / "rom" / "SD F-1 Grand Prix (Japan).sfc"
BANK, TABLE, COUNT, START, END = 0x20000, 0xA800, 352, 0xAAC0, 0xE32F
# Called by op 08, no priority byte, ended by op 09 (or by 01, which stops the caller too): names and numbers from
# $DED8 on, plus these comments.
DEAD = ((0xB15C, 0xB1B8), (0xBCA1, 0xBCC2))  # whole scripts no pointer reaches (11th-14th place, "ｱｼﾀﾉ ｹｯｼｮｳｶﾞ ﾀﾉｼﾐﾃﾞｽ")
# $BFAD/$C024 (317/319) are the second halves of 316/318: started as scripts they would read priority 10, `01 00` and stop.
FRAGMENTS = {0xB4BF, 0xB4D2,0xB7A3, 0xB7E1, 0xB82D, 0xB867, 0xB8A1, 0xB4E2, 0xB4FB, 0xB633, 0xB655, 0xB66A, 0xB691, 0xBFAD, 0xC024}
OPLEN = {0: 1, 1: 2,2: 2, 3: 3, 4: 1, 5: 2, 6: 3, 7: 1, 8: 3, 9: 1, 10: 3}


def is_fragment(p):
    return p >= 0xDED8 or p in FRAGMENTS


def pointers(rom):
    table = rom[BANK + TABLE : BANK + TABLE + 2 * COUNT]
    return [int.from_bytes(table[2 * i : 2 * i + 2], "little") for i in range(COUNT)]


def script(rom, p):
    """Bytes of the script at $C2:p, priority byte included."""
    a = BANK + p + (not is_fragment(p))
    while True:
        c = rom[a]
        a += OPLEN.get(c, 1)
        if c in (0, 1, 9):
            assert is_fragment(p) or c != 9, f"{p:04X} ends with {c:02X}"
            return rom[BANK + p : a]


def show(b):
    out, i = "", 0
    while i < len(b):
        n = OPLEN.get(b[i], 1)
        if b[i] < 11:
            out += "{" + b[i : i + n].hex(" ") + "}"
        else:
            out += chr(b[i]) if b[i] < 0x7F else b[i : i + 1].decode("cp932", "replace")
        i += n
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rom = ROM.read_bytes()
    seen = set()
    for i, p in enumerate(pointers(rom)):
        b = script(rom, p)
        seen.update(range(p, p + len(b)))
        if "--list" in sys.argv:
            print(f"{i:3d} {p:04X} " + (show(b) if is_fragment(p) else f"<{b[0]:02X}>{show(b[1:])}"))
    missed = [a for a in range(START, END) if a not in seen and not any(lo <= a < hi for lo, hi in DEAD)]
    odd = [a for a in missed if rom[BANK + a] != 1]
    text = [f"{a:04X}" for a in odd if a + 1 in odd]  # single stray bytes between scripts are padding, not text
    print(f"{COUNT} pointers, {len(seen)} bytes covered, {len(missed) - len(odd)} spare 01, {len(odd)} stray bytes, "
          f"unreached text: {text[:20]}")
    sys.exit(bool(text) or max(seen) != END - 1)
