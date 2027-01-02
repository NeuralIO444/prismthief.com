# Prism Thief — Security & Anti-Spam Spec (v1, 2026-12-19)

Companion to SPEC.md and SEO.md. Covers issues #23–#25.

## Threat model, honestly sized

This is a static site on GitHub Pages: no server, no database, no logins,
no on-site form endpoints. The realistic risks are not break-ins — there is
nothing to break into. They are:

1. **Email harvesting** — a plaintext address on any page gets scraped and
   spammed, forever. This is the #1 real-world risk for this site.
2. **Supply-chain drift** — a compromised or buggy dependency (Pillow, a
   GitHub Action) lands silently in the build. Mitigated by #6 (pinning +
   Dependabot); this spec adds security-update automation and repo-level
   secret protections.
3. **A leaked credential in the repo** — an API key or token committed by
   accident (by a human or the gallery bot). Prevented by secret scanning
   with push protection: the push is refused before the secret lands.
4. **Third-party script risk** — any external script a page loads can be
   changed by its host. Policy: the site loads nothing external; anything
   ever added must be self-hosted or SRI-pinned. One sanctioned exception
   (Matt's ruling, 2027-01-01): the Google Analytics tag (gtag.js for
   measurement ID G-6LDQ64F38T), which is served dynamically and cannot
   be SRI-pinned. It is the only external script, the CSP allows it by
   exact origin plus a SHA-256 hash pin on its inline bootstrap block,
   and tools/check_site.py exempts that exact URL only.
5. **Clickjacking / content sniffing / referrer leakage** — reduced by the
   strongest policy a static host allows (below).

Out of scope: DDoS and TLS (GitHub Pages' problem, handled), account
security on Matt's GitHub (2FA/passkeys — his settings, noted not managed),
and any server-side defense (there is no server).

## Workstream 1 — Security headers, static edition (issue #23)

GitHub Pages does not allow custom response headers. The site therefore
ships the strongest meta-delivered policy the markup allows:

- `Content-Security-Policy` as a `<meta http-equiv>` on every page, tuned
  to what the site actually uses: `default-src 'self'`, images from self,
  no external scripts, no framing fallbacks that meta cannot express are
  documented as accepted gaps (frame-ancestors and reporting cannot be set
  via meta — recorded here so nobody believes otherwise).
- `Referrer-Policy: strict-origin-when-cross-origin` via meta.
- The checker (`tools/check_site.py`) enforces: policy present on every
  page, and zero external resources without an integrity pin.

## Workstream 2 — Repo hardening (issue #24)

- GitHub secret scanning: ON. Push protection: ON (a push containing a
  detected secret is refused).
- Dependabot **security** updates: ON (separate from the version-update
  schedule in #6 — security fixes PR immediately).
- `SECURITY.md`: how to report a problem with the site — via the site's
  own contact route, no email address in the file.
- `.well-known/security.txt`: RFC 9116, pointing at the same contact route,
  with an expiry date reviewed yearly.

## Workstream 3 — Anti-spam contact design (issue #25)

Rules, in force for every page and every future feature:

1. **No plaintext email address anywhere on the site** — not in HTML, not
   in JSON-LD, not in image metadata the build publishes. The checker greps
   the built site for email patterns and fails on a hit.
2. Contact routes are: the JS-assembled mailto (address never present in
   page source) and social DM links.
3. Email capture for print drops and walk announcements lives on Substack
   (issue #12) — their CAPTCHA and abuse systems carry the spam load; the
   site ships no form endpoint of its own.
4. **The form rule:** any future on-site form ships with a honeypot field
   AND a CAPTCHA, or it does not ship. No exceptions for "just a quick
   form."

## Verification

Each issue carries its own acceptance checks; the lane runs an eval loop
(implement → verify per acceptance item → fix → re-verify) per issue.
Final state is proven on the live site: policy meta present in served HTML,
security.txt resolving, checker green, and a clean email-pattern grep over
the built output.

## Second pass — filed 2026-12-19 (issues #26–#31)

The first pass (#23–#25) covered headers, repo settings, and spam. What
remains, in value order:

1. **Defacement watch (#26).** On a static site, served content that does
   not trace to a commit is the compromise signal. The build emits a
   manifest of expected page hashes; a scheduled check fetches the live
   pages and compares. Mismatch = an issue opened + Matt alerted. Silence
   otherwise.
2. **Site snapshots (#27).** Periodic archive of the built site and photo
   data stored outside GitHub. The realistic disaster is account lockout,
   not intrusion; a snapshot means the site re-hosts within the hour. The
   restore procedure is documented and test-run once, not assumed.
3. **CodeQL (#28).** The pipeline parses image files Matt drops in —
   untrusted input is where this site's real code risk lives. CodeQL scans
   the Python tools and the JS on push, PR, and a weekly schedule.
4. **CODEOWNERS (#29).** Changes to `.github/workflows` (and `tools/`)
   arriving by PR require Matt's review — Dependabot PRs included. This
   governs the PR path; the gallery bot's direct commits are covered by
   the scoped-commit guard in #7 instead. Stated plainly so the coverage
   is not oversold.
5. **CSP tightening (#30).** Add `object-src 'none'`, `base-uri 'self'`,
   `form-action 'none'` (the site has no forms) to the #23 policy; the
   checker enforces the stricter set; zero violations verified in a real
   browser before close.
6. **Account hardening (#31, Matt's step).** Passkeys + 2FA review on the
   GitHub account that owns this repo and KC-1, recovery codes stored
   safely. Highest value on this list; the taps are Matt's, Ember stages
   and walks through.

Explicitly not pursued: HSTS/TLS tuning (GitHub's, handled), a WAF
(requires the parked custom-domain decision, #22), and score-badge
scanners (theater for a static site).
