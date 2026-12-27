#!/usr/bin/env python3
"""Stamp the shared furniture onto the hand-maintained root pages.

The site header and footer live once, in tools/partials/header.html
and tools/partials/footer.html (SPEC SS10). The generators
(build_gallery.py for photo pages, walls.py for the Previous Walls
pages) stamp from the same partials when they build. This tool does
the same for the hand-maintained root pages, so a header or footer
change is a one-file edit plus one run of this script:

    python tools/build_pages.py

index.html keeps its two sanctioned anchor variants (wordmark -> #top,
Work -> #work); every other page takes the partials verbatim. 404.html
is standalone and never stamped. The tool reports every page it
changes; on an in-agreement tree it changes nothing, and
tools/check_site.py fails CI if a page ever drifts from the partials.
"""
import glob
import os
import sys
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTIALS = os.path.join(ROOT, "tools", "partials")
HEADER_RE = re.compile(r'<header class="site-head">.*?</header>', re.S)
FOOTER_RE = re.compile(r"<footer>.*?</footer>", re.S)
GENERATED = ("walls.html",)  # owned by tools/walls.py

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from furniture import _partial  # noqa: E402





def _index_variant(header):
    header = header.replace(
        '<a class="wordmark" href="index.html">',
        '<a class="wordmark" href="#top">', 1)
    header = header.replace(
        '<a href="index.html">Work</a>', '<a href="#work">Work</a>', 1)
    return header


def main():
    header = _partial("header.html")
    footer = _partial("footer.html")
    changed = []
    for path in sorted(glob.glob(os.path.join(ROOT, "*.html"))):
        name = os.path.basename(path)
        if name == "404.html" or name in GENERATED or name.startswith("wall-"):
            continue
        text = open(path, encoding="utf-8").read()
        want_header = _index_variant(header) if name == "index.html" else header
        new = HEADER_RE.sub(lambda _m: want_header, text, count=1)
        new = FOOTER_RE.sub(lambda _m: footer, new, count=1)
        if new != text:
            open(path, "w", encoding="utf-8").write(new)
            changed.append(name)
    if changed:
        print("stamped:", ", ".join(changed))
    else:
        print("all root pages already carry the canonical furniture")
    return 0


if __name__ == "__main__":
    sys.exit(main())
