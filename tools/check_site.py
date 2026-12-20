#!/usr/bin/env python3
"""Prism Thief site quality gate (stdlib only).

Checks, against the files on disk:
  - every internal link/image/script/style referenced by the HTML pages exists
  - index.html and prints.html carry title, description, canonical, og:image
  - the photo-data JSON-LD block is present in index.html
  - every image file is within the per-file weight budget
  - sitemap.xml and feed.xml are well-formed XML
  - gallery.json is valid and in sync with photos/ and images/

Usage: python tools/check_site.py [site_root]   (default: repo root)
Exit code 0 = pass, 1 = failures printed to stdout.
"""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)
PAGES = ["index.html", "prints.html", "presets.html", "404.html"]
META_PAGES = ["index.html", "prints.html", "presets.html"]
IMAGE_BUDGET = 500_000  # bytes per image file
failures = []


def fail(msg):
    failures.append(msg)


class RefCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("href", "src", "srcset") and value:
                self.refs.append(value)


def check_refs():
    for page in PAGES:
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            fail(f"{page}: page missing")
            continue
        parser = RefCollector()
        parser.feed(open(path, encoding="utf-8").read())
        for ref in parser.refs:
            if ref.startswith(("http://", "https://", "mailto:", "#", "data:")):
                continue
            target = ref.split("#")[0].split("?")[0]
            if not target:
                continue
            local = target.lstrip("/")
            if local == "" or local.endswith("/"):
                local += "index.html"
            if not os.path.exists(os.path.join(ROOT, local)):
                fail(f"{page}: broken reference -> {ref}")


def check_meta():
    for page in META_PAGES:
        text = open(os.path.join(ROOT, page), encoding="utf-8").read()
        for needle, label in [
            ("<title>", "title"),
            ('name="description"', "meta description"),
            ('rel="canonical"', "canonical"),
            ('property="og:image"', "og:image"),
        ]:
            if needle not in text:
                fail(f"{page}: missing {label}")
    index = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    if "PHOTODATA:START" not in index:
        fail("index.html: photo-data JSON-LD block missing")


def check_images():
    images = os.path.join(ROOT, "images")
    total = 0
    for f in sorted(os.listdir(images)):
        size = os.path.getsize(os.path.join(images, f))
        total += size
        if size > IMAGE_BUDGET:
            fail(f"images/{f}: {size // 1024} KB over the {IMAGE_BUDGET // 1000} KB budget")
    print(f"images/: {len(os.listdir(images))} files, {total // 1024} KB total")


def check_xml():
    for name in ("sitemap.xml", "feed.xml"):
        try:
            ET.parse(os.path.join(ROOT, name))
        except Exception as e:
            fail(f"{name}: not well-formed XML ({e})")


def check_gallery_sync():
    try:
        data = json.load(open(os.path.join(ROOT, "gallery.json")))
    except Exception as e:
        fail(f"gallery.json: invalid ({e})")
        return
    slugs = [p["slug"] for p in data.get("photos", [])]
    for slug in slugs:
        for ext in ("jpg", "webp"):
            if not os.path.exists(os.path.join(ROOT, "images", f"{slug}.{ext}")):
                fail(f"gallery: images/{slug}.{ext} missing")
    photos = {
        os.path.splitext(f)[0].lower().replace(" ", "-")
        for f in os.listdir(os.path.join(ROOT, "photos"))
        if f.lower().endswith((".jpg", ".jpeg"))
    }
    import re

    def slugify(name):
        return re.sub(r"[^a-z0-9]+", "-", os.path.splitext(name)[0].lower()).strip("-")

    photo_slugs = {
        slugify(f)
        for f in os.listdir(os.path.join(ROOT, "photos"))
        if f.lower().endswith((".jpg", ".jpeg"))
    }
    for s in photo_slugs - set(slugs):
        fail(f"gallery: photos/ has {s} but gallery.json does not (run the pipeline)")
    for s in set(slugs) - photo_slugs:
        fail(f"gallery: gallery.json lists {s} but photos/ does not have it")


def check_exif_sync():
    """gallery.json EXIF blocks and the rendered gallery captions must agree:
    EXIF on record means a mono caption under the frame; no EXIF means no
    caption furniture at all."""
    try:
        data = json.load(open(os.path.join(ROOT, "gallery.json")))
    except Exception:
        return  # check_gallery_sync already reports invalid JSON
    index = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    figures = {}
    for m in re.finditer(r"<figure.*?</figure>", index, re.S):
        sm = re.search(r"images/([a-z0-9-]+)\.jpg", m.group(0))
        if sm:
            figures[sm.group(1)] = m.group(0)
    allowed = {"camera", "lens", "aperture", "shutter", "iso", "stock"}
    for p in data.get("photos", []):
        fig = figures.get(p["slug"])
        if fig is None:
            continue  # check_gallery_sync reports the mismatch
        exif = p.get("exif")
        if exif:
            if not isinstance(exif, dict) or not exif or not set(exif) <= allowed:
                fail(f"gallery: {p['slug']} EXIF block in gallery.json is malformed")
            if '<small class="exif">' not in fig:
                fail(f"gallery: {p['slug']} has EXIF in gallery.json but no caption in index.html")
        elif "<small" in fig:
            fail(f"gallery: {p['slug']} renders a caption but gallery.json has no EXIF for it")


def check_photo_pages():
    """Every gallery photo has a canonical page under photo/, carrying
    ImageObject data, with all of its relative references resolving; no
    stale pages for photos that left the gallery."""
    try:
        data = json.load(open(os.path.join(ROOT, "gallery.json")))
    except Exception:
        return  # check_gallery_sync already reports invalid JSON
    slugs = [p["slug"] for p in data.get("photos", [])]
    photo_dir = os.path.join(ROOT, "photo")
    for slug in slugs:
        path = os.path.join(photo_dir, slug + ".html")
        if not os.path.exists(path):
            fail(f"photo/{slug}.html: page missing (run the pipeline)")
            continue
        text = open(path, encoding="utf-8").read()
        if '"@type": "ImageObject"' not in text:
            fail(f"photo/{slug}.html: ImageObject JSON-LD missing")
        parser = RefCollector()
        parser.feed(text)
        for ref in parser.refs:
            if ref.startswith(("http://", "https://", "mailto:", "#", "data:")):
                continue
            target = ref.split("#")[0].split("?")[0]
            if not target:
                continue
            local = os.path.normpath(os.path.join("photo", target))
            if local.endswith("/"):
                local += "index.html"
            if not os.path.exists(os.path.join(ROOT, local)):
                fail(f"photo/{slug}.html: broken reference -> {ref}")
    if os.path.isdir(photo_dir):
        for f in sorted(os.listdir(photo_dir)):
            if f.endswith(".html") and f[:-5] not in slugs:
                fail(f"photo/{f}: stale photo page with no matching gallery photo")


def main():
    check_refs()
    check_meta()
    check_images()
    check_xml()
    check_gallery_sync()
    check_exif_sync()
    check_photo_pages()
    if failures:
        print("SITE CHECK FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("SITE CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
