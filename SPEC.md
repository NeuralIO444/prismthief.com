# Prism Thief — Site Design Spec

**Version:** v1 · 2026-12-19
**Site:** GitHub Pages build of this repo (the gallery)
**Status:** Approved direction; Scope A is the first build phase

---

## 1. North Star

**A darkroom, not a feed.**

Black-first. Images huge. Chrome minimal to the point of absence. The site should feel like prints laid out on a light table — quiet, deliberate, one frame at a time — not like scrolling a social feed.

**Domain ruling (Matt, 2026-12-24, reversing the 2026-12-12 decision):** the gallery is the prismthief.com site — served at www.prismthief.com for now, because Tumblr locks the root A record for domains bought through it; the root follows once the domain transfers to a registrar with full DNS control (transfer decision deferred by Matt, 2026-12-24). The Tumblr blog lives at prismthief.tumblr.com and links here.

---

## 2. Design Principles

1. **Black-first presentation.** The default ground is black. Frames sit on black the way prints sit in a darkroom tray; nothing competes with the image for luminance.
2. **The photo is the interface.** Chrome recedes. Navigation, titles, and controls appear only as far as they serve the frame in front of the viewer, and get out of the way when idle.
3. **Keyboard-first navigation.** Every primary action — step through a series, open a frame, return to the index, pull a random frame — is reachable and operable from the keyboard alone.
4. **Quiet metadata.** Captions and technical data render in small monospaced type, subordinate to the image. Metadata informs; it never decorates.
5. **Performance is a design feature.** Image weight is budgeted and enforced (see the audit gate in issue #9). A slow gallery is a broken gallery.
6. **No social mechanics.** No comments, no likes, no follower counts. Instagram does that. This site presents work.

7. **Design locked (Matt, 2026-12-24).** The layout and presentation are final: masthead with the wink icon and social links, the FORTHCOMING strip, no hero headline and no tagline — the name in the masthead, then straight to the work. Work from here is maintenance only: performance, tuning, security, bug fixes, link fixes. No design or layout changes unless Matt reopens it.

---

## 3. Features

### 3.1 The Work

**Sequence view.** Work is presented as edited series, not grids. A series opens as full-bleed frames stepped one at a time with the arrow keys (and swipe on touch). The only furniture is the series title and frame position (e.g. `3 / 14`). Esc returns to the index. (Scope A; builds on the keyboard work in issue #5.)

**Contact-sheet view.** For film work, a series can be viewed as a contact sheet: the whole roll laid out with sprocket holes and frame numbers, misses included. The roll as-shot is the artifact; editing is shown, not hidden. (Scope B.)

**Quiet EXIF captions.** The photo-drop pipeline extracts EXIF at build time — camera, lens, and film stock where present — and stores it in `gallery.json`. Gallery and sequence views render it as a small mono caption under each frame. Photos without EXIF render cleanly with no caption block. No manual step at publish time. (Scope A.)

**Random frame.** A single key pulls one frame from the whole archive, full-screen. Serendipity instead of a sitemap. (Scope B.)

### 3.2 The World

**Walks page.** Upcoming Los Angeles photo walks: date, route, meeting point. After each walk, a "shot on this walk" wall shows attendee frames next to the host's — attendee work appears only with the photographer's permission. (Scope B.)

**Field notes.** Short dated entries: one photo, roughly 100 words. Authored once and cross-posted from [prismthief.substack.com](https://prismthief.substack.com) so there is one writing home, not two. (Scope B.)

**Process page.** The discipline behind the work: NOIR·5, the film stocks in rotation, and how rolls are shot and selected. This page is the differentiator — it documents a practice, not a gear list. (Scope B.)

**Zine corner.** A shelf for #superbanalism zines: covers, issue info, and ordering while copies last. (Scope B.)

### 3.3 Prints

**Real prices and edition info.** Print listings carry actual prices and edition sizes (issue #1 — the current $60/$120/$240 figures are placeholders and must be replaced with Matt's numbers). (Scope A.)

**Email capture.** One signup form, in the footer and on the prints page, feeding the mailing list. The list's home is the existing Substack — embed or link it; no new provider. The list exists for timed print drops and walk announcements. (Scope A.)

**Timed print drops.** Prints are released in timed drops announced to the list, not sold through an always-open store. Scarcity is part of the model. (Scope C.)

**Wall view.** A print rendered at true scale against a wall with a door frame for reference, so a buyer can feel the size before ordering. (Scope C.)

---

## 4. Scope

### Scope A — first build phase

- Audit fixes: 404 page paths (issue #2), service-worker version bump on rebuild (issue #4), keyboard-openable gallery (issue #5)
- EXIF captions (§3.1)
- Sequence view (§3.1)
- Real print prices and edition info (issue #1)
- Email capture (§3.3)

Supporting engineering already filed: dependency pinning and Dependabot (issue #6), scoped bot auto-commit (issue #7), AVIF output (issue #8), performance/accessibility budget gate (issue #9). Identity alignment (JSON-LD vs canonical host, README correction) is issue #3.

### Scope B

- Walks page and post-walk attendee wall
- Field notes (Substack cross-post)
- Contact-sheet view
- Process page
- Zine corner (#superbanalism)
- Random frame

### Scope C

- Timed print drops / store mechanics
- Wall view

### Out of scope

- Comments, likes, and all other social features
- Moving the prismthief.com domain off this gallery, or adding a second custom domain
- A CMS — the photo-drop pipeline (drop a JPG in `photos/`, the Action builds the gallery) remains the only publishing path

---

## 5. Reference

- Audit and findings: `~/workspace/prismthief-site-audit-2026-12-19.md` (workspace copy)
- Open issues at filing: #1–#9 on NeuralIO444/prismthief.com

## 6. Button system

Adopted Dec 26, 2026 (Matt's approval; full visual spec on the Button
Set page). The classes live in `styles.css` under "Button system" and
are the only buttons new work may use: `.btn` + one variant + one size.

- Variants: `.btn-primary` (solid white — the one main action per
  view), `.btn-secondary` (pill outline — the alternative action;
  formalises the older `.order-btn`), `.btn-quiet` (no chrome —
  toolbars, rows, dismissals), `.btn-danger` (destructive or
  irreversible actions only).
- Sizes: `.btn-sm` 32px, `.btn-md` 40px, `.btn-lg` 48px. Icon-only
  buttons take `.btn-icon-only` and stay square. Icons sit leading by
  default; trailing only when the icon is a direction (e.g. an arrow).
- States: hover, pressed (scale .98), disabled, and loading (spinner +
  present-tense label, e.g. "Deleting"). Every button carries a
  `:focus-visible` outline.
- **Danger is monochrome** (Matt's ruling, Dec 26, 2026): no colour
  anywhere in the system. Danger reads through its double-weight
  border, the heaviest label weight, an always-leading warning mark,
  and full white inversion on hover.

## 7. Form system

Adopted Dec 26, 2026 (Matt's approval; full visual spec on the Form
Components page). The classes live in `styles.css` under "Form system".

- **Square is the system style for all fields** (Matt's ruling, Dec 26,
  2026): sharp corners, 1px hairline borders (#3d3d3d) on #101010.
  Buttons stay pills (§6) — the contrast is deliberate.
- Components: text field, dropdown, checkbox, date picker, file
  upload (`.field`, `.flabel`, `.fhelp`, `.checkrow`, `.dropzone`,
  `.filelist`). Every field carries a tracked uppercase label, optional
  help text under it, and 16px input text (stops iOS zoom on focus).
- States: focus is a white inset ring; **error** is a heavy white
  inset bar + mark + a plain-language message, and the label gains
  "— needs attention"; **success** is a grey inset bar + check + a
  quiet confirmation. Monochrome throughout: no state is carried by
  colour alone. A failed submit shows the `.form-error-summary` box
  first, then per-field errors; success swaps in `.success-panel`.
- Keyboard: logical tab order, visible focus on every control,
  checkbox and dropzone fully operable by keyboard, error summary
  receives focus on a failed submit.
- Forms use the §6 buttons unchanged: Primary submits, Quiet clears
  or removes, Danger (with its warning mark) discards.
- Shipping a live form still obeys SECURITY-SPEC: honeypot + CAPTCHA
  or it doesn't ship, and the CSP `form-action` must be revisited in
  the open at that time. The reference pattern (commission inquiry)
  composes an email instead of posting to a backend.

## 8. Flash system

One flash everywhere, on one locked curve (Matt, 2026-12-25, tuned
2026-12-26). The curve is 0.48s linear, intensity stops % → I: 0 → 0,
8.3 → 1, 16.7 → 0.62, 25 → 0.42, 33.3 → 0.27, 41.7 → 0.17, 50 → 0.115,
58.3 → 0.08, 66.7 → 0.052, 75 → 0.033, 83.3 → 0.02, 91.7 → 0.01,
100 → 0. It fires once per hover entry (and on focus-within), never
loops.

- **Print flash** (`print-flash-img` / `print-flash-btn` in styles.css):
  the Selected Works wall. The photo runs `invert(I)` with
  `brightness(1 + 0.35·I)`; the PRINT button blooms white on the paired
  button curve.
- **Draw wall, black-and-white frames**: the same `print-flash-img`.
  Frames are marked `class="is-bw"`; `tools/draw.py` measures each
  frame's saturation when it builds a wall and marks it automatically,
  so future walls (and their Previous Walls archives) sort themselves.
- **Draw wall, color frames** (`draw-flash-color`): invert on the same
  curve with Matt's Photoshop recipe over the negative — at intensity I:
  `invert(I) hue-rotate(-32·I deg) brightness(1 + 0.35·I)
  saturate(1 + 0.27·I)`. The hue swing is what lands the negative cyan
  instead of raw magenta.
- The draw wall's hover motion (image scale 1.03, soft shadow on the
  figure) is separate and untouched; the flash runs on the image filter
  so the two compose.
- `prefers-reduced-motion`: no flash anywhere, instant states only.

## 9. Show short-links

Permanent short addresses for shows, printed on table cards and QR
codes: `prismthief.com/go/<show>`. Each is a small stub page inside
the site itself (no outside shortener), carrying the GoatCounter tag
so arrivals are counted on the stub before the redirect fires.

- The target is chosen at minting and **frozen forever**. The sole
  exception: if a target truly disappears, repair to the nearest
  living page and note the repair in the registry below.
- A link is minted when a show is confirmed. The show's QR card is
  regenerated against the new address at minting.
- Stubs are `noindex`, stay out of the sitemap and the service-worker
  precache, and redirect via `go.js` (the target lives in a
  `go-target` meta on the stub; a meta refresh is the no-JavaScript
  backstop).

Registry:

| Link | Minted | Target (frozen) | For |
| --- | --- | --- | --- |
| /go/manos | 2026-12-26 | /photo/fresh-cuts.html | MANOS DE OBRA, "Fresh Cuts", Jan 23, 2027 |

## 10. Shared furniture, single source

The site header and footer live once, in `tools/partials/header.html`
and `tools/partials/footer.html`. Everything that carries them stamps
from those two files: `tools/build_pages.py` for the hand-maintained
root pages (index keeps its #top/#work anchor variants), the
build_gallery template for photo pages (links prefixed ../), and
tools/walls.py for the Previous Walls pages. To change the header or
footer: edit the partial, run build_pages.py, let the generators
rebuild, and push — check_site.py compares every served copy against
the partials and fails on any drift. 404.html is standalone and
carries neither.

The pipeline itself is modular: tools/furniture.py (the partials),
tools/gallery_meta.py (slugs, EXIF, alt text), tools/gallery_images.py
(derivatives, OG cards), and tools/gallery_pages.py (photo pages,
sitemap) are libraries; tools/build_gallery.py is the orchestrator
that wires them together.
The checks are a package the same way (tools/checks/: common,
content, images, system; tools/check_site.py is the runner), and
script.js is a bundle: its behaviours live as modules in js/ and
tools/build_js.py concatenates them — check_site.py fails if the
bundle and the modules ever drift apart.

## 11. Touch motion (the hybrid)

Ruled by Matt, 2026-12-27, after the touch-motion research report.
iPhone and iPad have no hover, so on touch-primary devices (CSS
`hover: none` and `pointer: coarse`) the Work draw wall and the
Selected Works grid run `tilt.js` (a standalone root script, the
avatar.js pattern). Desktop behaviour is unchanged in every detail.

- A control row appears above the grid, touch devices only: a Primary
  button "Tilt to play with the light", a Quiet Motion on/off toggle,
  and a Quiet Re-centre button, with the line "Uses motion sensors on
  this page only. Nothing is recorded or sent anywhere." The button's
  tap is the user gesture iOS requires; both permission requests fire
  from it. Denial is silent and final for the visit: no re-prompt.
- Calibration is the grant moment: however the visitor is holding the
  device when they allow motion is level. Re-centre re-baselines.
  Readings are low-pass smoothed; landscape swaps the axes so steering
  follows the screen.
- Steering: tilt past 11 degrees steps the outlined look one frame in
  that direction (four directions; re-arm at 8 degrees, 380 ms between
  steps). Every landing fires the §8 flash on the new frame through
  the `.go` class (the script-fired twin of the hover rules).
  Settling back within 2.5 degrees of level and holding 300 ms after
  an excursion fires the flash again. Frames parallax at most 5 px
  against the tilt (scale 1.07 headroom on both grids, whose frames
  are fixed-aspect with hidden overflow).
- No permission (declined, unanswered, or no sensors): the ambient
  fallback wanders the look to a neighbouring frame about every 7
  seconds with the same flash, only while the grid is on screen, and
  pauses for 15 seconds after any scroll or tap. Flash rate is capped
  at one per 600 ms everywhere, far under the WCAG 2.3.1 limit of
  three flashes per second.
- Taps are never hijacked: a tap on a photo opens it, exactly as
  before. `prefers-reduced-motion` disables the whole system,
  controls included. The Motion off toggle is the WCAG 2.5.4 disable
  control; Re-centre shares the same row.
- The draw wall's `data-tilt` attribute is emitted by tools/draw.py's
  template so the monthly rotation keeps it; the tilt control row in
  index.html lives outside the DRAW markers for the same reason.
  Previous Walls archive pages are out of scope for v1.

## 12. Search plumbing

Two standing systems, both free, ruled by Matt 2026-12-27.

ExhibitionEvent JSON-LD lives in exhibitions.html beside the shows
list it describes. Only confirmed shows with a real day and city are
structured data; a magazine publication is not an event, and a show
without a date (Rotterdam, IPEX until its day is announced) stays
out until it qualifies. When a show is added to or leaves the
UPCOMING list, the JSON-LD is updated in the same edit.

IndexNow: the key file at the site root (a 32-hex .txt whose contents
are the key) plus .github/workflows/indexnow.yml. Every push to main
that touches pages submits just the changed URLs to
api.indexnow.org (Bing, Yandex, and partners index them in minutes);
a manual workflow run submits the whole sitemap. The key file is
deliberately outside the site manifest, like the /motion/ test page:
it is plumbing for search engines, not a site asset.

## 13. Licensing (Matt, 2026-12-28)

licensing.html is the site's licensing page and the target of the
Licensable badge: every ImageObject the site emits (photo pages and
the Selected Works ItemList, both from tools/gallery_pages.py) carries
"license" and "acquireLicensePage" pointing at it. The offer is
editorial-first: the work is candid street photography with no model
releases, so it licenses editorially; commercial use is case by case.
Rights-managed, priced per use, no rate card, no prices on the page.
Copyright stays with the photographer; no standalone-file reuse; no
AI training use. The footer links to it on every page (the partial is
the single source, as ever).

Selected Works frame actions (same ruling): the PRINT button stepped
down a size (10px type, 5px padding, flex-growing) and a quiet icon
button sits beside it, a document glyph linking to licensing.html,
title "License this photograph". Both buttons are real links: the
viewer binding in js/viewer.js lets .print-btn and .license-btn clicks
through instead of opening the viewer.
