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
SITE = "https://www.prismthief.com"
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
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' https://prismthief-web.goatcounter.com; font-src 'self'; connect-src 'self' https://prismthief-web.goatcounter.com; manifest-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'">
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
<meta property="og:image" content="https://www.prismthief.com/images/og/site.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="https://www.prismthief.com/images/og/site.jpg">
<link rel="icon" type="image/png" sizes="32x32" href="images/favicon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="images/favicon-16.png">
<link rel="apple-touch-icon" sizes="180x180" href="images/apple-touch-icon.png">
<link rel="manifest" href="manifest.webmanifest">
<link rel="alternate" type="application/rss+xml" title="Prism Thief" href="feed.xml">
<link rel="stylesheet" href="styles.css">
</head>
<body>

"""

_HEADER = """<header class="site-head">
  <a class="wordmark" href="index.html"><img class="brand-icon" src="prismthief-icon-blink.gif" alt="Prism Thief" width="28" height="28">PRISM THIEF</a>
  <div class="head-right">
  <nav>
    <a href="index.html">Work</a>
    <a href="selected.html">Selected Works</a>
    <a href="exhibitions.html">Exhibitions</a>
    <a href="presets.html">Presets</a>
    <a href="about.html">About</a>
  </nav>
  <div class="socials">
    <a href="https://www.instagram.com/prismthief/" target="_blank" rel="noopener" aria-label="Instagram"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.3" cy="6.7" r="1.1" fill="currentColor" stroke="none"/></svg></a>
    <a href="https://prismthief.tumblr.com/" target="_blank" rel="noopener" aria-label="Tumblr"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M13.9 21.5c-3 0-4.8-1.8-4.8-4.8v-5.9H6.4V7.4c1.9-.8 3.5-2.7 4-5.1h2.8v4.8h3.5v3.7h-3.5v5.6c0 1.4.7 2.1 2.1 2.1h1.9v3h-3.3z"/></svg></a>
    <a href="https://www.youtube.com/@prismthief" target="_blank" rel="noopener" aria-label="YouTube"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg></a>
    <a href="https://prismthief.substack.com/" target="_blank" rel="noopener" aria-label="Substack"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="3" y="3.5" width="18" height="2.8"/><rect x="3" y="9" width="18" height="2.8"/><path d="M3 14.5h18L12 21z"/></svg></a>
    <a href="https://www.flickr.com/photos/191033515@N08/" target="_blank" rel="noopener" aria-label="Flickr"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="7.6" cy="12" r="3.6"/><circle cx="16.4" cy="12" r="3.6"/></svg></a>
    <a href="merch.html" aria-label="Merch"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="21" r="1.4"/><circle cx="19" cy="21" r="1.4"/><path d="M2.5 3h2l2.6 12.4a2 2 0 0 0 2 1.6h8.9a2 2 0 0 0 2-1.6L21.5 7H6"/></svg></a>
  </div>
  </div>
</header>

"""

_FOOTER = """
<footer>
  <p>© 2026 Matt Ciaglia · Prism Thief · Los Angeles, CA · All rights reserved</p>
  <p class="footer-sub">Print drops and walk announcements go to the list first — <a href="https://prismthief.substack.com/subscribe" target="_blank" rel="noopener">subscribe on Substack</a>.</p>
</footer>

<script src="contact.js"></script>
<script src="script.js"></script>
<script data-goatcounter="https://prismthief-web.goatcounter.com/count" async src="count.js"></script>
</body>
</html>
"""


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
        f"      <h2>{label} Wall</h2>\n"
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
        "    <h2>Previous Walls</h2>\n"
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
