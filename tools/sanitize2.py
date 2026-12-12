#!/usr/bin/env python3
"""Strip the real site data out of the shipped desktop build.

The bundle app.js carries the author's live site defaults: the December
inspection plan, the December TBT schedule (dates, times, places), the site
descriptor with headcount and man-hours, site-name fallbacks, and a sample
findings seeder that names a subcontractor and specific blocks.

This script runs at build time (see .github/workflows/deploy2.yml) so the
published app.js ships neutral placeholders instead. It only touches those
seed defaults and fallbacks; the bundle in the repo is left alone, and
nothing a device already stored in localStorage is read, moved or overwritten.

Usage: python3 tools/sanitize2.py path/to/app.js
"""
import re
import sys


def esc(text, upper=True):
    """Escape like the bundle does: Arabic as \\uXXXX, the middot as \\xB7.

    The bundle writes A-F digits in upper case for some strings and lower case
    for others, so every pattern is applied in both cases.
    """
    out = []
    for ch in text:
        if ord(ch) < 128:
            out.append(ch)
        elif ch == "\u00b7":
            out.append("\\xB7")
        else:
            out.append(("\\u%04X" if upper else "\\u%04x") % ord(ch))
    return "".join(out)


def swap(src, old, new):
    """Replace `old` with `new` in both escape cases; return (src, count)."""
    total = 0
    for upper in (True, False):
        o, n = esc(old, upper), esc(new, upper)
        c = src.count(o)
        if c:
            src = src.replace(o, n)
            total += c
    return src, total


def has(src, text):
    return any(esc(text, up) in src for up in (True, False))


def empty_array(src, name):
    """Replace `<name>=[...]` with `<name>=[]`, honouring strings and nesting."""
    marker = name + "=["
    at = src.find(marker)
    if at < 0:
        raise SystemExit("sanitize: %s array not found" % name)
    start = at + len(marker) - 1  # index of '['
    depth = 0
    quote = None
    i = start
    while i < len(src):
        ch = src[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        else:
            if ch in "\"'`":
                quote = ch
            elif ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    return src[:start] + "[]" + src[i + 1:]
        i += 1
    raise SystemExit("sanitize: unbalanced array for %s" % name)


def main(path):
    src = open(path, encoding="utf-8").read()
    before = len(src)
    neutral_site = esc("موقع العمل")

    # 1) Settings defaults: neutral site name, no headcount / man-hours / targets.
    start = src.find('ll={site:"')
    if start < 0:
        raise SystemExit("sanitize: settings defaults not found")
    end = src.find(",incidents:{", start)
    if end < 0:
        raise SystemExit("sanitize: settings defaults end not found")
    src = (src[:start]
           + 'll={site:"' + neutral_site
           + '",workers:0,manHours:0,month:"2026-12",plannedInspections:0,'
             'trainedPct:0,officer:""'
           + src[end:])

    # 2) and 3) The seeded inspection plan and TBT schedule become empty lists;
    #    the app then shows its own empty states and takes real plans from the
    #    user's own imports.
    src = empty_array(src, "kD")
    src = empty_array(src, "KD")

    # 4) Drop the site location from the brand line and the splash subtitle.
    for upper in (True, False):
        tail = " \\xB7 " + esc("موقع الضبعة", upper)
        src = src.replace(tail, "")

    # 5) Remaining site-name fallbacks: exported calendar name, activity report
    #    default, and the AI report prompt's site fallback.
    src, _ = swap(src, "موقع الضبعة", "موقع العمل")
    src, n1 = re.subn(r'A\.site\|\|"[^"]*"',
                      lambda m: 'A.site||"' + neutral_site + '"', src)
    src, n2 = re.subn(r'A\.data\.settings\.site\|\|"[^"]*"',
                      lambda m: 'A.data.settings.site||"' + neutral_site + '"', src)

    # 6) The "sample data" seeder carried a subcontractor name and specific
    #    block/room numbers. Keep the demo working, but generic.
    for old, new in (("أدما - الخدمات", "المقاول - الخدمات"),
                     ("أدما - المطبخ", "المقاول - المطبخ"),
                     ("قطاع 3", "الموقع"),
                     ("عنبر 2", "المبنى"),
                     ("ثلاجة 2", "الثلاجة")):
        src, _ = swap(src, old, new)

    # Hard check: nothing site-specific may survive into the shipped bundle.
    for needle in ("الضبعة", "معسكر عمال", "ساحة الكامب", "مطبخ الكامب",
                   "ساحة انتظار المعدات", "أدما", "قطاع 3"):
        if has(src, needle):
            raise SystemExit("sanitize: site data still present: %s" % needle)
    for needle in ("workers:95", "manHours:24700", "plannedInspections:16"):
        if needle in src:
            raise SystemExit("sanitize: site data still present: %s" % needle)

    open(path, "w", encoding="utf-8").write(src)
    print("sanitize: %s  %d -> %d bytes (site fallbacks %d/%d)"
          % (path, before, len(src), n1, n2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: sanitize2.py path/to/app.js")
    main(sys.argv[1])
