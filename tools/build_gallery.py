#!/usr/bin/env python3
"""Prism Thief gallery pipeline.

Drop JPGs into photos/ and this script rebuilds the site's curated gallery:
  - resizes each photo to at most 1600px wide
  - writes images/<slug>.jpg + images/<slug>.webp + images/<slug>.avif
    (pages offer AVIF first, then WebP, with JPG as the universal fallback)
  - pulls structured EXIF (camera, lens, aperture, shutter, ISO, and a film
    stock only when a tag actually names one) into gallery.json and renders
    it as a quiet caption under each frame
  - regenerates the gallery block in selected.html between the GALLERY markers
  - regenerates the per-photo JSON-LD block between the PHOTODATA markers
  - generates one canonical page per photo under photo/<slug>.html
  - rewrites sitemap.xml (with build dates) and feed.xml (new-photo RSS)
  - removes outputs for photos no longer in photos/

(index.html's rotating Tumblr draw is a separate tool: tools/draw.py.)

Titles live in gallery.json (repo root), keyed by slug, and survive rebuilds.
Each entry also records its source filename ("src"); a photo publishes under
the slug of its title, so giving a photo a real title renames its published
files (images/, photo page, sitemap, feed — all regenerated in the same run)
on the next build. Edit gallery.json to rename or reorder.
Runs locally and in GitHub Actions (.github/workflows/gallery.yml).
"""
import datetime
import email.utils
import hashlib
import html
import json
import os
import re
import sys
from xml.sax.saxutils import escape as xml_escape

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHOTOS = os.path.join(ROOT, "photos")
IMAGES = os.path.join(ROOT, "images")
PHOTO_PAGES = os.path.join(ROOT, "photo")
OG_DIR = os.path.join(IMAGES, "og")
DATA = os.path.join(ROOT, "gallery.json")
INDEX = os.path.join(ROOT, "index.html")
# The curated gallery lives on its own page since issue #36; index.html
# carries the rotating Tumblr draw instead.
GALLERY_PAGE = os.path.join(ROOT, "selected.html")
DRAW_DIR = os.path.join(ROOT, "draw")
DRAW_DATA = os.path.join(ROOT, "draw.json")
SITE = "https://www.prismthief.com"
PROTECTED = {"after-hours", "avatar"}  # hero + avatar are not gallery photos
MAXW = 1600
TODAY = datetime.date.today().isoformat()

# Canonical registry of the hand-written root pages: (filename, sitemap
# priority), in the order they appear in sw.js's CORE precache list.
# write_sitemap() and bump_sw_version() both derive from this list, so
# the sitemap and the service worker can never drift apart again — they
# did once: now.html and press.html shipped precached in CORE but
# missing from the sitemap. Adding a page = adding one line here;
# check_site.py verifies this list against the root *.html files on disk.
PAGES = [
    ("index.html", "1.0"),
    ("selected.html", "0.9"),
    ("presets.html", "0.7"),
    ("los-angeles.html", "0.8"),
    ("exhibitions.html", "0.7"),
    ("merch.html", "0.5"),
    ("about.html", "0.7"),
    ("now.html", "0.5"),
    ("press.html", "0.5"),
]
# Non-page files in the sw.js CORE precache list, after the pages.
CORE_ASSETS = ["styles.css", "script.js", "contact.js", "manifest.webmanifest"]


def slugify(name):
    base = os.path.splitext(os.path.basename(name))[0].lower()
    return re.sub(r"[^a-z0-9]+", "-", base).strip("-")


def title_from_slug(slug):
    return slug.replace("-", " ").title()


# Film stocks are surfaced only when a file's own description/comment tag
# names one — the pipeline never guesses a stock from exposure data.
_STOCK_RE = re.compile(
    r"Kodak\s+(?:Portra|Ektar|Gold|ColorPlus|UltraMax|Tri-X|T-Max|Ektachrome)"
    r"(?:\s*\d{2,4})?"
    r"|(?:Portra|Ektar)\s*\d{3}"
    r"|(?:Tri-X|T-Max)\s*\d{3}"
    r"|Fuji(?:film)?\s*(?:Superia|Velvia|Provia|Acros|Neopan)?(?:\s*\d{2,4})?"
    r"|Ilford\s+(?:HP5|Delta|FP4|Pan\s*F|XP2|SFX|Kentmere)"
    r"(?:\s*(?:PLUS\s*)?\d{2,4})?"
    r"|(?:HP5|Delta|FP4)(?:\s+PLUS)?\s*\d{2,4}"
    r"|CineStill\s*\d{3}[A-Z]?"
    r"|Fomapan\s*\d{2,3}|Kentmere\s*\d{3}|Lomography|Bergger|Adox",
    re.I,
)


def _clean_tag(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode("utf-8", "ignore")
    return re.sub(r"\s+", " ", str(value)).strip(" \x00")


def _stock_from_text(*texts):
    for text in texts:
        if text:
            m = _STOCK_RE.search(text)
            if m:
                return re.sub(r"\s+", " ", m.group(0)).strip()
    return ""


def exif_data(path):
    """Structured EXIF for one source photo — only facts the file itself
    carries. Returns {} when the photo has no usable EXIF."""
    data = {}
    try:
        img = Image.open(path)
        ex = img.getexif()
        if not ex:
            return data
        model = _clean_tag(ex.get(272))
        if model.upper().startswith("RICOH"):
            model = "Ricoh" + model[5:]
        if model:
            data["camera"] = model
        try:
            ifd = ex.get_ifd(0x8769)
        except Exception:
            ifd = {}
        lens = _clean_tag(ifd.get(0xA434))
        lens_make = _clean_tag(ifd.get(0xA433))
        if lens and lens.strip("-— ") and lens.lower() not in ("unknown", "n/a"):
            if lens_make and not lens.lower().startswith(lens_make.lower()):
                lens = f"{lens_make} {lens}"
            data["lens"] = lens
        try:
            fnum = float(ifd.get(33437) or 0)
        except (TypeError, ValueError):
            fnum = 0
        if fnum > 0:
            data["aperture"] = f"f/{fnum:g}"
        try:
            expo = float(ifd.get(33434) or 0)
        except (TypeError, ValueError):
            expo = 0
        if expo > 0:
            data["shutter"] = f"1/{round(1 / expo)}" if expo < 1 else f"{expo:g}s"
        try:
            iso = int(ifd.get(34855) or 0)
        except (TypeError, ValueError):
            iso = 0
        if iso > 0:
            data["iso"] = iso
        comment = ifd.get(0x9286)
        if isinstance(comment, bytes):
            comment = re.sub(
                r"^(ASCII|UNICODE|JIS)\x00+", "", comment.decode("utf-8", "ignore")
            )
        stock = _stock_from_text(_clean_tag(ex.get(270)), _clean_tag(comment))
        if stock:
            data["stock"] = stock
    except Exception:
        return {}
    return data


def format_exif(data):
    parts = []
    for key in ("camera", "lens", "aperture", "shutter"):
        if data.get(key):
            parts.append(str(data[key]))
    if data.get("iso"):
        parts.append(f"ISO {data['iso']}")
    if data.get("stock"):
        parts.append(str(data["stock"]))
    return " · ".join(parts)


def alt_text(title, place, exif_line):
    """Descriptive alt text built from the facts on record: the photo's
    title, its place when gallery.json carries one, and its EXIF caption."""
    alt = title
    tail = ", ".join(x for x in (place, exif_line) if x)
    if tail:
        alt = f"{title} — {tail}"
    return alt


def _image_entry(p):
    return (
        "    <image:image>\n"
        f"      <image:loc>{SITE}/images/{p['slug']}.jpg</image:loc>\n"
        f"      <image:title>{xml_escape(p['title'])}</image:title>\n"
        f"      <image:caption>{xml_escape(p['alt'])}</image:caption>\n"
        "    </image:image>"
    )


def write_sitemap(photos):
    # Static pages come from the PAGES registry (shared with the sw.js
    # CORE list in bump_sw_version). The gallery URL (selected.html since
    # issue #36) carries every photo's image entry; each photo page
    # carries its own. prints/presets have no gallery images.
    pages = [
        ("" if name == "index.html" else name, pri,
         photos if name == "selected.html" else [])
        for name, pri in PAGES
    ]
    pages += [(f"photo/{p['slug']}.html", "0.6", [p]) for p in photos]
    blocks = []
    for path, pri, imgs in pages:
        lines = [
            "  <url>",
            f"    <loc>{SITE}/{path}</loc>",
            f"    <lastmod>{TODAY}</lastmod>",
            f"    <priority>{pri}</priority>",
        ]
        lines += [_image_entry(p) for p in imgs]
        lines.append("  </url>")
        blocks.append("\n".join(lines))
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
        + "\n".join(blocks)
        + "\n</urlset>\n"
    )
    open(os.path.join(ROOT, "sitemap.xml"), "w").write(xml)


def write_feed(photos):
    def pubdate(added):
        try:
            d = datetime.date.fromisoformat(added)
        except Exception:
            d = datetime.date.today()
        dt = datetime.datetime(d.year, d.month, d.day, 12, 0, tzinfo=datetime.timezone.utc)
        return email.utils.format_datetime(dt)

    items = []
    for p in sorted(photos, key=lambda x: x["added"], reverse=True):
        desc = p["title"] + (f" — {p['exif_line']}" if p["exif_line"] else "")
        items.append(
            "    <item>\n"
            f"      <title>{html.escape(p['title'])}</title>\n"
            f"      <link>{SITE}/selected.html</link>\n"
            f"      <guid isPermaLink=\"false\">prismthief-photo-{p['slug']}</guid>\n"
            f"      <pubDate>{pubdate(p['added'])}</pubDate>\n"
            f"      <description>{html.escape(desc)}</description>\n"
            "    </item>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n  <channel>\n'
        "    <title>Prism Thief — New Photos</title>\n"
        f"    <link>{SITE}/</link>\n"
        "    <description>New photographs from Prism Thief (Matt Ciaglia) — "
        "Los Angeles street photography.</description>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )
    open(os.path.join(ROOT, "feed.xml"), "w").write(xml)


def photodata_block(photos):
    elements = []
    for i, p in enumerate(photos, 1):
        obj = {
            "@type": "ImageObject",
            "position": i,
            "name": p["title"],
            "contentUrl": f"{SITE}/images/{p['slug']}.jpg",
            "width": p["w"],
            "height": p["h"],
            "creditText": "Matt Ciaglia",
            "creator": {"@type": "Person", "name": "Matt Ciaglia"},
        }
        if p["exif_line"]:
            obj["description"] = p["exif_line"]
        elements.append(obj)
    doc = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Prism Thief — Selected Work",
        "itemListElement": elements,
    }
    return (
        "<!-- PHOTODATA:START -->\n"
        '<script type="application/ld+json">\n'
        + json.dumps(doc, indent=2)
        + "\n</script>\n<!-- PHOTODATA:END -->"
    )


def photo_page_html(p, prev, nxt):
    slug = p["slug"]
    title = html.escape(p["title"])
    desc_bits = [f"{p['title']} — a Los Angeles street photograph by Matt Ciaglia (Prism Thief)."]
    if p.get("place"):
        desc_bits.append(p["place"] + ".")
    if p["exif_line"]:
        desc_bits.append(p["exif_line"] + ".")
    desc = html.escape(" ".join(desc_bits), quote=True)
    obj = {
        "@context": "https://schema.org",
        "@type": "ImageObject",
        "name": p["title"],
        "contentUrl": f"{SITE}/images/{slug}.jpg",
        "url": f"{SITE}/photo/{slug}.html",
        "width": p["w"],
        "height": p["h"],
        "creditText": "Matt Ciaglia",
        "creator": {"@type": "Person", "name": "Matt Ciaglia"},
    }
    if p["exif_line"]:
        obj["description"] = p["exif_line"]
    if p.get("place"):
        obj["contentLocation"] = p["place"]
    ld = json.dumps(obj, indent=2)
    place = (
        f'\n        <span class="photo-place">{html.escape(p["place"])}</span>'
        if p.get("place")
        else ""
    )
    small = (
        f'\n        <small class="exif">{html.escape(p["exif_line"])}</small>'
        if p["exif_line"]
        else ""
    )
    story = (
        f'\n    <p class="photo-story">{html.escape(p["story"])}</p>'
        if p.get("story")
        else ""
    )
    prev_link = (
        f'<a rel="prev" href="{prev["slug"]}.html">← {html.escape(prev["title"])}</a>'
        if prev
        else "<span></span>"
    )
    next_link = (
        f'<a rel="next" href="{nxt["slug"]}.html">{html.escape(nxt["title"])} →</a>'
        if nxt
        else "<span></span>"
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' https://prismthief-web.goatcounter.com; font-src 'self'; connect-src 'self' https://prismthief-web.goatcounter.com; manifest-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — Prism Thief · Matt Ciaglia</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{SITE}/photo/{slug}.html">
<meta name="theme-color" content="#0c0c0c">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta property="og:title" content="{title} — Prism Thief">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="article">
<meta property="og:url" content="{SITE}/photo/{slug}.html">
<meta property="og:image" content="{SITE}/images/og/{slug}.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title} — Prism Thief">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{SITE}/images/og/{slug}.jpg">
<link rel="icon" type="image/png" sizes="32x32" href="../images/favicon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="../images/favicon-16.png">
<link rel="apple-touch-icon" sizes="180x180" href="../images/apple-touch-icon.png">
<link rel="manifest" href="../manifest.webmanifest">
<link rel="alternate" type="application/rss+xml" title="Prism Thief — New Photos" href="../feed.xml">
<link rel="stylesheet" href="../styles.css">
<script type="application/ld+json">
{ld}
</script>
</head>
<body>

<header class="site-head">
  <a class="wordmark" href="../index.html"><img class="brand-icon" src="../prismthief-icon-blink.gif" alt="Prism Thief" width="28" height="28">PRISM THIEF</a>
  <div class="head-right">
  <nav>
    <a href="../index.html">Work</a>
    <a href="../selected.html">Selected Works</a>
    <a href="../exhibitions.html">Exhibitions</a>
    <a href="../presets.html">Presets</a>
    <a href="../about.html">About</a>
  </nav>
  <div class="socials">
    <a href="https://www.instagram.com/prismthief/" target="_blank" rel="noopener" aria-label="Instagram"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.3" cy="6.7" r="1.1" fill="currentColor" stroke="none"/></svg></a>
    <a href="https://prismthief.tumblr.com/" target="_blank" rel="noopener" aria-label="Tumblr"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M13.9 21.5c-3 0-4.8-1.8-4.8-4.8v-5.9H6.4V7.4c1.9-.8 3.5-2.7 4-5.1h2.8v4.8h3.5v3.7h-3.5v5.6c0 1.4.7 2.1 2.1 2.1h1.9v3h-3.3z"/></svg></a>
    <a href="https://www.youtube.com/@prismthief" target="_blank" rel="noopener" aria-label="YouTube"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg></a>
    <a href="https://prismthief.substack.com/" target="_blank" rel="noopener" aria-label="Substack"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="3" y="3.5" width="18" height="2.8"/><rect x="3" y="9" width="18" height="2.8"/><path d="M3 14.5h18L12 21z"/></svg></a>
    <a href="https://www.flickr.com/photos/191033515@N08/" target="_blank" rel="noopener" aria-label="Flickr"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="7.6" cy="12" r="3.6"/><circle cx="16.4" cy="12" r="3.6"/></svg></a>
    <a href="../merch.html" aria-label="Merch"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="21" r="1.4"/><circle cx="19" cy="21" r="1.4"/><path d="M2.5 3h2l2.6 12.4a2 2 0 0 0 2 1.6h8.9a2 2 0 0 0 2-1.6L21.5 7H6"/></svg></a>
  </div>
  </div>
</header>

<main>
  <section class="section photo-page">
    <p class="back-link"><a href="../selected.html">← Selected Works</a></p>
    <figure class="photo-full">
      <picture><source srcset="../images/{slug}.avif" type="image/avif"><source srcset="../images/{slug}.webp" type="image/webp"><img src="../images/{slug}.jpg" width="{p['w']}" height="{p['h']}" alt="{html.escape(p['alt'], quote=True)}"></picture>
      <figcaption>
        <span class="photo-title">{title}</span>{place}{small}
      </figcaption>
    </figure>{story}
    <nav class="photo-nav">
      {prev_link}
      {next_link}
    </nav>
    <p class="fineprint">This photograph is available as a <a href="../selected.html#prints">print</a>.</p>
  </section>
</main>

<footer>
  <p>© 2026 Matt Ciaglia · Prism Thief · Los Angeles, CA</p>
  <p class="footer-sub">Print drops and walk announcements go to the list first — <a href="https://prismthief.substack.com/subscribe" target="_blank" rel="noopener">subscribe on Substack</a>.</p>
</footer>

<script data-goatcounter="https://prismthief-web.goatcounter.com/count" async src="../count.js"></script>
</body>
</html>
"""


def write_photo_pages(photos):
    os.makedirs(PHOTO_PAGES, exist_ok=True)
    for i, p in enumerate(photos):
        prev = photos[i - 1] if i > 0 else None
        nxt = photos[i + 1] if i + 1 < len(photos) else None
        with open(os.path.join(PHOTO_PAGES, p["slug"] + ".html"), "w") as fh:
            fh.write(photo_page_html(p, prev, nxt))
    live = {p["slug"] + ".html" for p in photos}
    for f in os.listdir(PHOTO_PAGES):
        if f.endswith(".html") and f not in live:
            os.remove(os.path.join(PHOTO_PAGES, f))


_FONT_CANDIDATES = {
    "bold": (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ),
    "mono": (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/usr/share/fonts/truetype/inconsolata/Inconsolata.otf",
    ),
}


def _font(kind, size):
    for path in _FONT_CANDIDATES[kind]:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _fit_font(draw, text, kind, start, floor, max_width):
    size = start
    while size > floor:
        font = _font(kind, size)
        if draw.textlength(text, font=font) <= max_width:
            return font
        size -= 4
    return _font(kind, floor)


def make_og_card(src_img, title, sub, out_path):
    """1200x630 share card: the photo full-bleed, a dark gradient rising
    from the bottom edge, the title in the site's heavy sans and a mono
    byline — the styles.css treatment (near-black, #f2f2f2 type) as closely
    as Pillow allows."""
    W, H = 1200, 630
    img = src_img.convert("RGB")
    scale = max(W / img.width, H / img.height)
    img = img.resize(
        (round(img.width * scale), round(img.height * scale)), Image.LANCZOS
    )
    x = (img.width - W) // 2
    y = (img.height - H) // 2
    img = img.crop((x, y, x + W, y + H))
    band_h = 250
    ramp = Image.new("L", (1, band_h))
    for i in range(band_h):
        ramp.putpixel((0, i), int(205 * (i / band_h) ** 1.5))
    img.paste(Image.new("RGB", (W, band_h), (0, 0, 0)), (0, H - band_h),
              ramp.resize((W, band_h)))
    draw = ImageDraw.Draw(img)
    title_font = _fit_font(draw, title, "bold", 68, 28, W - 96)
    draw.text((48, H - 152), title, font=title_font, fill=(242, 242, 242))
    sub_font = _fit_font(draw, sub, "mono", 25, 16, W - 96)
    draw.text((50, H - 76), sub, font=sub_font, fill=(198, 198, 198))
    img.save(out_path, quality=82)


def write_og_cards(photos):
    os.makedirs(OG_DIR, exist_ok=True)
    for p in photos:
        src = Image.open(os.path.join(IMAGES, p["slug"] + ".jpg"))
        make_og_card(
            src,
            p["title"],
            "PRISM THIEF · LOS ANGELES STREET PHOTOGRAPHY",
            os.path.join(OG_DIR, p["slug"] + ".jpg"),
        )
    hero = os.path.join(IMAGES, "after-hours.jpg")
    if os.path.exists(hero):
        make_og_card(
            Image.open(hero),
            "PRISM THIEF",
            "LOS ANGELES STREET PHOTOGRAPHY · MATT CIAGLIA",
            os.path.join(OG_DIR, "site.jpg"),
        )
    live = {p["slug"] + ".jpg" for p in photos} | {"site.jpg"}
    for f in os.listdir(OG_DIR):
        if f.endswith(".jpg") and f not in live:
            os.remove(os.path.join(OG_DIR, f))


def bump_sw_version():
    """Stamp sw.js VERSION with a hash of everything the service worker
    serves, so any rebuild (new/replaced photo, page change) retires the
    old cache instead of serving stale photos indefinitely."""
    h = hashlib.sha256()
    for path in (INDEX, GALLERY_PAGE, DATA, DRAW_DATA,
                 os.path.join(ROOT, "sitemap.xml"),
                 os.path.join(ROOT, "feed.xml")):
        if not os.path.exists(path):
            continue
        with open(path, "rb") as fh:
            h.update(fh.read())
    for base in (IMAGES, DRAW_DIR):
        if not os.path.isdir(base):
            continue
        for dirpath, _dirs, names in os.walk(base):
            for name in sorted(names):
                path = os.path.join(dirpath, name)
                h.update(os.path.relpath(path, ROOT).encode())
                with open(path, "rb") as fh:
                    h.update(fh.read())
    version = "prismthief-" + h.hexdigest()[:10]
    sw_path = os.path.join(ROOT, "sw.js")
    src = open(sw_path).read()
    new, n = re.subn(
        r"const VERSION = '[^']*';",
        f"const VERSION = '{version}';",
        src,
        count=1,
    )
    if n != 1:
        print("WARNING: VERSION line not found in sw.js; cache stamp skipped")
        return
    # The CORE precache list derives from the same PAGES registry as the
    # sitemap, so a new page precaches itself on the next build.
    core = ["./"] + [name for name, _pri in PAGES] + CORE_ASSETS
    core_line = "const CORE = [" + ", ".join(f"'{p}'" for p in core) + "];"
    new, n = re.subn(r"const CORE = \[.*\];", core_line, new, count=1)
    if n != 1:
        print("WARNING: CORE line not found in sw.js; precache list skipped")
        return
    if new != src:
        open(sw_path, "w").write(new)
        print(f"sw.js VERSION stamped: {version}")


def grid_figure(entry, width, height, alt, small):
    """One Selected Works grid figure. The lightbox data attributes
    (issue #52) carry the photo's slug, title and — when the hand-written
    fields exist in gallery.json — its date and place, so script.js can
    open the in-site viewer; the caption title still links to the
    photo's own page for anyone who lands there directly. The PRINT
    button under the caption is a plain link to the photo page (the
    prints consolidation, Dec 2026): script.js's viewer binding lets
    .print-btn clicks through instead of opening the viewer."""
    slug = entry["slug"]
    title = html.escape(entry["title"])
    attrs = (
        f' data-key="{html.escape(slug, quote=True)}"'
        f' data-name="{html.escape(entry["title"], quote=True)}"'
    )
    if entry.get("date"):
        attrs += f' data-date="{html.escape(entry["date"], quote=True)}"'
    if entry.get("place"):
        attrs += f' data-place="{html.escape(entry["place"], quote=True)}"'
    attrs += f' data-link="photo/{slug}.html" data-link-label="View photo page"'
    return (
        f'      <figure tabindex="0" role="button" aria-label="View {title} full screen"{attrs}><picture><source srcset="images/{slug}.avif" type="image/avif"><source srcset="images/{slug}.webp" type="image/webp">'
        f'<img src="images/{slug}.jpg" width="{width}" height="{height}" loading="lazy" alt="{html.escape(alt, quote=True)}"></picture>'
        f'<figcaption><a class="photo-link" href="photo/{slug}.html">{title}</a>{small}</figcaption>'
        f'<a class="print-btn" href="photo/{slug}.html">PRINT</a></figure>'
    )


def main():
    os.makedirs(IMAGES, exist_ok=True)
    data = {"photos": []}
    if os.path.exists(DATA):
        data = json.load(open(DATA))

    files = sorted(
        f for f in os.listdir(PHOTOS) if f.lower().endswith((".jpg", ".jpeg"))
    )

    # Match gallery.json entries to source files: by the recorded "src"
    # filename when present, else by the legacy rule (slug == slugified
    # filename). Order: existing gallery.json order first, then new drops.
    ordered = []
    used_files = set()
    for p in data.get("photos", []):
        src = p.get("src")
        if src not in files:
            src = next(
                (f for f in files if slugify(f) == p["slug"] and f not in used_files),
                None,
            )
        if src is None or src in used_files:
            continue
        used_files.add(src)
        entry = {
            "slug": p["slug"],
            "title": p["title"],
            "added": p.get("added") or TODAY,
            "src": src,
        }
        # Hand-written fields survive rebuilds; the pipeline owns the rest.
        for key in ("place", "story", "date"):
            if p.get(key):
                entry[key] = p[key]
        ordered.append(entry)
    for f in files:
        if f not in used_files:
            s = slugify(f)
            ordered.append(
                {"slug": s, "title": title_from_slug(s), "added": TODAY, "src": f}
            )

    # Descriptive slugs: a photo publishes under the slug of its title, so
    # setting a real title in gallery.json renames the published files (and
    # every generated reference) on the next build. Collisions get a -2, -3
    # suffix; auto-generated titles slugify back to the filename slug, so
    # un-renamed drops keep their camera-name slug until they get a title.
    taken = set(PROTECTED)
    for entry in ordered:
        base = slugify(entry["title"]) or entry["slug"]
        final, n = base, 2
        while final in taken:
            final = f"{base}-{n}"
            n += 1
        taken.add(final)
        entry["slug"] = final

    figures = []
    photo_data = []
    live_slugs = set()
    for entry in ordered:
        slug = entry["slug"]
        src = os.path.join(PHOTOS, entry["src"])
        live_slugs.add(slug)
        img = Image.open(src).convert("RGB")
        if img.width > MAXW:
            img = img.resize(
                (MAXW, round(img.height * MAXW / img.width)), Image.LANCZOS
            )
        img.save(os.path.join(IMAGES, slug + ".jpg"), quality=85)
        img.save(os.path.join(IMAGES, slug + ".webp"), "WEBP", quality=82)
        img.save(os.path.join(IMAGES, slug + ".avif"), "AVIF", quality=70)
        exif = exif_data(src)
        line = format_exif(exif)
        if exif:
            entry["exif"] = exif
        alt = alt_text(entry["title"], entry.get("place"), line)
        photo_data.append(
            {
                "slug": slug,
                "title": entry["title"],
                "added": entry["added"],
                "w": img.width,
                "h": img.height,
                "exif": exif,
                "exif_line": line,
                "place": entry.get("place"),
                "story": entry.get("story"),
                "alt": alt,
            }
        )
        small = f'<small class="exif">{html.escape(line)}</small>' if line else ""
        figures.append(grid_figure(entry, img.width, img.height, alt, small))

    # Remove outputs for photos that left the drop folder.
    for f in os.listdir(IMAGES):
        stem, ext = os.path.splitext(f)
        if ext.lower() in (".jpg", ".webp", ".avif") and stem not in live_slugs | PROTECTED:
            os.remove(os.path.join(IMAGES, f))

    # Regenerate the gallery + photo-data blocks in selected.html.
    page = open(GALLERY_PAGE).read()
    block = "<!-- GALLERY:START -->\n" + "\n".join(figures) + "\n      <!-- GALLERY:END -->"
    page, n = re.subn(
        r"<!-- GALLERY:START -->.*?<!-- GALLERY:END -->",
        lambda _m: block,
        page,
        flags=re.S,
    )
    if n != 1:
        print("ERROR: gallery markers not found in selected.html", file=sys.stderr)
        return 1
    pd_block = photodata_block(photo_data)
    page, n = re.subn(
        r"<!-- PHOTODATA:START -->.*?<!-- PHOTODATA:END -->",
        lambda _m: pd_block,
        page,
        flags=re.S,
    )
    if n != 1:
        print("WARNING: PHOTODATA markers not found in selected.html; JSON-LD skipped")
    open(GALLERY_PAGE, "w").write(page)

    write_og_cards(photo_data)
    write_photo_pages(photo_data)
    write_sitemap(photo_data)
    write_feed(photo_data)

    with open(DATA, "w") as fh:
        json.dump({"photos": ordered}, fh, indent=2)
        fh.write("\n")
    bump_sw_version()
    # Defacement watch (issue #26): every build rehashes the served tree,
    # so the live-vs-repo comparison never false-alarms on a photo drop.
    import make_manifest
    manifest = make_manifest.write_manifest()
    print(f"Gallery built: {len(figures)} photos; sitemap + feed regenerated; "
          f"manifest rehashed ({len(manifest['files'])} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
