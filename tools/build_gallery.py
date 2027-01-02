#!/usr/bin/env python3
"""Prism Thief gallery pipeline.

Drop JPGs into photos/ and this script rebuilds the site's curated gallery:
  - resizes each photo to at most 1600px wide
  - writes images/<slug>.jpg + images/<slug>.webp + images/<slug>.avif
    (pages offer AVIF first, then WebP, with JPG as the universal fallback)
  - pulls structured EXIF (camera, lens, aperture, shutter, ISO, and a film
    stock only when a tag actually names one) into gallery.json and renders
    it as a quiet caption under each frame
  - regenerates the gallery block in selected.html between the GALLERY markers
  - regenerates the per-photo JSON-LD block between the PHOTODATA markers
  - writes selected-feed.json at the repo root: the current Selected set
    as data (slug, title, alt, slot, added) for Pickpocket's register
  - generates one canonical page per photo under photo/<slug>.html
  - rewrites sitemap.xml (with build dates) and feed.xml (via tools/feed.py)
  - removes outputs for photos no longer in photos/

(index.html's rotating Tumblr draw is a separate tool: tools/draw.py.)

Titles live in gallery.json (repo root), keyed by slug, and survive rebuilds.
Each entry also records its source filename ("src"); a photo publishes under
the slug of its title, so giving a photo a real title renames its published
files (images/, photo page, sitemap, feed — all regenerated in the same run)
on the next build. Edit gallery.json to rename or reorder.
Runs locally and in GitHub Actions (.github/workflows/gallery.yml).
"""
import datetime
import email.utils
import hashlib
import html
import json
import os
import re
import sys
from xml.sax.saxutils import escape as xml_escape

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from furniture import _partial, _prefixed_partial  # noqa: F401
from gallery_meta import (  # noqa: F401
    alt_text, exif_data, format_exif, slugify, title_from_slug)
from gallery_images import IMAGE_BUDGET, MAXW, _save_derivatives, make_og_card  # noqa: F401
from gallery_pages import (  # noqa: F401
    SITE, photodata_block, photo_page_html)
from gallery_pages import wall_page_names as _wall_page_names
from gallery_pages import write_sitemap as _write_sitemap


def wall_page_names():
    return _wall_page_names(ROOT)


def write_sitemap(photos):
    _write_sitemap(photos, PAGES, ROOT, TODAY)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


PHOTOS = os.path.join(ROOT, "photos")
IMAGES = os.path.join(ROOT, "images")
PHOTO_PAGES = os.path.join(ROOT, "photo")
OG_DIR = os.path.join(IMAGES, "og")
DATA = os.path.join(ROOT, "gallery.json")
INDEX = os.path.join(ROOT, "index.html")
# The curated gallery lives on its own page since issue #36; index.html
# carries the rotating Tumblr draw instead.
GALLERY_PAGE = os.path.join(ROOT, "selected.html")
SELECTED_FEED = os.path.join(ROOT, "selected-feed.json")
DRAW_DIR = os.path.join(ROOT, "draw")
DRAW_DATA = os.path.join(ROOT, "draw.json")
PROTECTED = {"after-hours", "avatar", "avatar-eyes", "avatar-blink",
             "avatar-wink", "avatar-spin"}  # hero + avatar frames are not gallery photos


TODAY = datetime.date.today().isoformat()

# Canonical registry of the hand-written root pages: (filename, sitemap
# priority), in the order they appear in sw.js's CORE precache list.
# write_sitemap() and bump_sw_version() both derive from this list, so
# the sitemap and the service worker can never drift apart again — they
# did once: now.html and press.html shipped precached in CORE but
# missing from the sitemap. Adding a page = adding one line here;
# check_site.py verifies this list against the root *.html files on disk.
PAGES = [
    ("index.html", "1.0"),
    ("selected.html", "0.9"),
    ("presets.html", "0.7"),
    ("licensing.html", "0.6"),
    ("los-angeles.html", "0.8"),
    ("exhibitions.html", "0.7"),
    ("merch.html", "0.5"),
    ("about.html", "0.7"),
    ("now.html", "0.5"),
    ("built.html", "0.5"),
    ("press.html", "0.5"),
    ("walls.html", "0.5"),
]
# Non-page files in the sw.js CORE precache list, after the pages.
CORE_ASSETS = ["styles.css", "script.js", "contact.js", "manifest.webmanifest"]


# Film stocks are surfaced only when a file's own description/comment tag
# names one — the pipeline never guesses a stock from exposure data.


def write_feed(photos):
    """The site feed is composed by tools/feed.py (walls from the
    draw ledger, exhibitions from exhibitions.html, and these photos);
    this stays as the gallery build's call into it."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import feed as feed_module

    feed_module.write_feed(photos)


def write_selected_feed(photos):
    """selected-feed.json: the current Selected Works set as data, for
    Pickpocket's Selected register (it follows the site automatically,
    the same pattern as calls-feed.json). One entry per frame, in page
    order, keyed by the gallery slug — the same identity selected.html
    and photo/<slug>.html use. "slot" is the frame's slot kind (core /
    contested) when the source data records it; gallery.json records it
    nowhere today, so it is null — never guessed. The generated stamp
    is the build date, so a rebuild with an unchanged set is a no-op."""
    feed = {
        "version": 1,
        "generated": TODAY,
        "count": len(photos),
        "frames": [
            {
                "slug": p["slug"],
                "title": p["title"],
                "alt": p["alt"],
                "slot": p.get("slot"),
                "added": p["added"],
            }
            for p in photos
        ],
    }
    with open(SELECTED_FEED, "w") as fh:
        json.dump(feed, fh, indent=2)
        fh.write("\n")


def write_photo_pages(photos):
    os.makedirs(PHOTO_PAGES, exist_ok=True)
    for i, p in enumerate(photos):
        prev = photos[i - 1] if i > 0 else None
        nxt = photos[i + 1] if i + 1 < len(photos) else None
        with open(os.path.join(PHOTO_PAGES, p["slug"] + ".html"), "w") as fh:
            fh.write(photo_page_html(p, prev, nxt))
    live = {p["slug"] + ".html" for p in photos}
    for f in os.listdir(PHOTO_PAGES):
        if f.endswith(".html") and f not in live:
            os.remove(os.path.join(PHOTO_PAGES, f))


def write_og_cards(photos):
    os.makedirs(OG_DIR, exist_ok=True)
    for p in photos:
        src = Image.open(os.path.join(IMAGES, p["slug"] + ".jpg"))
        make_og_card(
            src,
            p["title"],
            "PRISM THIEF · LOS ANGELES STREET PHOTOGRAPHY",
            os.path.join(OG_DIR, p["slug"] + ".jpg"),
        )
    hero = os.path.join(IMAGES, "after-hours.jpg")
    if os.path.exists(hero):
        make_og_card(
            Image.open(hero),
            "PRISM THIEF",
            "LOS ANGELES STREET PHOTOGRAPHY · MATT CIAGLIA",
            os.path.join(OG_DIR, "site.jpg"),
        )
    live = {p["slug"] + ".jpg" for p in photos} | {"site.jpg"}
    for f in os.listdir(OG_DIR):
        if f.endswith(".jpg") and f not in live:
            os.remove(os.path.join(OG_DIR, f))


def bump_sw_version():
    """Stamp sw.js VERSION from the content of everything the service
    worker can serve (issue #37): the stamp derives from the manifest
    hashes via make_manifest.sw_version, so a gallery rebuild, a draw
    rotation and a bare manifest regeneration all stamp identically,
    and an edit to any served file — CSS, JS, any page — retires the
    old cache instead of serving stale files indefinitely."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_manifest

    version = make_manifest.sw_version(make_manifest.compute_manifest()["files"])
    sw_path = os.path.join(ROOT, "sw.js")
    src = open(sw_path).read()
    new, n = re.subn(
        r"const VERSION = '[^']*';",
        f"const VERSION = '{version}';",
        src,
        count=1,
    )
    if n != 1:
        print("WARNING: VERSION line not found in sw.js; cache stamp skipped")
        return
    # The CORE precache list derives from the same PAGES registry as the
    # sitemap, so a new page precaches itself on the next build. The
    # Previous Walls archive pages join by discovery (wall_page_names).
    core = (["./"] + [name for name, _pri in PAGES] + wall_page_names()
            + CORE_ASSETS)
    core_line = "const CORE = [" + ", ".join(f"'{p}'" for p in core) + "];"
    new, n = re.subn(r"const CORE = \[.*\];", core_line, new, count=1)
    if n != 1:
        print("WARNING: CORE line not found in sw.js; precache list skipped")
        return
    if new != src:
        open(sw_path, "w").write(new)
        print(f"sw.js VERSION stamped: {version}")


def grid_figure(entry, width, height, alt, small):
    """One Selected Works grid figure. The lightbox data attributes
    (issue #52) carry the photo's slug, title and — when the hand-written
    fields exist in gallery.json — its date and place, so script.js can
    open the in-site viewer; the caption title still links to the
    photo's own page for anyone who lands there directly. The PRINT
    button under the caption is a plain link to the photo page (the
    prints consolidation, Dec 2026): script.js's viewer binding lets
    .print-btn clicks through instead of opening the viewer."""
    slug = entry["slug"]
    title = html.escape(entry["title"])
    attrs = (
        f' data-key="{html.escape(slug, quote=True)}"'
        f' data-name="{html.escape(entry["title"], quote=True)}"'
    )
    if entry.get("date"):
        attrs += f' data-date="{html.escape(entry["date"], quote=True)}"'
    if entry.get("place"):
        attrs += f' data-place="{html.escape(entry["place"], quote=True)}"'
    attrs += f' data-link="photo/{slug}.html" data-link-label="View photo page"'
    return (
        f'      <figure{attrs}><button type="button" class="frame-trigger" aria-label="View {title} full screen"><picture><source srcset="images/{slug}.avif" type="image/avif"><source srcset="images/{slug}.webp" type="image/webp">'
        f'<img src="images/{slug}.jpg" width="{width}" height="{height}" loading="lazy" alt="{html.escape(alt, quote=True)}"></picture></button>'
        f'<figcaption><a class="photo-link" href="photo/{slug}.html">{title}</a>{small}</figcaption>'
        f'<div class="frame-actions"><a class="print-btn" href="photo/{slug}.html">PRINT</a>'
        f'<a class="license-btn" href="licensing.html" title="License this photograph" aria-label="License this photograph"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M9 13h6"/><path d="M9 17h6"/></svg></a></div></figure>'
    )


def main():
    os.makedirs(IMAGES, exist_ok=True)
    data = {"photos": []}
    if os.path.exists(DATA):
        data = json.load(open(DATA))

    files = sorted(
        f for f in os.listdir(PHOTOS) if f.lower().endswith((".jpg", ".jpeg"))
    )

    # Match gallery.json entries to source files: by the recorded "src"
    # filename when present, else by the legacy rule (slug == slugified
    # filename). Order: existing gallery.json order first, then new drops.
    ordered = []
    used_files = set()
    for p in data.get("photos", []):
        src = p.get("src")
        if src not in files:
            src = next(
                (f for f in files if slugify(f) == p["slug"] and f not in used_files),
                None,
            )
        if src is None or src in used_files:
            continue
        used_files.add(src)
        entry = {
            "slug": p["slug"],
            "title": p["title"],
            "added": p.get("added") or TODAY,
            "src": src,
        }
        # Hand-written fields survive rebuilds; the pipeline owns the rest.
        for key in ("place", "story", "date", "slot"):
            if p.get(key):
                entry[key] = p[key]
        ordered.append(entry)
    for f in files:
        if f not in used_files:
            s = slugify(f)
            ordered.append(
                {"slug": s, "title": title_from_slug(s), "added": TODAY, "src": f}
            )

    # Descriptive slugs: a photo publishes under the slug of its title, so
    # setting a real title in gallery.json renames the published files (and
    # every generated reference) on the next build. Collisions get a -2, -3
    # suffix; auto-generated titles slugify back to the filename slug, so
    # un-renamed drops keep their camera-name slug until they get a title.
    taken = set(PROTECTED)
    for entry in ordered:
        base = slugify(entry["title"]) or entry["slug"]
        final, n = base, 2
        while final in taken:
            final = f"{base}-{n}"
            n += 1
        taken.add(final)
        entry["slug"] = final

    figures = []
    photo_data = []
    live_slugs = set()
    for entry in ordered:
        slug = entry["slug"]
        src = os.path.join(PHOTOS, entry["src"])
        live_slugs.add(slug)
        img = Image.open(src).convert("RGB")
        if img.width > MAXW:
            img = img.resize(
                (MAXW, round(img.height * MAXW / img.width)), Image.LANCZOS
            )
        img = _save_derivatives(img, slug, IMAGES)
        exif = exif_data(src)
        line = format_exif(exif)
        if exif:
            entry["exif"] = exif
        alt = alt_text(entry["title"], entry.get("place"), line)
        photo_data.append(
            {
                "slug": slug,
                "title": entry["title"],
                "added": entry["added"],
                "w": img.width,
                "h": img.height,
                "exif": exif,
                "exif_line": line,
                "place": entry.get("place"),
                "story": entry.get("story"),
                "alt": alt,
            }
        )
        small = f'<small class="exif">{html.escape(line)}</small>' if line else ""
        figures.append(grid_figure(entry, img.width, img.height, alt, small))

    # Remove outputs for photos that left the drop folder.
    for f in os.listdir(IMAGES):
        stem, ext = os.path.splitext(f)
        if ext.lower() in (".jpg", ".webp", ".avif") and stem not in live_slugs | PROTECTED:
            os.remove(os.path.join(IMAGES, f))

    # Regenerate the gallery + photo-data blocks in selected.html.
    page = open(GALLERY_PAGE).read()
    block = "<!-- GALLERY:START -->\n" + "\n".join(figures) + "\n      <!-- GALLERY:END -->"
    page, n = re.subn(
        r"<!-- GALLERY:START -->.*?<!-- GALLERY:END -->",
        lambda _m: block,
        page,
        flags=re.S,
    )
    if n != 1:
        print("ERROR: gallery markers not found in selected.html", file=sys.stderr)
        return 1
    pd_block = photodata_block(photo_data)
    page, n = re.subn(
        r"<!-- PHOTODATA:START -->.*?<!-- PHOTODATA:END -->",
        lambda _m: pd_block,
        page,
        flags=re.S,
    )
    if n != 1:
        print("WARNING: PHOTODATA markers not found in selected.html; JSON-LD skipped")
    open(GALLERY_PAGE, "w").write(page)

    write_og_cards(photo_data)
    write_photo_pages(photo_data)
    write_sitemap(photo_data)
    write_feed(photo_data)
    write_selected_feed(photo_data)

    with open(DATA, "w") as fh:
        json.dump({"photos": ordered}, fh, indent=2)
        fh.write("\n")
    bump_sw_version()
    # Defacement watch (issue #26): every build rehashes the served tree,
    # so the live-vs-repo comparison never false-alarms on a photo drop.
    import make_manifest
    manifest = make_manifest.write_manifest()
    print(f"Gallery built: {len(figures)} photos; sitemap + feed regenerated; "
          f"manifest rehashed ({len(manifest['files'])} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
