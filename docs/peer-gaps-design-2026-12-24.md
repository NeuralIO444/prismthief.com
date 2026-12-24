# Peer-Gap Research — Design Notes

**Status: DRAFT — research findings recorded 2026-12-24. Nothing in this document is ruled, approved, or a build order.**
**Source:** deep-research pass over prismthief.com and ten peer photographer sites (Phil Penman, Dotan Saguy, Justin Borucki, Matt Stuart, Sean Tucker, Alan Schaller, Eric Kim, Joshua K. Jackson, Valerie Jardin, Kevin Delgado), read live and via web index on 2026-12-24. Full report and per-site notes are kept with the research files; the findings that need decisions are filed as the issues linked below.
**Constraint:** the site design is LOCKED (SPEC.md principle 7). Every item here waits for Matt's ruling.

---

## 1. Verdict

Prism Thief is not behind on curation or exhibitions. It is behind on three things:

- **Commerce** — peers let a visitor buy something today; this site says "coming soon."
- **Story** — peers give each body of work and photograph a place, a date, and a paragraph; this site's photo pages are title-only.
- **Findability** — peers are findable per photograph, per place, and per search; this site's writing lives off-domain and its homepage grid is invisible to search.

What the site already matches or beats: a real exhibitions list (seven upcoming shows/publications), transparent published print prices ($75 / $150 / $300 — most peers hide prices behind "inquire"), a press one-sheet and a /now page (most peers have neither), and a fast, popup-free, cookie-banner-free static site with no platform rent.

## 2. The three gaps in detail

### Commerce
The prints page publishes honest prices but no way to pay, no editions, no framing, no shipping or returns facts. The peer standard at this scale is a hosted shop (Kevin Delgado, ~1.6K followers, sells via Darkroom: $0/month, 15% per sale, fulfillment handled) or full per-print product pages (Borucki: editioned sizes, Add to Cart, product metadata in search). Most of the persuasion gap is copy, not code — editions, paper, times, returns, certificate.

Standing tension, recorded not resolved: SPEC.md section 3.3 rules timed print drops and self-fulfillment (local lab, signed and shipped by Matt). An always-open hosted shop contradicts both. That is Matt's call, and it is flagged on the issue itself (#41).

### Story
Selected Works has one named series and title-only photo pages. Peers run named project pages with one-line stories (Penman), a journal with a dated story per frame (Penman, Tucker), and per-photo pages carrying place, process, and price (Borucki). The build machinery for place/EXIF captions already exists here (issues #10, #14) — no photograph carries a place or story yet, so nothing renders.

### Findability
All 32 homepage Work-grid images share one identical alt text. Per-photo pages carry no location, story, or product data. Writing publishes only to Substack, so search equity accrues off-domain. Peers counter with per-image descriptive alt (Jackson: ~60 specific, place-rich alts on one page), on-domain journals, and local landing pages backed by structured data.

## 3. Ranked actions and where they live

| Rank | Priority | Action | Tracking flag | Filed as |
|---|---|---|---|---|
| 1 | High | Apex-domain certificate error on the bare domain | No | Comment on #22 — known item, see section 5 |
| 2 | High | Open print sales via a hosted shop link (Darkroom), one per photo | Partial — checkout moves to a third-party domain | #41 |
| 3 | High | Print FAQ/spec copy: editions, framing, paper, shipping times, returns, certificate | No | #42 |
| 4 | High | Real photo pages: place, date, story, sizes and price | No | #43 |
| 5 | High | Descriptive alt text for the 32 Work-grid draw frames | No | #44 |
| 6 | High | "Los Angeles street photographer" landing page + Google Business Profile | Profile itself is a Google property; the site's pages stay clean | Landing page already shipped (#16, closed); evidence comment on #17 |
| 7 | High | Walks page: dates, meeting point, group size, signup via off-site link | No if signup stays off-site; embedded forms would add trackers | #45 (structured data: #20) |
| 8 | Medium | A /list page for the mailing list on this domain (link, not embed) | Embedded forms would add third-party scripts/cookies; a link does not | #46 |
| 9 | Medium | Trust block at point of sale + separate submitted from confirmed shows | No | #47 |
| 10 | Medium | Zine product page: SUPERBANALISM Vol. 1 specs, price, waitlist | Same as rank 2 if a hosted checkout is used | #48 |
| 11 | Medium | Journal on this domain, syndicated to Substack | No | Evidence comment on #18 |
| 12 | Medium | Product structured data on prints and photo pages | No | #49 |
| 13 | Low | Commissions and licensing page | No | #50 |
| 14 | Low | Testimonials — collect real quotes at the Jan–Apr 2027 shows first | No | #51 |
| 15 | Low | Client galleries, full e-commerce, popups, consent tooling | Breaks the site's posture and/or adds monthly fees | **Recommended against — deliberately not filed** |

## 4. Corrections the repo made to the research

The research was done from the live web and the issue index; three of its premises were out of date against the repo, corrected here so the record is straight:

- **The Los Angeles landing page exists.** Issue #16 shipped it: los-angeles.html is live with Photographer/LocalBusiness structured data, an LA service area, and a commissions contact path. Only the Google Business Profile half of rank 6 remains open (#17).
- **Gallery alt text exists.** Issue #14 shipped generated alt (title, place, EXIF) for gallery and photo-page images, enforced by the site checks. The open alt gap is only the homepage Work draw (#44).
- **The canonical/JSON-LD split is closed.** Issue #3 was resolved by the 2026-12-24 domain swap; canonicals and structured data now agree on the www host.

## 5. The apex certificate item is the known parked transfer

The research flagged the bare-domain certificate error (`ERR_CERT_COMMON_NAME_INVALID` on prismthief.com without www) as a new high-priority defect. It is not new: it is the visible symptom of issue #22. The root A record is locked to Tumblr, and since the blog disconnected from the custom domain, Tumblr no longer serves a valid certificate for the bare domain. The www address — where the gallery actually lives — is unaffected. Matt hit the same warning from his phone on 2026-12-24 via his Instagram bio link; that link now points at the www address as an interim fix. The permanent fix is the registrar transfer #22 is parked on, and the symptom is recorded as a comment there.

## 6. Analytics — resolved, not open

The research recommended against conventional analytics (rank 15) and treated the site as tracker-free. Matt has since made his own call: privacy-respecting, cookieless counting via GoatCounter went live on 2026-12-24 (site code prismthief-web, counter script self-hosted, no cookies, no consent banner). That decision stands as the resolution of the analytics question — it is not an open research item, and it does not reopen the case for cookie-based analytics, which remains recommended against.

## 7. Don't copy

- **Platform furniture and rent.** Squarespace/Shopify/Wix peers carry carts, logins, cookie machinery, and $10–$20+/month fees. One peer's homepage publicly renders a newsletter editor error to visitors. A hand-built static site cannot fail that way; do not trade into it.
- **Price-on-request.** Several peers hide print prices behind enquiry. This site publishes them. Keep that.
- **The wedding-photographer stack.** Client galleries and proofing dominate portrait platforms but appear on none of the ten street-photography sites in this set. Not needed at this scale.
- **Fake proof.** No invented testimonials, no borrowed scarcity, no "submitted" entries presented as confirmed shows (see #47 and #51).

## 8. What the research could not verify

- Darkroom's live inventory/prices for the closest peer (his shop subdomain was unreachable to the fetcher; the shop's existence is evidenced by his own post).
- Timed speed measurements for any site — all speed claims are qualitative.
- Peer follower counts and sales figures beyond what their own pages state.
