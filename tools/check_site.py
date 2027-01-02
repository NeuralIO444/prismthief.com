#!/usr/bin/env python3
"""Site checks runner: python tools/check_site.py [root]

The checks themselves live in tools/checks/ — common.py (shared
state), content.py, images.py, system.py — grouped by what they
guard. This runner keeps the invocation and the output identical to
the original single file."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from checks.common import failures  # noqa: E402
from checks.content import (  # noqa: E402
    check_alt_text, check_meta, check_no_plaintext_email, check_refs,
    check_xml)
from checks.images import (  # noqa: E402
    check_exif_sync, check_gallery_sync, check_images, check_photo_pages,
    check_sitemap_images)
from checks.system import (  # noqa: E402
    check_contact_script, check_css_braces, check_manifest_sync,
    check_page_registry, check_prices, check_security, check_js_bundle,
    check_shared_blocks, check_sw_stamp)


def main():
    check_refs()
    check_meta()
    check_images()
    check_xml()
    check_gallery_sync()
    check_exif_sync()
    check_photo_pages()
    check_alt_text()
    check_sitemap_images()
    check_security()
    check_shared_blocks()
    check_page_registry()
    check_sw_stamp()
    check_js_bundle()
    check_contact_script()
    check_css_braces()
    check_prices()
    check_no_plaintext_email()
    check_manifest_sync()
    if failures:
        print("SITE CHECK FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("SITE CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
