#!/usr/bin/env python3
"""Site snapshot (issue #27): archive the built site outside GitHub.

Writes a dated zip of the whole site tree (pages, images, gallery.json,
downloads, the photo sources, and the tools needed to rebuild) to
~/workspace/prismthief-site-snapshots/, so a GitHub account lockout
cannot take the site with it. Excludes .git, the untracked
domain-recovery/ folder, and Python bytecode caches.

    python tools/snapshot_site.py [--out DIR]

The zip carries a SNAPSHOT-INFO.txt with the date, the repo head it was
taken from, and the file count. Restore procedure: SNAPSHOTS.md.
Safe to run on any schedule — each run adds one archive, never
overwrites.
"""
import argparse
import datetime
import os
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT = os.path.expanduser("~/workspace/prismthief-site-snapshots")
EXCLUDE_DIRS = {".git", "domain-recovery", "__pycache__"}


def iter_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS)
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            yield os.path.relpath(full, root).replace(os.sep, "/"), full


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    try:
        head = subprocess.run(
            ["git", "-C", ROOT, "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip() or "unknown"
    except Exception:
        head = "unknown"

    files = list(iter_files(ROOT))
    archive = os.path.join(args.out, f"snapshot-{stamp}.zip")
    info = (
        f"Prism Thief site snapshot\n"
        f"taken: {datetime.datetime.now().isoformat(timespec='seconds')}\n"
        f"repo head: {head}\n"
        f"files: {len(files)}\n"
        f"restore: see SNAPSHOTS.md in this archive\n"
    )
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("SNAPSHOT-INFO.txt", info)
        for rel, full in files:
            zf.write(full, rel)
    size = os.path.getsize(archive)
    print(f"snapshot written: {archive} ({len(files)} files, {size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
