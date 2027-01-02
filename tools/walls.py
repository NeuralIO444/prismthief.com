#!/usr/bin/env python3
"""Previous Walls — the monthly draw archive.

The draw ledger remembers every month's 32 frames, but the site used
to forget each wall when the next rotation landed. This module is
the archive step tools/draw.py runs at rotation time, before the new
wall overwrites draw/ and draw.json:

  - the outgoing month's frames are copied from draw/ into
    images/walls/<YYYY-MM>/, where rotation never deletes them;
  - wall-<YYYY-MM>.html renders that month's frames in the same
    draw-grid markup the homepage uses (the figures are built by
    draw.py's own figure_html with the archive path as base), so the
    in-site viewer and stars work there unchanged;
  - walls.html indexes every archived month, newest first.

Archiving is idempotent: the copies and pages derive only from the
outgoing draw's own data, so re-running writes identical bytes.
"""
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://prismthief.com"
MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
KEY_RE = re.compile(r"wall-(\d{4})-(\d{2})\.html$")

# Page furniture follows the site pattern exactly (the shared-blocks
# check pins the header, footer and CSP to the canonical copies).
_HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' https://www.googletagmanager.com 'sha256-TuGg3DvTw9oc3aHvufjLJnWrXCExhBpd775b0fzjtvI='; style-src 'self'; img-src 'self' https://prismthief-web.goatcounter.com https://*.google-analytics.com https://*.googletagmanager.com; font-src 'self'; connect-src 'self' https://prismthief-web.goatcounter.com https://*.google-analytics.com https://*.analytics.google.com https://*.googletagmanager.com; manifest-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'">
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-6LDQ64F38T"></script>
<script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', 'G-6LDQ64F38T');
  </script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{canonical}">
<meta name="theme-color" content="#0c0c0c">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta property="og:title" content="{og_title}">
<meta property="og:description" content="{description}">
<meta property="og:type" content="website">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="https://prismthief.com/images/og/site.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="https://prismthief.com/images/og/site.jpg">
<link rel="icon" type="image/png" sizes="32x32" href="images/favicon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="images/favicon-16.png">
<link rel="apple-touch-icon" sizes="180x180" href="images/apple-touch-icon.png">
<link rel="manifest" href="manifest.webmanifest">
<link rel="alternate" type="application/rss+xml" title="Prism Thief" href="feed.xml">
<link rel="stylesheet" href="styles.css">
</head>
<body>

"""


import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from furniture import _partial  # noqa: F401  (SPEC SS10 single source)

_HEADER = _partial("header.html") + "\n\n"

_FOOTER = '\n' + _partial("footer.html") + '\n\n<script src="script.js"></script>\n<script data-goatcounter="https://prismthief-web.goatcounter.com/count" async src="count.js"></script>\n</body>\n</html>\n'


def month_key(label):
    """"December 2026" -> "2026-12"."""
    name, _, year = label.rpartition(" ")
    return f"{int(year):04d}-{MONTH_NAMES.index(name) + 1:02d}"


def month_label(key):
    """"2026-12" -> "December 2026"."""
    year, _, month = key.partition("-")
    return f"{MONTH_NAMES[int(month) - 1]} {int(year)}"


def archived_months(root=ROOT):
    """[(key, label)] for every wall archive page on disk, newest first."""
    out = []
    for name in os.listdir(root):
        m = KEY_RE.match(name)
        if m:
            key = f"{m.group(1)}-{m.group(2)}"
            out.append((key, month_label(key)))
    return sorted(out, reverse=True)


def _page(title, description, canonical, og_title, main):
    return (
        _HEAD.format(title=title, description=description,
                     canonical=canonical, og_title=og_title)
        + _HEADER
        + main
        + _FOOTER
    )


def render_wall_page(label, key, figures_html, count):
    main = (
        "<main>\n"
        '  <section class="section draw-section">\n'
        '    <div class="draw-line">\n'
        f"      <h1>{label} Wall</h1>\n"
        f'      <p class="draw-meta">{count} frames · from the Tumblr archive</p>\n'
        "    </div>\n"
        '    <div class="draw-grid">\n'
        + figures_html
        + "\n    </div>\n"
        '    <p class="draw-walls"><a href="walls.html">All previous walls</a></p>\n'
        "  </section>\n"
        "</main>\n"
    )
    return _page(
        title=f"{label} Wall — Prism Thief · Matt Ciaglia",
        description=f"The {label} wall at Prism Thief — that month's "
        f"rotating draw of {count} frames from the Tumblr archive, kept.",
        canonical=f"{SITE}/wall-{key}.html",
        og_title=f"{label} Wall — Prism Thief",
        main=main,
    )


def render_index_page(entries):
    """entries: [(key, label, count)] newest first."""
    rows = "\n".join(
        f'      <li><span class="show-name"><a href="wall-{key}.html">'
        f"{label} Wall</a></span>"
        f'<span class="show-detail">{count} frames</span></li>'
        for key, label, count in entries
    )
    main = (
        "<main>\n"
        '  <section class="section">\n'
        "    <h1>Previous Walls</h1>\n"
        '    <p class="section-note">Every monthly draw from the Tumblr '
        "archive, kept. The current wall is on the "
        '<a href="index.html">Work page</a>.</p>\n'
        '    <ul class="shows">\n'
        + rows
        + "\n    </ul>\n"
        "  </section>\n"
        "</main>\n"
    )
    return _page(
        title="Previous Walls — Prism Thief · Matt Ciaglia",
        description="Previous Walls at Prism Thief — every monthly "
        "rotating draw from the Tumblr archive, kept.",
        canonical=f"{SITE}/walls.html",
        og_title="Previous Walls — Prism Thief",
        main=main,
    )


def _month_counts(root):
    """Frame counts per month label, from the draw ledger."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import draw_ledger

    conn = draw_ledger.connect()
    counts = dict(conn.execute(
        "SELECT month, COUNT(*) FROM shown_photos GROUP BY month"))
    conn.close()
    return counts


def write_index(root=ROOT):
    counts = _month_counts(root)
    entries = []
    for key, label in archived_months(root):
        n = counts.get(label)
        if n is None:  # ledger predates a page: count the kept frames
            kept = os.path.join(root, "images", "walls", key)
            n = (len([f for f in os.listdir(kept) if f.endswith(".jpg")])
                 if os.path.isdir(kept) else 0)
        entries.append((key, label, n))
    with open(os.path.join(root, "walls.html"), "w", encoding="utf-8") as fh:
        fh.write(render_index_page(entries))
    return entries


def archive_wall(root, draw_data, figure_html):
    """Archive one outgoing draw. draw_data is the draw.json content
    being replaced (month label + frames); figure_html is draw.py's
    figure builder, called with the archive path as base. Copies the
    frames out of draw/, writes the month page, refreshes the index.
    Idempotent. Returns the month key."""
    label = draw_data["month"]
    frames = draw_data["frames"]
    key = month_key(label)
    dest = os.path.join(root, "images", "walls", key)
    os.makedirs(dest, exist_ok=True)
    for frame in frames:
        for ext in (".jpg", ".webp", ".avif"):
            src = os.path.join(root, "draw", frame["file"] + ext)
            if os.path.exists(src):
                shutil.copyfile(src, os.path.join(dest, frame["file"] + ext))
    figures = "\n".join(
        figure_html(f, base=f"images/walls/{key}") for f in frames
    )
    with open(os.path.join(root, f"wall-{key}.html"), "w",
              encoding="utf-8") as fh:
        fh.write(render_wall_page(label, key, figures, len(frames)))
    write_index(root)
    return key
