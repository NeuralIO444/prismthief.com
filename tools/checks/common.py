"""Shared state for the site checks: the failures list every check
appends to, the canonical constants, and page discovery."""
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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


def _go_pages():
    go_dir = os.path.join(ROOT, "go")
    if not os.path.isdir(go_dir):
        return []
    out = []
    for dp, _dn, fn in os.walk(go_dir):
        for f in sorted(fn):
            if f.endswith(".html"):
                out.append(os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, "/"))
    return sorted(out)


def _extract_block(text, pattern):
    m = re.search(pattern, text, re.S)
    return m.group(0) if m else None


CANONICAL_CSP = "default-src 'self'; script-src 'self' https://www.googletagmanager.com 'sha256-TuGg3DvTw9oc3aHvufjLJnWrXCExhBpd775b0fzjtvI='; style-src 'self'; img-src 'self' https://prismthief-web.goatcounter.com https://*.google-analytics.com https://*.googletagmanager.com; font-src 'self'; connect-src 'self' https://prismthief-web.goatcounter.com https://*.google-analytics.com https://*.analytics.google.com https://*.googletagmanager.com; manifest-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'"


CANONICAL_CSP_404 = "default-src 'self'; script-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self'; font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'"
