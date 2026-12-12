#!/usr/bin/env python3
"""Strip the real Dabaa site data out of the shipped desktop build.

The bundle app.js carries the author's live site defaults: the December
inspection plan, the December TBT schedule (dates, times, places), the site
descriptor with headcount and man-hours, and a few site-name fallbacks.

This script runs at build time (see .github/workflows/pages.yml) so the
published app.js ships neutral placeholders instead. It only touches those
seed defaults and fallbacks; the bundle in the repo is left alone, and
nothing a device already stored in localStorage is read, moved or overwritten.

Usage: python3 tools/sanitize.py path/to/app.js
"""
import re
import sys


def esc(text):
    """Escape like the bundle does: Arabic as \\uXXXX, the middot as \\xB7."""
    out = []
    for ch in text:
        if ord(ch) < 128:
            out.append(ch)
        elif ch == "\u00b7":
            out.append("\\xB7")
        else:
            out.append("\\u%04x" % ord(ch))
    return "".join(out)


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
    brand_tail = " \\xB7 " + esc("موقع الضبعة")
    hits = src.count(brand_tail)
    src = src.replace(brand_tail, "")

    # 5) Remaining site-name fallbacks: exported calendar name, activity report
    #    default, and the AI report prompt's site fallback.
    src = src.replace(esc("موقع الضبعة"), neutral_site)
    src, n1 = re.subn(r'A\.site\|\|"[^"]*"',
                      lambda m: 'A.site||"' + neutral_site + '"', src)
    src, n2 = re.subn(r'A\.data\.settings\.site\|\|"[^"]*"',
                      lambda m: 'A.data.settings.site||"' + neutral_site + '"', src)

    # Hard check: nothing site-specific may survive into the shipped bundle.
    for needle in (esc("الضبعة"), esc("معسكر عمال"), esc("ساحة الكامب"),
                   esc("مطبخ الكامب"), esc("ساحة انتظار المعدات"),
                   "workers:95", "manHours:24700", "plannedInspections:16"):
        if needle in src:
            raise SystemExit("sanitize: site data still present: %r" % needle)

    open(path, "w", encoding="utf-8").write(src)
    print("sanitize: %s  %d -> %d bytes (brand %d, site fallbacks %d/%d)"
          % (path, before, len(src), hits, n1, n2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: sanitize.py path/to/app.js")
    main(sys.argv[1])
