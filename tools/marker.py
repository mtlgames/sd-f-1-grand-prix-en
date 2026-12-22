"""marker.py: English that shows which entry a box draws, for the marker build (tools/build.py --marker) and, until phase 6
is done, for lines without English: kana no longer have a place in the font.

"c012 The quick brown fox", filled up to the width of its box (docs/boxes.tsv). Codes of the original stay."""
import re

import fit
import textfmt
import thinfont

FILL = " The quick brown fox jumps over the lazy dog and runs on"
NAMES = ("driver_names", "driver_names_short")  # always real: 14 full and 14 short names have to share 128 tiles

TORTURE = ("c020", "c231")  # these show the whole font in the marker build: podium box, race box


def filler(tag, limit, wrap):
    size = thinfont.width if wrap == "px" else len
    text = tag
    for ch in FILL[: 0 if size(tag) > limit else None]:
        if size(text + ch) > limit:
            break
        text += ch
    return pad(text.rstrip(), limit) if wrap == "px" else text.rstrip()


def pad(text, limit):
    """Up to the last pixel of the box: thin glyphs of 4, 3, 2 and 1 pixels."""
    for ch in "=-)!!":
        if thinfont.width(text + ch) <= limit:
            text += ch
    return text


def torture(e, tag, limit):
    """Every glyph of the font, double spaces too, in lines as wide as the box."""
    lines = [tag + "  "]
    for ch in sorted(thinfont.GLYPHS):
        if thinfont.width(lines[-1] + ch) > limit:
            lines[-1] = pad(lines[-1], limit)
            lines.append("")
        lines[-1] += ch
    pages = ["[n]".join(lines[i:i + 2]) + "[wait 60]" for i in range(0, len(lines), 2)]
    return "[clear]".join(pages) + re.search(r"\[(ret|end|goto \d+)\]$", e["jp"])[0]


def commentary(e, tag, limit):
    if "priority" not in e:  # a fragment: names go into lines of others
        short = re.search(r"\[wait \d+\]", e["jp"]) is None
        return "".join(f"[{c}]" for c in re.findall(r"\[((?:voice|mouth|wait) [^\]]*)\]", e["jp"])) + \
            (tag if short else tag + " remark") + re.search(r"\[(ret|end|goto \d+)\]$", e["jp"])[0]
    out, text, names = "", False, 0
    for code, ch in textfmt.tokens(e["jp"]):
        op = code.split()[0] if code else ""
        if ch:
            if not text and ch.strip():
                out += filler(tag, limit, "px")
                text = True
        elif op == "var":  # each name on a line of its own
            out += "" if text or names else filler(tag, limit, "px")
            out += "[wait 60]" if names else "[n]"
            out, text, names = out + f"[{code}]", True, names + 1
        elif op in ("wait", "clear"):
            out, text, names = out + f"[{code}]", False, 0
        elif op not in ("n", "hira", "kata", "ofs"):
            out += f"[{code}]"
    return out


def fill(files, everything=False):
    """Put a marker into each entry without English, or with `everything` into all but the names."""
    limits = fit.boxes()
    for name, entries in files.items():
        for n, e in enumerate(entries):
            if e.get("keep") or name in NAMES or e["en"] and not everything:
                continue
            g = fit.group(name, e)
            wrap, limit = limits[g]
            short = {"endings": "en", "maps": "m", "epilogue": "ep", "staff_roll_jp": "s"}  # the others have short ids
            tag = f"{short[name]}{n:02d}" if name in short else e["id"]
            if name == "commentary":
                e["en"] = (torture if everything and tag in TORTURE else commentary)(e, tag, limit)
            elif name == "notices":  # one marker for each line that has kana; the codes around it stay
                lines = re.split(r"(\[n\])", e["jp"])
                for i, line in enumerate(lines):
                    if re.search("[ぁ-ヿ]", line):
                        codes = re.match(r"(\[(?!hira|kata)[^\]]*\])*", line)[0]
                        lines[i] = codes + filler(f"{tag}.{i // 2}", limit, wrap) + "".join(re.findall(r"\[(?:hide|end)\]$", line))
                e["en"] = "".join(lines)
            else:
                count = fit.LINES.get(g, e["jp"].count("[n]") + 1)
                blank = [not fit.plain(s).strip() for s in e["jp"].split("[n]")] if name in ("epilogue", "staff_roll_jp") else [False] * count
                e["en"] = "[n]".join("" if b else filler(f"{tag}.{i}" if count > 1 else tag, limits[fit.line_group(g, i)][1], wrap)
                                     for i, b in zip(range(count), blank))
