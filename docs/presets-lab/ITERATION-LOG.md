# Iteration log

Newest first. One entry per tuning round, written before the round ships.

## 2026-12-30 — clean-RAW tuning round: the two fades and Deep Freeze's green

- Prompted by the Dec 30 clean retest: the full suite run on two unedited
  CR3s (hard-sun daylight, open shade) instead of graded masters. Three
  presets failed on flat RAW; the other eleven verified on-intent and are
  untouched. Matt's call: tune them and ship a fresh copy to the site.
- Matinee 200 — the fade stack (curve toe 0,31, Blacks +18, Shadows +30,
  Contrast −25) nearly erased the subject on the shade frame. Toe 0,31 ->
  0,18 and 64,74 -> 64,70; Blacks +18 -> +8; Shadows +30 -> +18; Contrast
  −25 -> −12; Grain 45 -> 38 (grain over its own haze read dirty in the
  daylight sky). The pastel identity stays; the frame holds now.
- Layover 200 — the suite's heaviest fade went lavender-grey and almost
  monochrome on the shade frame. Toe 0,28 -> 0,16 and 64,72 -> 64,68;
  Blacks +22 -> +10; Shadows +25 -> +16; Contrast −20 -> −10; Saturation
  −12 -> −8. Still the fade-iest of the twelve, on purpose.
- Deep Freeze 200 — green fog on the shade frame: the shadow colour grade
  sat at hue 90 (green) under ShadowTint +5. Shadow grade hue 90 -> 200
  (the family's cool cyan-blue), sat 12 -> 10; ShadowTint +5 -> 0; Blacks
  +20 -> +14. Still a cool 200T at 4,700K; the green is gone.
- Verified before/after on both retest frames with the lab renderer
  (grids: raw-retest-tuning-ab-8E8A6843 / 8E8A6908). Renderer is an
  approximation of Lightroom's math; Matt's own Lightroom pass on the
  fresh download outranks it.
- Doc fix in the same round: the README's standing call said halation
  lives only in Marquee and Still Frame. Brainwave 400/800 have carried
  Halation Glow since the Dec 27 round and Autoboy Jet carries Diffusion
  16; the prose now matches WEIGHTS.md and the site copy.
- Still owed: a night frame with practicals before anyone tunes Glow
  numbers — neither retest frame can judge halation.

## 2026-12-27 — Brainwave three, the pack grows to twelve

- Three presets added, inspired by the BrainWave Film stocks out of Tokyo
  (research in `research/brainwave-film-stocks-loot-2026-12-27.md`):
  Brainwave 200, Brainwave 400, Brainwave 800. Matt's call: loot from the
  brand's launch post, add to the free set. Stock names kept, no cinema
  rename round.
- Brainwave 200 is the cool daylight entry: 4,900K, blue carried in HSL and
  graded shadows, fine grain 22, no Glow keys (the daylight rule).
- Brainwave 400 carries the stock's signature red halation natively:
  Glow 40, Halation style, Warmth +48, the warmest in the pack.
- Brainwave 800 keeps its shadows deep (Blacks −5, not lifted), teal
  shadows, neon saturation up, Glow 45 Halation for glowing highlights.
- Caveat logged in the research file: the stocks ship Jan 9, 2027, so these
  are built from the brand's descriptions and sample frames. A round
  against Matt's own shot rolls outranks this one when it happens.

## 2026-12-26 — the pack grows to nine, the lab opens

- Five presets added, inspired by the Mr. Negative cine stocks (research in
  `research/mr-negative-film-stocks-loot-2026-12-26.md`): Cold Open 50,
  Deep Freeze 200, Booth 800, Grindhouse 800, Push Process 1600. Built by
  cloning the nearest existing preset and re-weighting it, so every structural
  key (curves, profiles, group) stays in family.
- All five carry Glow 0: remjet stocks, no halation. Deep Freeze at 4,700K
  keeps the 200T's cool daylight behaviour. Booth protects skin in the oranges.
- This lab created: XMP sources, weights tables, and both research files moved
  into the repo so future rounds start from the data, not from memory.

## 2026-12-26 — native halation

- Research round on CineStill halation and Adobe's Glow effect
  (`research/cinestill-halation-lightroom-2026-12-26.md`). Halation is an
  offset red ring from rem-jet removal, not a bloom; GlowStyle 2 is Adobe's
  Halation model.
- Marquee 800: Glow 58, Range 35, Spread 55, Warmth +40.
- Still Frame 800: Glow 22, Range 28, Spread 32, Warmth +28.
- The hand-brushed halation era ends; the glow is in the preset now. Both
  presets want Lightroom Classic 16 / Camera Raw 18.6+ for the glow to show.

## 2026-12-19 / 20 — the original four

- Matinee 200 and Layover 200 (daylight), Marquee 800 and Still Frame 800
  (tungsten night), built from the recipes Matt dialled in by hand. Group:
  PrismThief Film. Night halation at this stage was a hand-applied brush,
  replaced by the native Glow round above.

## 2026-12-27 — Autoboy Jet (study, not in the pack)

- One preset built from an external source for the first time: every
  still in Sasa's Instagram reel (Canon Autoboy film portraits),
  averaged into a single teal-green / vivid-red / milky-highlight
  grade. XMP in `xmp/Autoboy-Jet.xmp`, research note in
  `research/autoboy-jet-reel-study-2026-12-27.md`.
- Matt ruled it logged to the lab only; the free pack stays at 12.

## 2026-12-28 — Reference audit round (Matt approved both tweaks)

- Autoboy Jet audited against the source reel, measured frame by frame:
  black point and highlight roll-off matched, but the greens in the
  stills measure as pure green (hue centre 122 deg, saturation 0.84),
  not teal. HueAdjustmentGreen -20 -> -6, SaturationAdjustmentGreen
  +22 -> +26. The teal stays where it belongs: aqua and shadow tint.
- Cold Open 50 audited against its stock: Vision3 50D is the finest
  grain colour film Kodak makes; our 25 read like a 200-speed stock.
  GrainAmount 25 -> 14, GrainSize 35 -> 28. Site zip rebuilt.
- The other four cine presets verified against their stocks' described
  character, no changes. The original four are Matt's own recipes (they
  are the reference). Brainwave trio has no source material in the lab,
  unaudited.
- Caveat Matt raised, recorded: the preset grids were rendered on his
  finished TIFF masters, so they stack on an existing grade. A clean
  re-test on an unedited RAW is owed when he supplies one.

## Open threads

- Matt's own Lightroom rounds on the five new presets: first real frames will
  say whether the grain weights (Push Process 72 is the boldest call) and the
  Deep Freeze colour drift sit right.
- Whether Booth or Grindhouse ever get a touch of halation for family
  resemblance with Marquee. Deliberately left off; Matt's call.
- Unused Mr. Negative character stocks (Zombie 400, Born To Lose 200,
  Secret Sauce, Black Cat, Arcade 400, Tattoo Flash 200, DayLIGHT Robbery 400,
  Same Same But Different) stay in the loot notes if a Volume 2 ever happens.
