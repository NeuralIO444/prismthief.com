#!/usr/bin/env python3
"""Prism Thief site quality gate (stdlib only).

Checks, against the files on disk:
  - every internal link/image/script/style referenced by the HTML pages exists
  - index.html and selected.html carry title, description, canonical, og:image
  - the photo-data JSON-LD block is present in selected.html
  - every image file is within the per-file weight budget
  - sitemap.xml and feed.xml are well-formed XML
  - gallery.json is valid and in sync with photos/ and images/
  - the shared furniture (CSP, header, footer) is identical on every page
  - the sitemap and the sw.js precache list cover exactly the pages on disk
  - the sw.js VERSION stamp matches the content of the served tree
  - every print price printed on the site matches tools/prices.json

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
PAGES = ["index.html", "selected.html", "presets.html", "los-angeles.html", "404.html"]
META_PAGES = ["index.html", "selected.html", "presets.html", "los-angeles.html"]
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
        m = re.search(r'property="og:image" content="([^"]+)"', text)
        if m and "/images/" in m.group(1):
            local = "images/" + m.group(1).split("/images/", 1)[1]
            if not os.path.exists(os.path.join(ROOT, local)):
                fail(f"{page}: og:image target {local} does not exist")
    gallery_page = open(os.path.join(ROOT, "selected.html"), encoding="utf-8").read()
    if "PHOTODATA:START" not in gallery_page:
        fail("selected.html: photo-data JSON-LD block missing")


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


def check_security():
    """Security posture (issue #23): every served page carries the
    meta-delivered Content-Security-Policy and the referrer policy, and no
    page loads an external resource that is not SRI-pinned. (Anchors and
    canonical/alternate links are metadata, not loads, and are exempt;
    frame-ancestors cannot be delivered via <meta> — accepted gap,
    documented in SECURITY-SPEC.md.)"""
    load_attrs = {
        "script": "src", "img": "src", "source": "srcset", "iframe": "src",
        "embed": "src", "object": "data", "video": "src", "audio": "src",
        "track": "src", "input": "src",
    }

    class ResourceAudit(HTMLParser):
        def __init__(self):
            super().__init__()
            self.loads = []

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "link":
                # Only fetched link types count as loads.
                if a.get("rel") in ("stylesheet", "icon", "apple-touch-icon",
                                    "manifest", "preload", "modulepreload"):
                    if a.get("href"):
                        self.loads.append((tag, a["href"], "integrity" in a))
                return
            attr = load_attrs.get(tag)
            if attr and a.get(attr):
                self.loads.append((tag, a[attr], "integrity" in a))

        handle_startendtag = handle_starttag

    pages = list(PAGES)
    photo_dir = os.path.join(ROOT, "photo")
    if os.path.isdir(photo_dir):
        pages += [
            f"photo/{f}" for f in sorted(os.listdir(photo_dir)) if f.endswith(".html")
        ]
    for page in pages:
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            continue  # other checks report missing pages
        text = open(path, encoding="utf-8").read()
        m = re.search(
            r'http-equiv="Content-Security-Policy" content="([^"]+)"', text
        )
        if not m:
            fail(f"{page}: Content-Security-Policy meta missing")
        elif "default-src 'self'" not in m.group(1):
            fail(f"{page}: CSP does not baseline at default-src 'self'")
        else:
            # Tightened directive set (issue #30): the site needs no
            # plugins, no <base> rewriting, and has no forms at all.
            for directive in ("object-src 'none'", "base-uri 'self'",
                              "form-action 'none'"):
                if directive not in m.group(1):
                    fail(f"{page}: CSP missing tightened directive {directive}")
        if 'name="referrer"' not in text:
            fail(f"{page}: referrer-policy meta missing")
        audit = ResourceAudit()
        audit.feed(text)
        for tag, ref, has_integrity in audit.loads:
            first = ref.split(",")[0].strip().split(" ")[0]
            if first.startswith(("http://", "https://", "//")) and not has_integrity:
                fail(f"{page}: un-pinned external resource <{tag}> -> {first}")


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
    for sub in ("photo", ".well-known"):
        subdir = os.path.join(ROOT, sub)
        if os.path.isdir(subdir):
            targets += [
                f"{sub}/{f}" for f in sorted(os.listdir(subdir))
                if os.path.isfile(os.path.join(subdir, f))
            ]
    for rel in targets:
        text = open(
            os.path.join(ROOT, rel), encoding="utf-8", errors="ignore"
        ).read()
        for m in pattern.finditer(text):
            fail(f"{rel}: plaintext email address in built output ({m.group(0)})")


# The canonical Content-Security-Policy for every content page (root and
# photo pages). 404.html deliberately carries a stricter one (it is a
# standalone page with inline styles and no scripts). Pinned here so a
# one-page edit cannot silently fork the site's security policy.
CANONICAL_CSP = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' https://prismthief-web.goatcounter.com; font-src 'self'; connect-src 'self' https://prismthief-web.goatcounter.com; manifest-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'"
CANONICAL_CSP_404 = "default-src 'self'; script-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self'; font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'"


def _root_pages():
    return sorted(
        f for f in os.listdir(ROOT)
        if f.endswith(".html") and os.path.isfile(os.path.join(ROOT, f))
    )


def _photo_pages():
    photo_dir = os.path.join(ROOT, "photo")
    if not os.path.isdir(photo_dir):
        return []
    return [
        f"photo/{f}" for f in sorted(os.listdir(photo_dir))
        if f.endswith(".html")
    ]


def _extract_block(text, pattern):
    m = re.search(pattern, text, re.S)
    return m.group(0) if m else None


def check_shared_blocks():
    """Shared-furniture pinning: the header, footer, and CSP are
    single-sourced from tools/partials/ and stamped onto every root
    page by tools/build_pages.py and into every photo page by the
    build_gallery template — 24 served copies of each. The partials
    are the only source; photo pages are compared
    after stripping their ../ path prefixes, and index.html's two
    sanctioned anchor variants (wordmark -> #top, Work -> #work) are
    mapped back to the canonical links before comparing."""
    pages = [(p, False) for p in _root_pages() if p != "404.html"]
    pages += [(p, True) for p in _photo_pages()]
    for page, _is_photo in pages:
        text = open(os.path.join(ROOT, page), encoding="utf-8").read()
        m = re.search(
            r'http-equiv="Content-Security-Policy" content="([^"]+)"', text
        )
        if not m:
            fail(f"{page}: Content-Security-Policy meta missing")
        elif m.group(1) != CANONICAL_CSP:
            fail(f"{page}: CSP differs from the canonical policy — a CSP "
                 "change must land on every page and the photo template "
                 "together")
    text404 = open(os.path.join(ROOT, "404.html"), encoding="utf-8").read()
    m = re.search(
        r'http-equiv="Content-Security-Policy" content="([^"]+)"', text404
    )
    if not m or m.group(1) != CANONICAL_CSP_404:
        fail("404.html: CSP differs from its pinned stricter policy")
    # The canonical furniture lives in tools/partials/ (SPEC SS10);
    # every page and generator is compared against those two files.
    partials = os.path.join(ROOT, "tools", "partials")
    with open(os.path.join(partials, "header.html"), encoding="utf-8") as fh:
        canon_header = fh.read()
    with open(os.path.join(partials, "footer.html"), encoding="utf-8") as fh:
        canon_footer = fh.read()
    for page, is_photo in pages:
        text = open(os.path.join(ROOT, page), encoding="utf-8").read()
        header = _extract_block(text, r'<header class="site-head">.*?</header>')
        if header is None:
            fail(f"{page}: site header block missing")
        else:
            if is_photo:
                header = header.replace('href="../', 'href="')
                header = header.replace('src="../', 'src="')
            if page == "index.html":
                header = header.replace('href="#top"', 'href="index.html"')
                header = header.replace('href="#work"', 'href="index.html"')
            if header != canon_header:
                fail(f"{page}: header block differs from the canonical "
                     "copy in tools/partials")
        footer = _extract_block(text, r"<footer>.*?</footer>")
        if footer != canon_footer:
            fail(f"{page}: footer block differs from the canonical "
                 "copy in tools/partials")


def check_page_registry():
    """The sitemap and the sw.js CORE precache list must each cover
    exactly the root content pages on disk (every root *.html except
    404.html). build_gallery.py derives both from its PAGES registry;
    this check catches a registry — or a hand edit — that forgot a page
    (the now.html/press.html sitemap omission)."""
    expected = {p for p in _root_pages() if p != "404.html"}
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    m = re.search(r"const CORE = \[(.*?)\];", sw, re.S)
    if not m:
        fail("sw.js: CORE precache list not found")
    else:
        core = set(re.findall(r"'([^']+)'", m.group(1)))
        core_pages = {e for e in core if e.endswith(".html")}
        if core_pages != expected:
            fail(f"sw.js: CORE pages {sorted(core_pages)} != root pages "
                 f"on disk {sorted(expected)}")
        if "./" not in core:
            fail("sw.js: CORE precache list is missing './'")
    try:
        sitemap = ET.parse(os.path.join(ROOT, "sitemap.xml")).getroot()
    except Exception:
        return  # check_xml already reports malformed XML
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    site = "https://www.prismthief.com"
    got = set()
    for loc in sitemap.findall(".//sm:loc", ns):
        url = loc.text or ""
        if url == site + "/":
            got.add("index.html")
        elif (url.startswith(site + "/") and url.endswith(".html")
              and "/photo/" not in url):
            got.add(url[len(site) + 1:])
    if got != expected:
        fail(f"sitemap.xml: root pages {sorted(got)} != root pages on "
             f"disk {sorted(expected)}")


def check_sw_stamp():
    """Issue #37: sw.js VERSION must equal the stamp derived from the
    served tree (tools/make_manifest.py::sw_version), so a hand edit
    that bypassed the builders cannot drift the stamp silently."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_manifest

    files = make_manifest.compute_manifest(ROOT)["files"]
    expected = make_manifest.sw_version(files)
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    m = re.search(r"const VERSION = '([^']*)';", sw)
    if not m:
        fail("sw.js: VERSION line not found")
    elif m.group(1) != expected:
        fail(f"sw.js: VERSION {m.group(1)} != content stamp {expected} "
             "(regenerate with python3 tools/make_manifest.py)")


def check_prices():
    """Print prices are single-sourced in tools/prices.json. Every price
    mention in selected.html, los-angeles.html, and tools/build_gallery.py
    must be a canonical price, and the pairings the site publishes (the
    Product JSON-LD offers on selected.html, the LA page's priceRange
    and prose sentence) must be the canonical ones — so the site can
    never disagree with itself about a price in public.

    Amended in the open, Dec 2026, under Matt's prints-consolidation
    ruling: the standalone prints page was retired and prices came off
    the visible pages, so this check no longer requires a visible price
    table in prints.html. The canonical prices now live in the Product
    JSON-LD offers on selected.html, and that is what it verifies; the
    non-canonical-$ scan and the prices.json pinning are unchanged."""
    table_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "prices.json"
    )
    try:
        table = json.load(open(table_path, encoding="utf-8"))["sizes"]
    except Exception as e:
        fail(f"tools/prices.json: canonical price table unreadable ({e})")
        return
    prices = [entry["price"] for entry in table]
    allowed = set(prices)
    texts = {}
    for rel in ("selected.html", "los-angeles.html",
                os.path.join("tools", "build_gallery.py")):
        texts[rel] = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    for rel, text in texts.items():
        for m in re.finditer(r"\$(\d+)", text):
            if int(m.group(1)) not in allowed:
                fail(f"{rel}: price mention ${m.group(1)} is not in the "
                     "canonical table (tools/prices.json)")
    selected = texts["selected.html"]
    offers = sorted(
        int(v) for v in re.findall(r'"price":\s*(\d+)', selected)
    )
    if offers != sorted(prices):
        fail(f"selected.html: JSON-LD offer prices {offers} != canonical "
             f"table {sorted(prices)}")
    la = texts["los-angeles.html"]
    if f'"priceRange": "${min(prices)} - ${max(prices)}"' not in la:
        fail("los-angeles.html: JSON-LD priceRange does not match the "
             "canonical table (tools/prices.json)")
    for entry in table:
        if f"{entry['size']} — ${entry['price']}" not in la:
            fail(f"los-angeles.html: prose price for {entry['size']} at "
                 f"${entry['price']} missing or changed")


def check_manifest_sync():
    """Defacement watch (issue #26): site-manifest.json must equal a
    fresh hash of the served tree. build_gallery.py regenerates it on
    every build; after a hand edit to any served file, run
    `python tools/make_manifest.py`."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_manifest
    manifest_path = os.path.join(ROOT, "site-manifest.json")
    if not os.path.exists(manifest_path):
        fail("site-manifest.json missing — run python tools/make_manifest.py")
        return
    recorded = json.load(open(manifest_path, encoding="utf-8")).get("files", {})
    current = make_manifest.compute_manifest(ROOT)["files"]
    for rel in sorted(set(recorded) | set(current)):
        if recorded.get(rel) != current.get(rel):
            fail(f"site-manifest.json out of sync for {rel} — "
                 "run python tools/make_manifest.py")


def main():
    check_refs()
    check_meta()
    check_images()
    check_xml()
    check_gallery_sync()
    check_exif_sync()
    check_photo_pages()
    check_alt_text()
    check_sitemap_images()
    check_security()
    check_shared_blocks()
    check_page_registry()
    check_sw_stamp()
    check_prices()
    check_no_plaintext_email()
    check_manifest_sync()
    if failures:
        print("SITE CHECK FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("SITE CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
