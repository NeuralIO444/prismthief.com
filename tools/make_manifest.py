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
The manifest never lists itself. photos/ (the source drops) is excluded
on purpose: a source change that matters changes its published
derivatives under images/, and those are hashed.
"""
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "site-manifest.json")

ROOT_FILES = (
    "styles.css", "script.js", "contact.js", "sw.js", "gallery.json",
    "draw.json", "feed.xml", "sitemap.xml", "robots.txt", "llms.txt",
    "manifest.webmanifest",
)
RECURSIVE_DIRS = ("images", "downloads", "draw")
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


def write_manifest(root=ROOT):
    data = compute_manifest(root)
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
