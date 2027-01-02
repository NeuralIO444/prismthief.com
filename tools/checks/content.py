import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

from checks.common import *  # noqa: F401,F403
from checks.common import (
    ROOT, _extract_block, _go_pages, _photo_pages, _root_pages, fail, failures)

def check_refs():
    for page in _root_pages() + _go_pages():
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
    for page in [p for p in _root_pages() if p != "404.html"]:
        text = open(os.path.join(ROOT, page), encoding="utf-8").read()
        for needle, label in [
            ("<title>", "title"),
            ('name="description"', "meta description"),
            ('rel="canonical"', "canonical"),
            ('property="og:image"', "og:image"),
        ]:
            if needle not in text:
                fail(f"{page}: missing {label}")
        m = re.search(r'property="og:image" content="([^"]+)"', text)
        if m and "/images/" in m.group(1):
            local = "images/" + m.group(1).split("/images/", 1)[1]
            if not os.path.exists(os.path.join(ROOT, local)):
                fail(f"{page}: og:image target {local} does not exist")
    gallery_page = open(os.path.join(ROOT, "selected.html"), encoding="utf-8").read()
    if "PHOTODATA:START" not in gallery_page:
        fail("selected.html: photo-data JSON-LD block missing")


def check_xml():
    for name in ("sitemap.xml", "feed.xml"):
        try:
            ET.parse(os.path.join(ROOT, name))
        except Exception as e:
            fail(f"{name}: not well-formed XML ({e})")


def check_alt_text():
    """Every gallery and photo-page image carries the generated alt text
    (title + place + EXIF caption) — present, non-empty, and in agreement
    between the gallery figure and the photo page."""
    try:
        data = json.load(open(os.path.join(ROOT, "gallery.json")))
    except Exception:
        return  # check_gallery_sync already reports invalid JSON
    gallery_page = open(os.path.join(ROOT, "selected.html"), encoding="utf-8").read()
    gallery_alt = {}
    for m in re.finditer(r"<figure.*?</figure>", gallery_page, re.S):
        sm = re.search(r"images/([a-z0-9-]+)\.jpg", m.group(0))
        am = re.search(r'<img[^>]*\balt="([^"]*)"', m.group(0))
        if sm:
            gallery_alt[sm.group(1)] = am.group(1) if am else None
    for p in data.get("photos", []):
        slug = p["slug"]
        alt = gallery_alt.get(slug)
        if not alt:
            fail(f"gallery: {slug} image has no alt text in selected.html")
            continue
        if alt == p["title"] and (p.get("place") or p.get("exif")):
            fail(f"gallery: {slug} alt text ignores its place/EXIF (run the pipeline)")
        page_path = os.path.join(ROOT, "photo", slug + ".html")
        if os.path.exists(page_path):
            text = open(page_path, encoding="utf-8").read()
            fig = re.search(r'<figure class="photo-full">.*?</figure>', text, re.S)
            pm = re.search(r'<img[^>]*\balt="([^"]*)"', fig.group(0)) if fig else None
            if not pm or pm.group(1) != alt:
                fail(f"photo/{slug}.html: alt text missing or differs from the gallery")


def check_no_plaintext_email():
    """Anti-spam (issue #25): no plaintext email address anywhere in the
    built output a harvester can scrape — pages, photo pages, feed,
    sitemap, JSON, scripts, styles, repo docs. Contact links carry the
    address in data attributes and are assembled by contact.js at
    runtime, so the contiguous string never ships."""
    pattern = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    targets = []
    for name in sorted(os.listdir(ROOT)):
        if name.endswith((".html", ".xml", ".json", ".js", ".css",
                          ".webmanifest", ".txt", ".md")):
            targets.append(name)
    for sub in ("photo", ".well-known", "js"):
        subdir = os.path.join(ROOT, sub)
        if os.path.isdir(subdir):
            targets += [
                f"{sub}/{f}" for f in sorted(os.listdir(subdir))
                if os.path.isfile(os.path.join(subdir, f))
            ]
    targets += _go_pages()
    for rel in targets:
        text = open(
            os.path.join(ROOT, rel), encoding="utf-8", errors="ignore"
        ).read()
        for m in pattern.finditer(text):
            fail(f"{rel}: plaintext email address in built output ({m.group(0)})")
