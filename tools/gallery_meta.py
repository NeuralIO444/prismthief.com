"""Gallery metadata: slugs, titles, EXIF, and alt text.

Pure functions of the source files and gallery.json — no site writes.
Extracted from build_gallery.py (SPEC SS10 modularization)."""
import os
import re

from PIL import Image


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


def slugify(name):
    base = os.path.splitext(os.path.basename(name))[0].lower()
    return re.sub(r"[^a-z0-9]+", "-", base).strip("-")


def title_from_slug(slug):
    return slug.replace("-", " ").title()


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
