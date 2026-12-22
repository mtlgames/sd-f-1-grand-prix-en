"""repack.py: take the ROM apart into LZ blocks and pointer tables, and put it back together.

unpack(rom) gives {"blocks": {offset: (slot end, data)}, "tables": {name: entries}}; edit those and repack(rom, parts)
writes a new ROM: every block is compressed again, every table's text is laid out again, and the pointers and the
checksum are recomputed.
Without edits the result is the original ROM, byte for byte (tests/test_identity.py).
"""
import lz
from bps import snes_checksum

# name: (pointer table, number of 16-bit pointers, text start, text end). Pointers are in the table's own bank.
TABLES = {
    "commentary": (0x02A800, 352, 0x02AAC0, 0x02E32F),
    "gp_names": (0x039157, 20, 0x03917F, 0x039292),
    "backup_errors": (0x03DD74, 10, 0x03D268, 0x03DD74),
    "driver_names": (0x101C40, 15, 0x101C5E, 0x101D2B),
    "driver_names_short": (0x101D2B, 14, 0x101D47, 0x101DA9),
}


def split_table(rom, table, count, start, end):
    """The text cut at every address a pointer names: [(ids of the pointers to it, bytes)], in ROM order.
    An entry can run on into the next one (commentary 65/66 into 67/68), so keep the order."""
    bank = table & ~0xFFFF
    ids = {}
    for i in range(count):
        ids.setdefault(bank | int.from_bytes(rom[table + 2 * i : table + 2 * i + 2], "little"), []).append(i)
    cuts = sorted(ids)
    assert cuts[0] == start and cuts[-1] < end, f"table {table:06X}: a pointer leaves the text range"
    return [(ids[a], rom[a:b]) for a, b in zip(cuts, cuts[1:] + [end])]


def _put(rom, at, end, data, what):
    if len(data) > end - at:
        raise ValueError(f"{what}: {len(data) - (end - at)} bytes too long for {at:06X}-{end:06X}")
    rom[at:end] = data.ljust(end - at, b"\0")


def unpack(rom):
    return {"blocks": {at: (end, data) for at, end, data in lz.scan(rom)},
            "tables": {name: split_table(rom, *t) for name, t in TABLES.items()}}


def repack(rom, parts, spare=None):
    """`rom` gives everything that is not unpacked. A block too long for its slot goes to file offset `spare` and up:
    only its header stays, in the decompressor's far form (docs/re/compression.md), so no caller changes."""
    out = bytearray(rom)
    for at, (end, data) in parts["blocks"].items():
        packed = lz.compress(data)
        if len(packed) > end - at and spare is not None:
            if len(packed) > 0x10000:
                raise ValueError(f"LZ block {at:06X}: {len(packed)} bytes, a bank holds 65536")
            if spare >> 16 != spare + len(packed) - 1 >> 16:
                spare = (spare >> 16) + 1 << 16
            streams = [spare + int.from_bytes(packed[i : i + 2], "little") & 0xFFFF for i in (0, 3)]
            out[at : at + 5] = streams[0].to_bytes(2, "little") + bytes([0xC0 + (spare >> 16)]) + streams[1].to_bytes(2, "little")
            _put(out, spare, spare + len(packed), packed, "LZ block")
            spare += len(packed)
            continue
        _put(out, at, end, packed, "LZ block")
    for at, (end, data) in parts.get("texts", {}).items():  # text without a pointer table (textfmt.insert)
        _put(out, at, end, data, "text")
    for name, entries in parts["tables"].items():
        table, count, start, end = TABLES[name]
        pointers, text = {}, b""
        for ids, data in entries:
            pointers.update(dict.fromkeys(ids, (start + len(text) & 0xFFFF).to_bytes(2, "little")))
            text += data
        _put(out, start, end, text, name)
        out[table : table + 2 * count] = b"".join(pointers[i] for i in range(count))
    return snes_checksum(out)[0]
