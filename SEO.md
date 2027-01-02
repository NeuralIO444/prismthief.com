# Prism Thief — SEO Spec

**Version:** v1 · 2026-12-19
**Site:** GitHub Pages build of this repo (the gallery)
**Companion to:** SPEC.md (site design spec)
**Status:** Approved direction; filed as issues (see §5)

---

## 1. Goal

Be findable where photo discovery actually happens:

- **Google Images** — the primary discovery surface for photography.
- **Local search** — "Los Angeles street photographer" and neighbouring intent, in service of photowalks, commissions, and print buyers who start local.
- **Shared links** — every link to a photo should resolve to that photo, presented properly.

All of it serves the same three outcomes as the site itself: print sales, photowalks, and commissions. SEO is not a separate growth programme; it is the gallery being legible to the machines that send people to it.

---

## 2. Current state (verified in the 2026-12-19 audit)

- The gallery is a static GitHub Pages site at **https://prismthief.com** (custom domain since 2026-12-24; apex cutover 2027-01-01; before that, the github.io project URL).
- **prismthief.tumblr.com** serves the Tumblr blog. Decision history: on 2026-12-12 Matt ruled the domain stays on Tumblr and the gallery keeps the github.io address, accepting that the gallery would build its search authority on a github.io address; on 2026-12-24 he reversed it — the domain moved to the gallery, consolidating its search authority onto prismthief.com, and the blog reverted to its tumblr.com address. The parked decision issue was closed by that ruling.
- Existing assets already in the tree:
  - `sitemap.xml` and `robots.txt`
  - RSS feed
  - Person JSON-LD
  - Per-photo JSON-LD emitted by the photo pipeline (`tools/build_gallery.py`)
  - Canonical fix in flight — issue #3 (JSON-LD `url` aligned to the Pages URL; README domain passage corrected)
- Not yet in place: per-photo HTML pages (the gallery is a single page today), descriptive image filenames, alt text, an image sitemap, any local-search presence, Search Console / Bing Webmaster verification, and per-photo share cards.

---

## 3. Principles

1. **Photo pages carry real text.** Every photo page has a title, a place, and a line of story — written for a person first. No keyword stuffing, no generated filler.
2. **Filenames and alt text describe the frame honestly.** A slug says what is in the picture and where (`lion-dancers-chinatown-los-angeles`), because that is what the frame shows — not because a keyword tool suggested it.
3. **Performance budgets protect rankings.** Image weight stays inside the budgets enforced by the audit gate (issue #9). A slow gallery ranks worse and converts worse; the budget is an SEO control as much as a design one.
4. **Measure, don't guess.** Search Console impressions and clicks, per photo page, reviewed monthly. Changes that don't move impressions over a quarter get revisited; the spec is a hypothesis until the console says otherwise.

---

## 4. Workstreams

### 4.1 Per-photo pages
The pipeline generates one HTML page per photo: the frame at full presentation size, title, place, EXIF (from issue #10's captions), a line of story, and ImageObject structured data. The gallery index and sequence view link through to them. Each page is in the sitemap. This is the foundation workstream — Images search needs a URL per image to rank.

### 4.2 Descriptive image filenames + generated alt text
`build_gallery.py` renames camera filenames (e.g. `R0008966.jpg`) to honest descriptive slugs (subject–place–city) at build time and generates alt text from the photo's title / EXIF caption (builds on issue #10). Existing images are migrated by the build so the whole archive benefits, not just new drops.

### 4.3 Image sitemap
The sitemap generation step extends to image entries: every photo's image URL with its title/caption, so image indexing doesn't depend on crawl discovery alone.

### 4.4 Local search
- **Local page on the site:** one page in the site's style — "Los Angeles street photographer": who Matt is, prints (prices per issue #1), photowalks, and a commission contact path. Carries Photographer / LocalBusiness structured data with an LA service area. Truthful targeting: the page says what he actually does, where he actually does it.
- **Google Business Profile:** claimed and published for Prism Thief in Los Angeles, linked from the local page. Matt performs the Google verification step himself (his account); everything else is staged for him.

### 4.5 Field notes, canonical on-site
Field notes (Scope B of SPEC.md) publish to the site first, under the site's own URLs, with correct canonical tags and RSS entries. The Substack versions syndicate from there and link back — the canonical copy lives on the site, not on Substack.

### 4.6 Per-photo share cards
The pipeline generates an `og:image` card per photo page — the photo itself with its title in the site's type treatment — so a shared link previews the actual frame, not a generic site card.

### 4.7 Event structured data for photowalks
When the Scope B walks page lands, each walk carries schema.org `Event` markup (date, meeting place, route) so walks are eligible for event rich results. Depends on the walks page existing.

### 4.8 Search Console + Bing Webmaster
Verify the Pages site in Google Search Console and Bing Webmaster Tools; submit `sitemap.xml` and the image sitemap to both. Verification needs Matt's Google sign-in (his step); Ember stages everything else. A monthly review of impressions/clicks per photo page is the standing measurement ritual (§3.4).

### 4.9 Consistent cross-linking
Tumblr, Substack, Instagram, and the gallery link to each other consistently, under one name — Prism Thief. Same handle, same name, same one-line description everywhere, so the separate surfaces resolve to one entity for search engines and for people.

---

## 5. Filed as issues

Each workstream is filed as its own issue on this repo, in spec form (what / why / acceptance), referencing this document:

| Workstream | Issue |
|---|---|
| Per-photo pages | "Per-photo pages: every frame gets its own URL, title, place, EXIF, and a line of story" |
| Filenames + alt text | "Descriptive image filenames and generated alt text in the build" |
| Image sitemap | "Image sitemap: include all gallery images with captions in sitemap generation" |
| Local page | "Local page: 'Los Angeles street photographer' — about, prints, walks, commissions" |
| Business Profile | "Google Business Profile for Prism Thief (Los Angeles)" |
| Field notes canonical | "Field notes canonical on the site, syndicated to Substack" |
| Share cards | "Per-photo share cards: pipeline-generated OG images" |
| Event data | "Event structured data for photowalks" |
| Consoles | "Search Console + Bing Webmaster: verify the site and submit the sitemap" |
| Domain decision | "DECISION (parked): custom domain for the gallery" — decided and built 2026-12-24 |

Dependencies: filenames/alt builds on issue #10 (EXIF captions); field-notes canonical depends on the Scope B field-notes build; event data depends on the Scope B walks page.

---

## 6. Out of scope

- Paid ads or paid placement of any kind.
- Buying backlinks, link schemes, or directory spam.
- Moving the prismthief.com domain off the gallery, or adding a subdomain (decided 2026-12-24 — see §2).
- Keyword research tooling and rank-tracking subscriptions. Search Console data is the measurement source.
