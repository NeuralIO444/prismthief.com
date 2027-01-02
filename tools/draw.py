#!/usr/bin/env python3
"""Prism Thief rotating draw (issue #36).

The Work wall on index.html is a monthly random draw from the Tumblr
archive. This tool performs one rotation:

  - fetches the blog's public RSS feed (no API key; plain page fetches
    hit a bot challenge, the feed does not)
  - collects the unique photos in the feed, preferring each photo's
    s1280x1920 srcset variant
  - shuffles and picks DRAW_COUNT frames, avoiding the previous draw's
    frames whenever the pool is big enough to allow it
  - downloads the picks into draw/ and gives them the gallery pipeline's
    treatment (JPG + WebP + AVIF at the pipeline's quality settings,
    resized to at most MAXW px wide — tiles never display wider)
  - records the draw in draw.json (the previous-draw memory lives there)
  - records the batch in the SQLite ledger (tools/draw_ledger.sqlite,
    issue #52) and excludes every photo the ledger already holds, so
    no photo repeats across months while the pool allows it
  - emits lightbox data attributes on each figure (issue #52), parsed
    from the frame's own caption text, so script.js can open the
    in-site viewer instead of sending visitors to Tumblr
  - gives each frame alt text derived from its source post's own
    caption/title (issue #44); a post with neither keeps the generic
    fallback line for that frame only
  - archives the outgoing month into the Previous Walls archive
    (tools/walls.py) before the new wall overwrites anything, when
    the month has actually turned
  - regenerates the block between the DRAW markers in index.html
  - budget-proofs the wall (issue #38): measures the frames' served
    weight the way tools/check_budgets.py counts it and steps frames
    down — quality first, then dimensions — until the finished
    homepage sits at or under 85% of its total image budget, logging
    every adjustment, so a heavy month can never trip the budget gate
  - restamps sw.js and rehashes site-manifest.json, like every build

The drawn photos are a rotating showcase, not products: they never enter
gallery.json, the per-photo pages, or the prints machinery. A tile links
to its Tumblr post when the feed provided the post URL.

Monthly rotation (run from the repo root):

    python3 tools/draw.py

then stage draw/, draw.json, index.html, sw.js and site-manifest.json,
commit, and push. Runs locally; needs network access to the feed and to
Tumblr's media CDN.
"""
import datetime
import html
import io
import json
import os
import random
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")
DRAW_DIR = os.path.join(ROOT, "draw")
DRAW_DATA = os.path.join(ROOT, "draw.json")
FEED_URL = "https://prismthief.tumblr.com/rss"
DRAW_COUNT = 32
MAXW = 640
# Budget-proofing (issue #38). tools/check_budgets.py gives index.html
# a total image budget of 2,200,000 bytes (its TOTAL_BUDGETS entry);
# the draw keeps the finished homepage at or under 85% of that, so a
# heavy month steps down instead of tripping the gate. The checker
# counts a <picture> at its first supported variant (AVIF), so the
# frames are measured — and stepped — on their AVIF weight.
INDEX_TOTAL_BUDGET = 2_200_000
BUDGET_TARGET = 0.85
# (jpg, webp, avif) quality rungs, then width rungs once quality
# bottoms out. The first rung is the pipeline's standing treatment.
QUALITY_RUNGS = [(85, 82, 70), (78, 75, 62), (70, 68, 55),
                 (62, 60, 48), (55, 53, 42)]
WIDTH_RUNGS = [640, 576, 512, 448, 384]
UA = {"User-Agent": "Mozilla/5.0 (prismthief draw tool; +https://prismthief.com)"}
FALLBACK_ALT = "Prism Thief photograph from the Tumblr archive"
ALT_LIMIT = 150


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def parse_srcset(srcset):
    """[(url, width)] from a srcset attribute value."""
    out = []
    for part in srcset.split(","):
        bits = part.strip().split()
        if not bits:
            continue
        width = 0
        if len(bits) > 1 and bits[1].endswith("w"):
            try:
                width = int(bits[1][:-1])
            except ValueError:
                width = 0
        out.append((bits[0], width))
    return out


def photo_key(url):
    """Identity of one Tumblr photo across its size variants: the media
    hash + post/photo segment of the CDN path."""
    parts = url.split("/")
    if len(parts) >= 7:
        return parts[3] + "/" + parts[4]
    return url


def file_stem(url):
    parts = url.split("/")
    return parts[4] if len(parts) >= 7 else re.sub(r"[^a-z0-9-]+", "-", url.lower())


def clean_alt_text(text, limit=ALT_LIMIT):
    """Plain-text alt candidate from a caption or title: URLs removed,
    whitespace collapsed, trimmed at a word boundary past the limit."""
    text = html.unescape(text or "")
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:-")
        text = (cut or text[:limit]).strip()
    return text


MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
POS_SUFFIX = re.compile(r"\s*\(photo (\d+) of (\d+)\)\s*$")
SLASH_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
LONG_DATE = re.compile(r"\b(\d{2})(\d{2})(\d{4})\b")
SHORT_DATE = re.compile(r"\b(\d{2})(\d{2})(\d{2})\b")


def _date_label(month, day, year):
    if 1 <= month <= 12 and 1 <= day <= 31 and 1990 <= year <= 2100:
        return f"{MONTH_NAMES[month - 1]} {day}, {year}"
    return ""


def caption_parts(alt):
    """Split a frame's alt/caption text into (name, date, pos) for the
    lightbox (issue #52). Everything comes from the caption itself:
    the "(photo N of M)" suffix the draw adds for photosets, and a date
    written in the caption as M/D/YYYY, MMDDYYYY or MMDDYY. A caption
    with no readable date yields an empty date — nothing is inferred
    from anywhere else. The name is what remains once the date and the
    suffix are removed, with dangling separators cleaned up."""
    pos = ""
    m = POS_SUFFIX.search(alt or "")
    if m:
        pos = f"Photo {m.group(1)} of {m.group(2)}"
        alt = alt[: m.start()]
    date = ""
    for rx, short_year in ((SLASH_DATE, False), (LONG_DATE, False), (SHORT_DATE, True)):
        dm = rx.search(alt)
        if not dm:
            continue
        month, day, year = (int(g) for g in dm.groups())
        if short_year:
            year += 2000
        label = _date_label(month, day, year)
        if label:
            date = label
            alt = alt[: dm.start()] + " " + alt[dm.end():]
            break
    name = re.sub(r"\s+", " ", alt).strip()
    name = re.sub(r"-\s*-", "-", name)
    name = re.sub(r"\s+", " ", name).strip(" -.").strip()
    if not name:
        name = re.sub(r"\s+", " ", (alt or "")).strip()
    return name, date, pos


def feed_pool():
    """Unique photos from the RSS feed: {key: {url, post, alt}}.
    The s1280x1920 variant wins; otherwise the widest srcset entry.

    Alt text (issue #44): the feed's <img> tags carry no alt of their
    own, so a photo's alt derives from its post — the caption text (the
    description with markup stripped), else the post title. Photos
    sharing one post (a photoset) get a "(photo N of M)" suffix so no
    two frames from the same post share an alt. A post with neither
    caption nor title leaves the alt empty; main() then falls back to
    FALLBACK_ALT for that frame only."""
    raw = fetch(FEED_URL)
    root = ET.fromstring(raw)
    pool = {}
    items = list(root.iter("item"))
    total_imgs = 0
    for item in items:
        post = (item.findtext("link") or "").strip()
        desc = item.findtext("description") or ""
        caption = clean_alt_text(re.sub(r"<[^>]+>", " ", desc))
        title = clean_alt_text(item.findtext("title") or "")
        found = []
        img_tags = re.findall(r"<img\b[^>]*>", desc)
        total_imgs += len(img_tags)
        for tag in img_tags:
            chosen = ""
            sm = re.search(r'srcset="([^"]+)"', tag)
            if sm:
                candidates = parse_srcset(html.unescape(sm.group(1)))
                if candidates:
                    chosen = next(
                        (u for u, _w in candidates if "/s1280x1920/" in u),
                        max(candidates, key=lambda c: c[1])[0],
                    )
            if not chosen:
                src_m = re.search(r'src="([^"]+)"', tag)
                if src_m:
                    chosen = html.unescape(src_m.group(1)).strip()
            if not chosen or not chosen.startswith(("http://", "https://")):
                continue
            am = re.search(r'alt="([^"]*)"', tag)
            own = clean_alt_text(am.group(1)) if am else ""
            found.append((photo_key(chosen), chosen, own))
        if not found:
            for elem in item.iter():
                tag_name = elem.tag.rsplit("}", 1)[-1]
                if tag_name in ("content", "enclosure"):
                    url = (elem.attrib.get("url") or "").strip()
                    mime = (elem.attrib.get("type") or "").lower()
                    if url.startswith(("http://", "https://")) and (
                        mime.startswith("image/") or re.search(r"\.(jpe?g|png|webp)$", url, re.I)
                    ):
                        found.append((photo_key(url), url, ""))
        total = len(found)
        for i, (key, chosen, own) in enumerate(found, 1):
            if key in pool:
                continue
            alt = own or caption or title
            if alt and not own and total > 1:
                suffix = f" (photo {i} of {total})"
                alt = clean_alt_text(alt, ALT_LIMIT - len(suffix)) + suffix
            pool[key] = {"url": chosen, "post": post, "alt": alt}
    if not pool:
        print(
            f"DEBUG feed_pool: status ok, {len(raw)} bytes, "
            f"{len(items)} RSS items, {total_imgs} <img> tags, 0 usable photos",
            file=sys.stderr,
        )
    return pool


def previous_keys():
    if not os.path.exists(DRAW_DATA):
        return set()
    try:
        data = json.load(open(DRAW_DATA))
    except Exception:
        return set()
    return {f["key"] for f in data.get("frames", []) if f.get("key")}


def pick(pool, count, prev, rng):
    keys = list(pool)
    rng.shuffle(keys)
    fresh = [k for k in keys if k not in prev]
    stale = [k for k in keys if k in prev]
    chosen = fresh[:count]
    if len(chosen) < count:
        chosen += stale[: count - len(chosen)]
    return chosen, len([k for k in chosen if k in prev])


def process(url):
    """Download one photo and give it the pipeline treatment.
    Returns (image, ) resized to at most MAXW wide."""
    img = Image.open(io.BytesIO(fetch(url))).convert("RGB")
    if img.width > MAXW:
        img = img.resize(
            (MAXW, round(img.height * MAXW / img.width)), Image.LANCZOS
        )
    return img


def _served_weight(page_path, skip_prefix):
    """Image weight of one page counted the way tools/check_budgets.py
    counts it: a <picture> at its first supported variant in the
    fallback order (AVIF, then WebP, then the <img> JPG), a bare <img>
    at its own file. References under skip_prefix are left out."""
    from html.parser import HTMLParser

    class Audit(HTMLParser):
        def __init__(self):
            super().__init__()
            self.pictures = []
            self.imgs = []
            self._pic = None

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "picture":
                self._pic = {"sources": [], "img": None}
            elif tag == "source" and self._pic is not None:
                if a.get("srcset"):
                    self._pic["sources"].append(a["srcset"].strip())
            elif tag == "img":
                if self._pic is not None:
                    self._pic["img"] = a
                else:
                    self.imgs.append(a)

        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs)

        def handle_endtag(self, tag):
            if tag == "picture" and self._pic is not None:
                self.pictures.append(self._pic)
                self._pic = None

    def size_of(ref):
        target = ref.split("#")[0].split("?")[0]
        if not target or target.startswith(("http://", "https://", "data:")):
            return 0
        if target.startswith(skip_prefix):
            return 0
        path = os.path.normpath(os.path.join(ROOT, target))
        return os.path.getsize(path) if os.path.exists(path) else 0

    audit = Audit()
    audit.feed(open(page_path, encoding="utf-8").read())
    total = 0
    for pic in audit.pictures:
        chosen = ""
        for ext in (".avif", ".webp"):
            for src in pic["sources"]:
                if src.split("?")[0].endswith(ext):
                    chosen = src
                    break
            if chosen:
                break
        if not chosen and pic["img"]:
            chosen = pic["img"].get("src", "")
        total += size_of(chosen)
    for img in audit.imgs:
        total += size_of(img.get("src", ""))
    return total


def _save_frame(img, stem, rung):
    """Write one frame's three formats at a quality rung."""
    jpg_q, webp_q, avif_q = rung
    img.save(os.path.join(DRAW_DIR, stem + ".jpg"), quality=jpg_q)
    img.save(os.path.join(DRAW_DIR, stem + ".webp"), "WEBP", quality=webp_q)
    img.save(os.path.join(DRAW_DIR, stem + ".avif"), "AVIF", quality=avif_q)


def _frame_avif_bytes(stem):
    return os.path.getsize(os.path.join(DRAW_DIR, stem + ".avif"))


def enforce_draw_budget(frames, allowance, log=print):
    """Step frames down until their combined AVIF weight fits the
    allowance (issue #38). Largest frame first; quality rungs before
    width rungs. Each frame dict carries its working image under
    "_img" and its final dimensions are written back to w/h. Every
    adjustment is logged. Returns the final combined AVIF weight."""
    state = {f["file"]: {"q": 0, "w": 0} for f in frames}
    total = sum(_frame_avif_bytes(f["file"]) for f in frames)
    log(f"Draw budget: frames {total // 1024} KB of "
        f"{allowance // 1024} KB allowance")
    while total > allowance:
        candidates = []
        for f in frames:
            st = state[f["file"]]
            if st["q"] < len(QUALITY_RUNGS) - 1 or st["w"] < len(WIDTH_RUNGS) - 1:
                candidates.append((_frame_avif_bytes(f["file"]), f["file"]))
        if not candidates:
            log("Draw budget: WARNING — every frame is at the last rung "
                f"and the wall is still {total // 1024} KB; the budget "
                "gate will fail loudly, as designed")
            break
        _size, stem = max(candidates)
        frame = next(f for f in frames if f["file"] == stem)
        st = state[stem]
        before = _frame_avif_bytes(stem)
        img = frame["_img"]
        if st["q"] < len(QUALITY_RUNGS) - 1:
            st["q"] += 1
            move = f"quality rung {st['q']} {QUALITY_RUNGS[st['q']]}"
        else:
            st["w"] += 1
            width = WIDTH_RUNGS[st["w"]]
            img = img.resize(
                (width, round(img.height * width / img.width)),
                Image.LANCZOS,
            )
            frame["_img"] = img
            frame["w"], frame["h"] = img.size
            move = f"width {width}px"
        _save_frame(img, stem, QUALITY_RUNGS[st["q"]])
        after = _frame_avif_bytes(stem)
        total += after - before
        log(f"Draw budget: {stem} stepped down ({move}): "
            f"AVIF {before // 1024} KB -> {after // 1024} KB")
    return total


_bw_cache = {}


def _is_bw(stem, base):
    """True when the frame's JPG is (near-)monochrome. The draw wall's
    hover flash uses the print flash for B&W frames and an exposure
    flash for color frames (Matt, 2026-12-26)."""
    cache_key = (base, stem)
    if cache_key in _bw_cache:
        return _bw_cache[cache_key]
    result = False
    try:
        from PIL import Image as _Image
        path = os.path.join(ROOT, base, stem + ".jpg")
        im = _Image.open(path).convert("RGB").resize((48, 48))
        px = list(im.getdata())
        sat = sum(max(p) - min(p) for p in px) / len(px)
        result = sat < 14
    except Exception:
        result = False
    _bw_cache[cache_key] = result
    return result


def figure_html(frame, base="draw"):
    stem = frame["file"]
    alt = html.escape(frame["alt"], quote=True)
    pic = (
        f'<picture><source srcset="{base}/{stem}.avif" type="image/avif">'
        f'<source srcset="{base}/{stem}.webp" type="image/webp">'
        f'<img src="{base}/{stem}.jpg" width="{frame["w"]}" height="{frame["h"]}" '
        f'loading="lazy" alt="{alt}"></picture>'
    )
    # Lightbox data (issue #52): script.js reads these attributes to open
    # the in-site viewer instead of following the post link. Name, date
    # and position all parse out of the frame's own caption text.
    name, date, pos = caption_parts(frame["alt"])
    attrs = (
        f' data-key="{html.escape(frame["key"], quote=True)}"'
        f' data-file="{html.escape(stem, quote=True)}"'
        f' data-name="{html.escape(name, quote=True)}"'
    )
    if date:
        attrs += f' data-date="{html.escape(date, quote=True)}"'
    if pos:
        attrs += f' data-pos="{html.escape(pos, quote=True)}"'
    if frame.get("post"):
        attrs += (
            f' data-link="{html.escape(frame["post"], quote=True)}"'
            f' data-link-label="View on Tumblr"'
        )
    label = html.escape(name, quote=True)
    if frame.get("post"):
        pic = (
            f'<a href="{html.escape(frame["post"], quote=True)}" '
            f'target="_blank" rel="noopener" '
            f'aria-label="View {label} full screen">{pic}</a>'
        )
    else:
        pic = (
            f'<button type="button" class="frame-trigger" '
            f'aria-label="View {label} full screen">{pic}</button>'
        )
    cls = ' class="is-bw"' if _is_bw(stem, base) else ''
    return f'      <figure{cls}{attrs}>{pic}</figure>'


def regenerate_index(frames, month_label, next_swap_label, month_key):
    figures = "\n".join(figure_html(f) for f in frames)
    month_name = month_label.rsplit(" ", 1)[0]
    # Viewer batch (issue #53): the draw month rides on the header as a
    # data attribute so script.js can tell a returning visitor the wall
    # turned over; the new-wall line under the header stays hidden
    # unless that rule fires for the visitor.
    block = (
        "<!-- DRAW:START -->\n"
        f'    <div class="draw-line" data-draw-month="{month_key}">\n'
        "      <h1>Work — a rotating draw from the Tumblr archive</h1>\n"
        f'      <p class="draw-meta">{month_label} draw · {len(frames)} frames · '
        f"Next swap {next_swap_label}</p>\n"
        '      <button type="button" class="random-btn" id="random-frame">Random frame</button>\n'
        "    </div>\n"
        f'    <p class="draw-new" hidden>New wall for {month_name}</p>\n'
        '    <p class="draw-walls"><a href="walls.html">Previous walls</a></p>\n'
        '    <div class="draw-grid" data-tilt>\n'
        + figures
        + "\n    </div>\n"
        "    <!-- DRAW:END -->"
    )
    page = open(INDEX).read()
    page, n = re.subn(
        r"<!-- DRAW:START -->.*?<!-- DRAW:END -->",
        lambda _m: block,
        page,
        flags=re.S,
    )
    if n != 1:
        print("ERROR: DRAW markers not found in index.html", file=sys.stderr)
        return False
    open(INDEX, "w").write(page)
    return True


def main(argv):
    count = DRAW_COUNT
    seed = None
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--count" and args:
            count = int(args.pop(0))
        elif a == "--seed" and args:
            seed = int(args.pop(0))
        else:
            print(f"unknown argument: {a}", file=sys.stderr)
            return 2
    rng = random.Random(seed) if seed is not None else random.Random()

    pool = feed_pool()
    if not pool:
        print("ERROR: no photos found in the RSS feed", file=sys.stderr)
        return 1
    # Exclusion set (issue #52): every photo the draw has ever shown,
    # per the SQLite ledger, plus the previous draw from draw.json (the
    # ledger is seeded from it, but the union keeps a missing or fresh
    # ledger from ever repeating last month). pick() still backfills
    # from the excluded set when the fresh pool runs short.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import draw_ledger

    ledger = draw_ledger.connect()
    prev = previous_keys() | draw_ledger.shown_keys(ledger)
    chosen, repeats = pick(pool, count, prev, rng)
    if len(chosen) < count:
        print(f"WARNING: pool has only {len(pool)} photos; drawing all of them")

    today = datetime.date.today()
    month_label = today.strftime("%B %Y")
    if today.month == 12:
        nxt = datetime.date(today.year + 1, 1, 1)
    else:
        nxt = datetime.date(today.year, today.month + 1, 1)
    next_swap_label = nxt.strftime("%b ") + "1"
    month_key = today.strftime("%Y-%m")

    # Previous Walls: archive the outgoing month before anything
    # overwrites draw/ or draw.json — but only when the month actually
    # turns; a same-month rerun has nothing outgoing.
    if os.path.exists(DRAW_DATA):
        with open(DRAW_DATA) as fh:
            outgoing = json.load(fh)
        if outgoing.get("month") and outgoing["month"] != month_label:
            import walls

            key = walls.archive_wall(ROOT, outgoing, figure_html)
            print(f"Previous Walls: archived {outgoing['month']} "
                  f"as wall-{key}.html")

    os.makedirs(DRAW_DIR, exist_ok=True)
    frames = []
    used_stems = set()
    for key in chosen:
        entry = pool[key]
        stem = file_stem(entry["url"])
        base, n = stem, 2
        while stem in used_stems:
            stem = f"{base}-{n}"
            n += 1
        used_stems.add(stem)
        img = process(entry["url"])
        _save_frame(img, stem, QUALITY_RUNGS[0])
        frames.append(
            {
                "key": key,
                "file": stem,
                "post": entry["post"],
                "source": entry["url"],
                "alt": entry["alt"] or FALLBACK_ALT,
                "w": img.width,
                "h": img.height,
                "_img": img,
            }
        )

    # Remove last draw's files that did not make this draw.
    for f in os.listdir(DRAW_DIR):
        stem, ext = os.path.splitext(f)
        if ext.lower() in (".jpg", ".webp", ".avif") and stem not in used_stems:
            os.remove(os.path.join(DRAW_DIR, f))

    # Budget-proof the wall (issue #38): the homepage allowance is the
    # target share of its total image budget minus everything on the
    # page that is not the draw, measured the way the budget checker
    # counts it. December-class months fit untouched; a heavier month
    # steps down here instead of failing the gate after the fact.
    non_draw = _served_weight(INDEX, "draw/")
    allowance = int(INDEX_TOTAL_BUDGET * BUDGET_TARGET) - non_draw
    enforce_draw_budget(frames, allowance)
    for f in frames:
        f.pop("_img", None)

    data = {
        "month": month_label,
        "generated": today.isoformat(),
        "next_swap": next_swap_label,
        "count": len(frames),
        "frames": frames,
    }
    with open(DRAW_DATA, "w") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")

    draw_ledger.record_shown(ledger, frames, month_label)

    if not regenerate_index(frames, month_label, next_swap_label, month_key):
        return 1

    # Same closing steps as the gallery build: refresh the site feed
    # (the new wall is its newest item), restamp the service worker
    # and rehash the defacement manifest so no gate false-alarms.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_gallery
    import feed as feed_module
    import make_manifest

    feed_module.write_feed()
    build_gallery.bump_sw_version()
    manifest = make_manifest.write_manifest()
    print(
        f"Draw rotated: pool {len(pool)} photos, picked {len(frames)} "
        f"({repeats} repeats from the previous draw); "
        f"manifest rehashed ({len(manifest['files'])} files)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
