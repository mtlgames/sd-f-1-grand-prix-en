"""Summarise lzlog.lua logs: one 'frame block>vram(bytes)' item per decompressed block.  lzsum.py LOG.."""
import re
import sys

for f in sys.argv[1:]:
    out, cur = [], None
    for line in open(f, encoding="utf-8"):
        if m := re.match(r"f(\d+) lz src=\w+ off=(\w+) dst=(\w+)", line):
            cur = [m[1], m[2], m[3], []]
            out.append(cur)
        elif (m := re.match(r"f\d+\s+vram=(\w+) src=(\w+) n=(\w+)", line)) and m[2] >= "7F" and m[2] != "7E3026":
            item = f"{m[1]}/{m[3]}" if m[2] < "80" else f"{m[1]}/{m[3]}<{m[2]}"
            if cur and item not in cur[3] and len(cur[3]) < 4:
                cur[3].append(item)
    print("==", f)
    for fr, off, dst, v in out:
        print(f"f{fr} {off}>{dst[2:]}", " ".join(v))
