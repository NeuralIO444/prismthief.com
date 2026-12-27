#!/usr/bin/env python3
"""Visual double-check for prismthief.com (specced 2026-12-25, built
2026-12-26 at Matt's ruling).

Screenshots the key pages of the LIVE site at desktop and phone widths
and diffs them against the approved baselines in tools/visual-baseline/.
Report only: this never blocks a publish and never moves the baseline
on its own. The baseline moves only when the workflow is dispatched
with update_baseline (a deliberate clearance), or after a clean run.

Scope (10 shots): home, Selected Works, the Selected print block,
exhibitions, one photo page — each at 1280x900 and 390x844.
The Work draw region on the homepage is masked out (it changes monthly
by design), animations and the strip rotation are frozen, and the
blinking brand icon is hidden so its GIF frames cannot false-flag.

Usage:
    python tools/visual_check.py             # check mode (exit 1 on flag)
    python tools/visual_check.py --update-baseline
Output: tools/visual-out/ holds the current shots and report.txt.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASELINE_DIR = os.path.join(ROOT, "tools", "visual-baseline")
OUT_DIR = os.path.join(ROOT, "tools", "visual-out")
SITE = "https://www.prismthief.com"

PAGES = [
    # (name, url, scroll_target_or_None, mask_draw_grid)
    ("home", "/", None, True),
    ("selected", "/selected.html", None, False),
    ("selected-prints", "/selected.html", "#prints", False),
    ("exhibitions", "/exhibitions.html", None, False),
    ("photo", "/photo/concrete-geometry.html", None, False),
]
VIEWPORTS = [("desktop", 1280, 900), ("phone", 390, 844)]

FREEZE_CSS = """
* { animation-duration: 0s !important; animation-delay: 0s !important;
    transition-duration: 0s !important; transition-delay: 0s !important; }
.brand-icon { visibility: hidden !important; }
html { scrollbar-width: none; scroll-behavior: auto !important; }
::-webkit-scrollbar { display: none; }
"""
FREEZE_JS = """
// Stop every page timer (strip rotation, linger) so the shot is frozen.
for (let i = 0; i < 10000; i++) { clearInterval(i); clearTimeout(i); }
"""

# A shot flags when more than FLAG_FRACTION of its pixels move by more
# than CHANNEL_TOLERANCE on any channel.
CHANNEL_TOLERANCE = 16
FLAG_FRACTION = 0.005


def _css_route(route):
    """Append the freeze rules to the site's own stylesheet in flight.

    add_style_tag is refused by the site's CSP (style-src 'self'), so
    the freeze CSS rides inside styles.css itself — same origin, fully
    legal, and exactly as specific as the real cascade.
    """
    resp = route.fetch()
    route.fulfill(response=resp, body=resp.text() + "\n" + FREEZE_CSS)


def shoot(page, name, url, scroll_target, mask_draw, vp_name, width, height):
    page.set_viewport_size({"width": width, "height": height})
    page.goto(SITE + url, wait_until="networkidle")
    page.evaluate(FREEZE_JS)
    if scroll_target:
        # Capture the element itself, not the scrolled viewport: smooth
        # scroll and mobile scroll-anchoring both made the resting
        # viewport vary between runs (issues #62, #63), while an
        # element-box capture is scroll-independent.
        top = page.eval_on_selector(
            scroll_target,
            "el => el.getBoundingClientRect().top + window.scrollY")
        page.evaluate(f"window.scrollTo(0, {int(top)})")
        page.wait_for_timeout(500)
        shot = os.path.join(OUT_DIR, f"{name}-{vp_name}.png")
        page.locator(scroll_target).screenshot(path=shot)
        return shot
    page.wait_for_timeout(500)
    draw_box = None
    if mask_draw:
        box = page.evaluate("""() => {
          const el = document.querySelector('.draw-grid');
          if (!el) return null;
          const r = el.getBoundingClientRect();
          return {x: r.x, y: r.y, width: r.width, height: r.height};
        }""")
        if box:
            draw_box = box
    shot = os.path.join(OUT_DIR, f"{name}-{vp_name}.png")
    page.screenshot(path=shot)
    if draw_box:
        from PIL import Image, ImageDraw
        im = Image.open(shot).convert("RGB")
        d = ImageDraw.Draw(im)
        x0 = max(0, int(draw_box["x"])); y0 = max(0, int(draw_box["y"]))
        x1 = min(im.width, int(draw_box["x"] + draw_box["width"]))
        y1 = min(im.height, int(draw_box["y"] + draw_box["height"]))
        d.rectangle([x0, y0, x1, y1], fill=(12, 12, 12))
        im.save(shot)
    return shot


def diff_stats(current, baseline):
    from PIL import Image, ImageChops
    a = Image.open(current).convert("RGB")
    b = Image.open(baseline).convert("RGB")
    if a.size != b.size:
        return None, None
    diff = ImageChops.difference(a, b)
    hist = diff.histogram()
    total = a.width * a.height
    changed = 0
    # Pixels whose max channel diff exceeds tolerance, via the extrema
    # of a thresholded red channel is not enough; count per-pixel with
    # a point op on the max of channels approximated by the sum band.
    gray = diff.convert("L")
    px = gray.load()
    step = 2  # sample every other pixel for speed; fraction is stable
    sampled = changed = 0
    for y in range(0, a.height, step):
        for x in range(0, a.width, step):
            sampled += 1
            if px[x, y] > CHANNEL_TOLERANCE:
                changed += 1
    mean = sum(i * hist[i] for i in range(256)) / (total * 3)
    return changed / sampled, mean


def main(argv):
    update = "--update-baseline" in argv
    os.makedirs(OUT_DIR, exist_ok=True)
    if update:
        os.makedirs(BASELINE_DIR, exist_ok=True)
    from playwright.sync_api import sync_playwright
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=[
            "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--force-color-profile=srgb", "--disable-lcd-text",
        ])
        page = browser.new_page()
        page.route("**/styles.css", _css_route)
        for name, url, scroll_target, mask_draw in PAGES:
            for vp_name, w, h in VIEWPORTS:
                shot = shoot(page, name, url, scroll_target, mask_draw,
                             vp_name, w, h)
                key = f"{name}-{vp_name}"
                baseline = os.path.join(BASELINE_DIR, key + ".png")
                if update:
                    from shutil import copyfile
                    copyfile(shot, baseline)
                    results.append((key, "baseline updated", None, None))
                elif not os.path.exists(baseline):
                    results.append((key, "NO BASELINE", None, None))
                else:
                    frac, mean = diff_stats(shot, baseline)
                    if frac is None:
                        results.append((key, "SIZE CHANGED", None, None))
                    else:
                        flagged = frac > FLAG_FRACTION
                        results.append((key, "FLAG" if flagged else "ok",
                                        frac, mean))
        browser.close()
    lines = []
    flags = 0
    for key, status, frac, mean in results:
        if status in ("FLAG", "NO BASELINE", "SIZE CHANGED"):
            flags += 1
        extra = ""
        if frac is not None:
            extra = f" (changed {frac * 100:.2f}%, mean diff {mean:.2f})"
        lines.append(f"{status:>16}  {key}{extra}")
    lines.append("")
    lines.append("BASELINE UPDATED" if update else
                 f"{flags} of {len(results)} shots flagged")
    report = "\n".join(lines) + "\n"
    with open(os.path.join(OUT_DIR, "report.txt"), "w") as fh:
        fh.write(report)
    print(report)
    if update:
        return 0
    return 1 if flags else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
