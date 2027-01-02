import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

from checks.common import *  # noqa: F401,F403
from checks.common import (
    ROOT, _extract_block, _photo_pages, _root_pages, fail, failures)

def check_security():
    """Security posture (issue #23): every served page carries the
    meta-delivered Content-Security-Policy and the referrer policy, and no
    page loads an external resource that is not SRI-pinned, apart from the
    one sanctioned Google Analytics tag (see SANCTIONED_EXTERNAL below).
    (Anchors and
    canonical/alternate links are metadata, not loads, and are exempt;
    frame-ancestors cannot be delivered via <meta> — accepted gap,
    documented in SECURITY-SPEC.md.)"""
    load_attrs = {
        "script": "src", "img": "src", "source": "srcset", "iframe": "src",
        "embed": "src", "object": "data", "video": "src", "audio": "src",
        "track": "src", "input": "src",
    }

    # Sanctioned exception (Matt's ruling, 2027-01-01): the Google
    # Analytics tag is the one external script the site loads. gtag.js
    # is served dynamically, so it cannot carry an SRI hash; the
    # exemption is pinned to this exact URL, measurement ID included —
    # any other un-pinned external load still fails.
    SANCTIONED_EXTERNAL = {
        "https://www.googletagmanager.com/gtag/js?id=G-6LDQ64F38T",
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
                if first in SANCTIONED_EXTERNAL:
                    continue
                fail(f"{page}: un-pinned external resource <{tag}> -> {first}")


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
        if footer is not None and is_photo:
            footer = footer.replace('href="../', 'href="')
            footer = footer.replace('src="../', 'src="')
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
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "prices.json"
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
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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

def check_js_bundle():
    """script.js is a bundle of the js/ modules (tools/build_js.py);
    it must equal their concatenation exactly, so an edit to a module
    that was never rebuilt — or a hand edit to the bundle — fails."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "build_js", os.path.join(ROOT, "tools", "build_js.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    path = os.path.join(ROOT, "script.js")
    current = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    if current != mod.bundle(ROOT):
        fail("script.js: bundle differs from the js/ modules "
             "(rebuild with python tools/build_js.py)")

