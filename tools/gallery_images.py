"""Gallery images: resized derivatives and Open Graph cards.

Extracted from build_gallery.py (SPEC SS10 modularization)."""
import os

from PIL import Image, ImageDraw, ImageFont

MAXW = 1600
IMAGE_BUDGET = 500_000  # bytes per derivative; mirrors check_site.IMAGE_BUDGET


def _save_derivatives(img, slug, images_dir):
    """Save the jpg/webp/avif derivatives, stepping the width down
    until each one fits the per-image budget (the draw wall got the
    same law in #38). A big square frame of B&W grain — Pratt for
    Mayor at 1600x1600 — otherwise rebuilds over budget and fails the
    gallery gate on any full rebuild. In-budget frames are untouched:
    they save once, at full size, exactly as before. Returns the final
    image so the recorded dimensions are the shipped ones."""
    base = img
    while True:
        paths = [os.path.join(images_dir, slug + ext)
                 for ext in (".jpg", ".webp", ".avif")]
        img.save(paths[0], quality=85)
        img.save(paths[1], "WEBP", quality=82)
        img.save(paths[2], "AVIF", quality=70)
        if all(os.path.getsize(p) <= IMAGE_BUDGET for p in paths) \
                or img.width <= 640:
            return img
        w = int(img.width * 0.88)
        img = base.resize(
            (w, round(base.height * w / base.width)), Image.LANCZOS
        )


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
