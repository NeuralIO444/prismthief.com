import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

from checks.common import *  # noqa: F401,F403
from checks.common import (
    ROOT, _extract_block, _photo_pages, _root_pages, fail, failures)

def check_images():
    images = os.path.join(ROOT, "images")
    total = 0
    count = 0
    for dirpath, _dirs, names in os.walk(images):
        for f in sorted(names):
            path = os.path.join(dirpath, f)
            size = os.path.getsize(path)
            total += size
            count += 1
            if size > IMAGE_BUDGET:
                rel = os.path.relpath(path, ROOT)
                fail(f"{rel}: {size // 1024} KB over the {IMAGE_BUDGET // 1000} KB budget")
    print(f"images/: {count} files, {total // 1024} KB total")


def check_gallery_sync():
    try:
        data = json.load(open(os.path.join(ROOT, "gallery.json")))
    except Exception as e:
        fail(f"gallery.json: invalid ({e})")
        return
    entries = data.get("photos", [])
    photo_files = {
        f
        for f in os.listdir(os.path.join(ROOT, "photos"))
        if f.lower().endswith((".jpg", ".jpeg"))
    }

    def slugify(name):
        return re.sub(
            r"[^a-z0-9]+", "-", os.path.splitext(name)[0].lower()
        ).strip("-")

    matched = set()
    for p in entries:
        slug = p["slug"]
        for ext in ("jpg", "webp", "avif"):
            if not os.path.exists(os.path.join(ROOT, "images", f"{slug}.{ext}")):
                fail(f"gallery: images/{slug}.{ext} missing")
        # The published slug must be the title's slug (a -N collision suffix
        # is the only sanctioned deviation).
        base = slugify(p["title"])
        if slug != base and not re.fullmatch(re.escape(base) + r"-\d+", slug):
            fail(f"gallery: {slug} is not the slug of its title (run the pipeline)")
        src = p.get("src")
        if src:
            if src not in photo_files:
                fail(f"gallery: {slug} records src {src} but photos/ does not have it")
            matched.add(src)
        else:
            hit = next((f for f in photo_files if slugify(f) == slug), None)
            if hit is None:
                fail(f"gallery: gallery.json lists {slug} but photos/ does not have it")
            else:
                matched.add(hit)
    for f in sorted(photo_files - matched):
        fail(f"gallery: photos/ has {f} but gallery.json does not (run the pipeline)")


def check_exif_sync():
    """gallery.json EXIF blocks and the rendered gallery captions must agree:
    EXIF on record means a mono caption under the frame; no EXIF means no
    caption furniture at all."""
    try:
        data = json.load(open(os.path.join(ROOT, "gallery.json")))
    except Exception:
        return  # check_gallery_sync already reports invalid JSON
    gallery_page = open(os.path.join(ROOT, "selected.html"), encoding="utf-8").read()
    figures = {}
    for m in re.finditer(r"<figure.*?</figure>", gallery_page, re.S):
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
                fail(f"gallery: {p['slug']} has EXIF in gallery.json but no caption in selected.html")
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
        og = (
            "https://www.prismthief.com"
            f"/images/og/{slug}.jpg"
        )
        if f'property="og:image" content="{og}"' not in text:
            fail(f"photo/{slug}.html: og:image does not point at its generated card")
        if not os.path.exists(os.path.join(ROOT, "images", "og", slug + ".jpg")):
            fail(f"images/og/{slug}.jpg: OG card missing (run the pipeline)")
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


def check_sitemap_images():
    """The sitemap must carry an image entry (loc + title + caption) for
    every gallery photo under the gallery URL, and each photo page must
    carry its own photo's entry."""
    try:
        data = json.load(open(os.path.join(ROOT, "gallery.json")))
    except Exception:
        return  # check_gallery_sync already reports invalid JSON
    slugs = [p["slug"] for p in data.get("photos", [])]
    site = "https://www.prismthief.com"
    ns = {
        "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
        "image": "http://www.google.com/schemas/sitemap-image/1.1",
    }
    try:
        root = ET.parse(os.path.join(ROOT, "sitemap.xml")).getroot()
    except Exception:
        return  # check_xml already reports malformed XML
    by_loc = {}
    for url in root.findall("sm:url", ns):
        loc = url.findtext("sm:loc", default="", namespaces=ns)
        imgs = url.findall("image:image", ns)
        by_loc[loc] = imgs
        for img in imgs:
            for tag in ("image:loc", "image:title", "image:caption"):
                if not img.findtext(tag, default="", namespaces=ns):
                    fail(f"sitemap: image entry under {loc} is missing {tag}")
    gallery_imgs = by_loc.get(site + "/selected.html", [])
    if len(gallery_imgs) != len(slugs):
        fail(
            f"sitemap: gallery URL carries {len(gallery_imgs)} image entries "
            f"for {len(slugs)} photos"
        )
    for slug in slugs:
        page_imgs = by_loc.get(f"{site}/photo/{slug}.html", [])
        locs = [
            img.findtext("image:loc", default="", namespaces=ns) for img in page_imgs
        ]
        if locs != [f"{site}/images/{slug}.jpg"]:
            fail(f"sitemap: photo/{slug}.html does not carry exactly its own image entry")
