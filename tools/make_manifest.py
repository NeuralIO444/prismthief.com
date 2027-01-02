#!/usr/bin/env python3
"""Site manifest for the defacement watch (issue #26).

Computes a SHA-256 for every file the built site serves — pages, styles,
scripts, data files, images, downloads — and writes them to
site-manifest.json at the repo root. tools/build_gallery.py regenerates
the manifest at the end of every build, so a normal photo drop never
false-alarms; tools/check_site.py fails if the manifest drifts from the
tree, so a hand edit to a page must regenerate it too:

    python tools/make_manifest.py

tools/check_live.py compares the live site against this manifest.
Regenerating the manifest also restamps the sw.js VERSION from the
manifest hashes (see sw_version below, issue #37), so every path that
rehashes — builders and hand edits alike — retires the worker cache.
The manifest never lists itself. photos/ (the source drops) is excluded
on purpose: a source change that matters changes its published
derivatives under images/, and those are hashed.
"""
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "site-manifest.json")

ROOT_FILES = (
    "styles.css", "script.js", "contact.js", "avatar.js", "go.js", "tilt.js",
    "count.js", "sw.js", "gallery.json", "draw.json", "feed.xml",
    "sitemap.xml", "robots.txt", "llms.txt", "manifest.webmanifest",
    "prismthief-icon-blink.gif", "prismthief-press-kit.pdf",
    "prismthief-press-images.zip", "selected-feed.json", "calls-feed.json",
)
RECURSIVE_DIRS = ("images", "downloads", "draw", "go")
EXTRA_FILES = (os.path.join(".well-known", "security.txt"),)


def manifest_paths(root=ROOT):
    """Repo-relative paths (forward slashes) of every manifested file."""
    paths = []
    for name in sorted(os.listdir(root)):
        if name.endswith(".html") and os.path.isfile(os.path.join(root, name)):
            paths.append(name)
    paths += [n for n in ROOT_FILES if os.path.isfile(os.path.join(root, n))]
    photo_dir = os.path.join(root, "photo")
    if os.path.isdir(photo_dir):
        paths += [
            f"photo/{f}" for f in sorted(os.listdir(photo_dir))
            if f.endswith(".html")
        ]
    for sub in RECURSIVE_DIRS:
        base = os.path.join(root, sub)
        if not os.path.isdir(base):
            continue
        for dirpath, _dirnames, filenames in os.walk(base):
            for f in sorted(filenames):
                full = os.path.join(dirpath, f)
                paths.append(os.path.relpath(full, root).replace(os.sep, "/"))
    paths += [
        p.replace(os.sep, "/") for p in EXTRA_FILES
        if os.path.isfile(os.path.join(root, p))
    ]
    return sorted(set(paths))


def compute_manifest(root=ROOT):
    files = {}
    for rel in manifest_paths(root):
        with open(os.path.join(root, rel), "rb") as fh:
            files[rel] = hashlib.sha256(fh.read()).hexdigest()
    return {"version": 1, "files": files}


def sw_version(files):
    """Service-worker VERSION stamp for a manifest file map (issue #37).

    The stamp derives from the content hashes of everything the worker
    can serve, so an edit to ANY served file — CSS, JS, a hand-written
    page, a photo page, an image — retires the old cache. sw.js itself
    is the one exclusion: its content carries the stamp. Deterministic:
    the same tree always yields the same stamp, whoever computes it —
    a gallery rebuild, a draw rotation and a bare manifest regeneration
    all stamp identically."""
    h = hashlib.sha256()
    for rel in sorted(files):
        if rel == "sw.js":
            continue
        h.update(rel.encode())
        h.update(b"\0")
        h.update(files[rel].encode())
        h.update(b"\n")
    return "prismthief-" + h.hexdigest()[:10]


def stamp_sw_version(root=ROOT, files=None):
    """Rewrite sw.js's VERSION line to sw_version(files); returns the
    version. Runs on every manifest regeneration, so a hand edit that
    bypassed the builders still restamps (issue #37)."""
    if files is None:
        files = compute_manifest(root)["files"]
    version = sw_version(files)
    sw_path = os.path.join(root, "sw.js")
    with open(sw_path, encoding="utf-8") as fh:
        src = fh.read()
    new, n = re.subn(
        r"const VERSION = '[^']*';",
        f"const VERSION = '{version}';",
        src,
        count=1,
    )
    if n == 1 and new != src:
        with open(sw_path, "w", encoding="utf-8") as fh:
            fh.write(new)
    return version


def write_manifest(root=ROOT):
    data = compute_manifest(root)
    stamp_sw_version(root, data["files"])
    # The stamp may have rewritten sw.js; rehash it so the manifest
    # describes the tree as it now stands.
    with open(os.path.join(root, "sw.js"), "rb") as fh:
        data["files"]["sw.js"] = hashlib.sha256(fh.read()).hexdigest()
    with open(os.path.join(root, "site-manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return data


def main():
    data = write_manifest()
    print(f"site-manifest.json: {len(data['files'])} files hashed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
