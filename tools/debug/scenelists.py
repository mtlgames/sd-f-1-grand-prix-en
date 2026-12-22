"""Walk the sequencer's scene lists in bank $01 from the boot list and print them (docs/re/scenes.md).

    python -X utf8 tools/debug/scenelists.py [ROM] [--at ADDR]

A list is 6-byte entries (24-bit handler, 24-bit parameter) up to FF FF FF; a table is 16-bit list addresses.
"""
import glob
import re
import sys

GOTO = {0xBE16: "goto", 0xBDAF: "wait-goto", 0xBE9D: "then"}  # parameter = next list ("then": after the sub-flow)
TABLE = {0xBE43: "menu", 0xBE70: "select"}  # parameter = table of lists
TIMER = 0xBDE1  # parameter -> u16 frames, u16 next list


def tables(rom):
    """{table: [list addresses]}. A table ends where the next one starts."""
    at = {0xC916}  # end of the last table (guess: 4 entries like its neighbours)
    for op in TABLE:
        for m in re.finditer(re.escape(op.to_bytes(3, "little")), rom[0x8000:0x10000]):
            at.add(int.from_bytes(rom[0x8003 + m.start():0x8005 + m.start()], "little"))
    at = sorted(a for a in at if 0xC500 <= a <= 0xC916)
    return {a: [rom[p] | rom[p + 1] << 8 for p in range(a, b, 2)] for a, b in zip(at, at[1:])}


def lists(rom):
    """{address: [(handler, parameter), ...]} for every list reachable from the boot list and the tables."""
    num = lambda a, n: int.from_bytes(rom[a:a + n], "little")
    out, todo = {}, [0x9580] + [x for t in tables(rom).values() for x in t]
    while todo:
        a = todo.pop()
        if a in out or a < 0x8000:
            continue
        rows, p = [], a
        while num(p, 3) != 0xFFFFFF and len(rows) < 40:
            rows.append((num(p, 3), num(p + 3, 3)))
            p += 6
        out[a] = rows
        for h, prm in rows:
            prm &= 0xFFFF
            if h in GOTO:
                todo.append(prm)
            elif h == TIMER:
                todo.append(num(prm + 2, 2))
    return out


def main():
    args = sys.argv[1:]
    at = int(args.pop(args.index("--at") + 1), 16) if "--at" in args else None
    args = [a for a in args if a != "--at"]
    rom = open(args[0] if args else glob.glob("rom/*.sfc")[0], "rb").read()
    for t, ls in tables(rom).items():
        if at is None:
            print(f"table {t:04X}: " + " ".join(f"{x:04X}" for x in ls))
    for a, rows in sorted(lists(rom).items()):
        if at not in (None, a):
            continue
        txt = []
        for h, p in rows:
            name, p16 = GOTO.get(h) or TABLE.get(h), p & 0xFFFF
            if h == TIMER:
                n, to = (int.from_bytes(rom[p16 + i:p16 + i + 2], "little") for i in (0, 2))
                txt.append(f"timer {n}->{to:04X}")
            else:
                txt.append(f"{name} {p16:04X}" if name else f"{h:06X}({p:06X})")
        print(f"{a:04X}: " + ", ".join(txt))


if __name__ == "__main__":
    main()
