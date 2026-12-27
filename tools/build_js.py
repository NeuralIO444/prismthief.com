#!/usr/bin/env python3
"""Build script.js from its modules.

script.js is a bundle: its six behaviours live as separate modules in
js/ (sequence, viewer, new-wall line, right-click protection, random
frame, FORTHCOMING strip), each a self-contained IIFE in the site's
classic-script style. This tool concatenates them in order into the
script.js the pages load — the pages, the service worker, and the
manifest never change. Edit a module, run this, commit both.

    python tools/build_js.py

check_site.py fails if the bundle on disk is not exactly the modules
concatenated, so the two can never drift apart silently.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER = ["sequence.js", "viewer.js", "newwall.js", "protect.js",
         "random.js", "strip.js"]


def bundle(root=ROOT):
    parts = []
    for name in ORDER:
        with open(os.path.join(root, "js", name), encoding="utf-8") as fh:
            parts.append(fh.read())
    return "".join(parts)


def main():
    out = os.path.join(ROOT, "script.js")
    built = bundle()
    current = open(out, encoding="utf-8").read() if os.path.exists(out) else ""
    if built == current:
        print("script.js already matches the js/ modules")
    else:
        open(out, "w", encoding="utf-8").write(built)
        print(f"script.js rebuilt from {len(ORDER)} modules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
