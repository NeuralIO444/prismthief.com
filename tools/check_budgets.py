#!/usr/bin/env python3
"""Prism Thief performance & accessibility budget gate (stdlib only).

Runs alongside tools/check_site.py in .github/workflows/check.yml and fails
the build on the three regressions that used to ship unnoticed:

  1. Page image weight over budget. For each page, the weight counted is
     what a current browser actually downloads: inside a <picture>, the
     first supported variant in the site's fallback order (AVIF, then
     WebP, then the <img> JPG); a bare <img> counts its own file. Two
     budgets apply to every page:
       - eager weight (images NOT marked loading="lazy") — what blocks
         first paint;
       - total weight (every referenced image, lazy included).
  2. Missing alt text: every content <img> (non-empty src) must carry
     non-empty alt text. The one exemption is a JS-driven viewer image
     with an empty src (the lightbox), whose alt is set from the photo's
     own alt text at runtime.
  3. Non-focusable interactive elements: anything with role="button" must
     be natively focusable or carry tabindex, and every <a> must have an
     href (an anchor without one is not keyboard-reachable).

Budgets were set from the measured baseline on 2026-12-19 (index: 116 KB
eager / 2,111 KB total; prints: 443 KB total; heaviest photo page:
~250 KB) with deliberate headroom. Raise a budget only in the open, in the
commit that needs it — never silently.

Usage: python tools/check_budgets.py [site_root]   (default: repo root)
Exit code 0 = within budgets, 1 = failures printed to stdout.
"""
import os
import sys
from html.parser import HTMLParser

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)
EAGER_BUDGET = 400_000        # bytes of non-lazy image weight per page
TOTAL_BUDGET = 750_000        # bytes of image weight per page, default
TOTAL_BUDGETS = {             # pages whose weight is the gallery itself
    # index carries the rotating draw since issue #36 (measured 1,813 KB
    # on the first draw, 2026-12-21; monthly draws vary, hence headroom).
    "index.html": 2_200_000,
    # selected.html inherited the curated gallery — and its budget —
    # from index.html in the same move (measured 1,992 KB).
    "selected.html": 2_600_000,
}
failures = []


def fail(msg):
    failures.append(msg)


class PageAudit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pictures = []      # [{sources: [..], img: {..}}]
        self.standalone_imgs = []
        self._picture = None
        self.interactive = []   # (tag, attrs) for role="button" elements
        self.anchors = []       # attrs of every <a>

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("role") == "button":
            self.interactive.append((tag, a))
        if tag == "a":
            self.anchors.append(a)
        if tag == "picture":
            self._picture = {"sources": [], "img": None}
        elif tag == "source" and self._picture is not None:
            if a.get("srcset"):
                self._picture["sources"].append(a["srcset"].strip())
        elif tag == "img":
            if self._picture is not None:
                self._picture["img"] = a
            else:
                self.standalone_imgs.append(a)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == "picture" and self._picture is not None:
            self.pictures.append(self._picture)
            self._picture = None


def _local_size(page_dir, ref):
    target = ref.split("#")[0].split("?")[0]
    if not target or target.startswith(("http://", "https://", "data:")):
        return 0
    path = os.path.normpath(os.path.join(page_dir, target))
    return os.path.getsize(path) if os.path.exists(path) else 0


def _chosen_variant(picture):
    for ext in (".avif", ".webp"):
        for src in picture["sources"]:
            if src.split("?")[0].endswith(ext):
                return src
    img = picture["img"] or {}
    return img.get("src", "")


def audit_page(path):
    rel = os.path.relpath(path, ROOT)
    page_dir = os.path.dirname(path)
    audit = PageAudit()
    audit.feed(open(path, encoding="utf-8").read())

    eager = total = 0
    imgs = []
    for picture in audit.pictures:
        img = picture["img"] or {}
        imgs.append(img)
        size = _local_size(page_dir, _chosen_variant(picture))
        total += size
        if img.get("loading") != "lazy":
            eager += size
    for img in audit.standalone_imgs:
        imgs.append(img)
        size = _local_size(page_dir, img.get("src", ""))
        total += size
        if img.get("loading") != "lazy":
            eager += size

    if eager > EAGER_BUDGET:
        fail(f"{rel}: eager image weight {eager // 1024} KB over the "
             f"{EAGER_BUDGET // 1000} KB budget")
    total_budget = TOTAL_BUDGETS.get(rel, TOTAL_BUDGET)
    if rel.startswith("wall-") and rel.endswith(".html"):
        # Previous Walls archive pages carry a full monthly draw —
        # the same wall the homepage carries — so they share its
        # budget (issue #61).
        total_budget = TOTAL_BUDGETS["index.html"]
    if total > total_budget:
        fail(f"{rel}: total image weight {total // 1024} KB over the "
             f"{total_budget // 1000} KB budget")

    for img in imgs:
        src = img.get("src", "")
        if not src:
            continue  # JS-driven viewer image; alt is set at runtime
        if not (img.get("alt") or "").strip():
            fail(f"{rel}: <img src=\"{src}\"> has no alt text")

    for tag, a in audit.interactive:
        natively_focusable = tag in ("button", "input", "select", "textarea") or (
            tag == "a" and a.get("href")
        )
        if not natively_focusable and "tabindex" not in a:
            fail(f"{rel}: <{tag} role=\"button\"> is not keyboard-focusable "
                 f"(no tabindex)")
    for a in audit.anchors:
        if not a.get("href"):
            fail(f"{rel}: <a> without href is not keyboard-focusable")


def main():
    pages = []
    for name in sorted(os.listdir(ROOT)):
        if name.endswith(".html"):
            pages.append(os.path.join(ROOT, name))
    photo_dir = os.path.join(ROOT, "photo")
    if os.path.isdir(photo_dir):
        for name in sorted(os.listdir(photo_dir)):
            if name.endswith(".html"):
                pages.append(os.path.join(photo_dir, name))
    for page in pages:
        audit_page(page)
    if failures:
        print("BUDGET GATE FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print(f"BUDGET GATE PASSED ({len(pages)} pages within budgets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
