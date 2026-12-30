# Presets Lab

The working home for the PrismThief Film Lightroom presets. Everything needed to
keep tuning them lives here: the sources, the numbers, and the research behind
the numbers. This folder is repo-only, it is not part of the website and nothing
here is served to visitors.

## What's where

- `xmp/` — the twelve preset sources. **These are canonical.** The download zip on
  the site (`downloads/PrismThief-Film-Presets.zip`) is built from these files
  and nothing else.
- `WEIGHTS.md` — the headline settings per preset, readable at a glance.
- `weights.csv` — the full dump of every develop key in every XMP (tone, HSL,
  colour grading, grain, glow), for diffing and machine work.
- `research/` — the studies the settings rest on:
  - `cinestill-halation-lightroom-2026-12-26.md` — the CineStill halation
    research: what halation physically is, the Adobe Glow keys
    (Glow / GlowStyle / GlowRange / GlowSpread / GlowWarmth), and the values
    baked into Marquee 800 and Still Frame 800.
  - `mr-negative-film-stocks-loot-2026-12-26.md` — the Mr. Negative house
    stocks, their described characters, and which five became presets.
  - `brainwave-film-stocks-loot-2026-12-27.md` — the three BrainWave Film
    stocks (200 / 400 / 800) out of Tokyo, their described characters, and
    how each was translated.
- `ITERATION-LOG.md` — what changed, when, and why. Every tuning round gets an
  entry before it ships.

## How a tuning round works

1. Play in Lightroom. When a frame teaches you something, note the preset, the
   slider, and the value that worked.
2. The change lands in the XMP here (by hand or by Ember), with the reason.
3. Regenerate `WEIGHTS.md` and `weights.csv` from the XMPs so the numbers in
   this folder never drift from the files.
4. Rebuild the site zip from `xmp/`, restamp the manifest, run the site
   checkers, push.
5. Log the round in `ITERATION-LOG.md`: date, preset, what moved, why.

## Standing design calls (Dec 26, 2026)

- Halation lives in Marquee 800 (Glow 58, Halation style), Still Frame 800
  (Glow 22), Brainwave 400 (Glow 40, Halation) and Brainwave 800 (Glow 45,
  Halation); Autoboy Jet carries Glow 16 in Diffusion style (study-only, not
  in the pack). The five inspired-by presets carry Glow 0 on purpose: their
  stocks keep the remjet layer, so their highlights stay clean. Adding halation
  to any of them later is a one-number change, and it gets logged.
- The five, with their sources: Cold Open 50 (50D), Deep Freeze 200 (200T,
  2010 stock), Booth 800 (700S), Grindhouse 800 (Cult Classic 800),
  Push Process 1600 (Push It 1600). Faithful to the stock first, Matt's tuning
  where the stock fights his work.
- Deep Freeze 200 sits at 4,700K on purpose. The real 200T runs cool on
  daylight frames; the preset keeps that behaviour.
- Booth 800 protects skin (orange saturation down, luminance up) because the
  700S is a portrait stock at heart.
- White balance is baked into every preset. Per-frame Temp and Exposure nudges
  are expected, not a defect.

## Known caveat

The Glow keys were verified from real Adobe-written files, not Adobe
documentation. If Lightroom ever imports a night preset and shows Glow at 0,
the fix is the four numbers in `WEIGHTS.md`, set by hand once.
