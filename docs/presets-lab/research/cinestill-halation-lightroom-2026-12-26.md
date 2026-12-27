# CineStill Halation & Lightroom Glow/Halation — Research Report

## Summary

- **CineStill 800T halation is a physical, red-layer effect, not a generic glow.** Removing the rem-jet anti-halation backing lets bright light pass through the emulsion, reflect off the film base, and re-expose the emulsion from behind — hitting the bottom, red-sensitive layer first. Result: a pink/red-to-orange **ring** around *in-focus, over-exposed point sources against dark backgrounds*, which grows with source brightness. Ordinary bloom/diffusion is a soft, light-coloured haze spreading outward from highlights with no colour shift and no offset ring.
- **400Dynamic halates too, but subtler.** CineStill's own wording for both films is identical ("halation can occur at in-focus, overexposed highlights"), but reviewers consistently rate 400D's halation present-but-restrained vs 800T's pronounced. 400D is daylight-balanced (~5500K), fine-grained ISO 400, designed for stills (not a respooled cinema stock).
- **Timeline correction to the mission premise:** no 2025 version of this feature was found. Glow launched in **Camera Raw 18.6 in August 2026 with 3 styles**, then came to **Lightroom Classic 16.0 / Lightroom 10.0 on 10 November 2026 with 5 styles** (adding Motion and Streak, plus Direction/Softness). Adobe's Help pages are dated Nov 10, 2026.
- **Adobe positions Halation generically as film halation — it never names CineStill.** Adobe: "Wraps highlights in a warm red or orange glow, like film halation" / "inspired by film… Try it on city lights and neon signs." The explicit CineStill 800T link is made by third parties (e.g. Stephen Knight: halation "most commonly seen on film with the Remjet layer removed, such as Cinestill 800T").
- **XMP keys — verified from third-party teardowns of real Adobe-written files, NOT from Adobe documentation:** `crs:Glow`, `crs:GlowStyle`, `crs:GlowRange`, `crs:GlowSpread`, `crs:GlowWarmth`, plus `crs:GlowDirection` and `crs:GlowDirectionalSoftness` for Motion/Streak. `GlowStyle` is an **integer enum: 0=Diffusion, 1=Bloom, 2=Halation, 3=Motion, 4=Streak**. Ranges/defaults: Glow 0–100 (default 0), Range 0–100 (default 50), Spread 0–100 (default 50), Warmth −100 to +100 (default 0), Direction −180 to +180 (default 0), Softness 0–100 (default 50). Adobe's official crs namespace page (last updated 2026-03-02, before Glow existed) lists none of these keys, and no actual Adobe-written .xmp preset file containing Glow values was retrieved — see §5 for the confidence caveats and one conflicting default-style claim.
- **Usable recipes:** the only published CineStill-specific numeric recipe found is Amount **15–35** (Lou & Marks). A published strong-look demo used Amount **~60–70, Range ~69, Spread ~69, Warmth ~39**. Clean/subtle and strong starting points synthesised from those are in §6, clearly labelled as derived.

Confidence: Topic 1 — high (CineStill's own site + multiple independent sources agree). Topic 2 controls/ranges — high (Adobe Help + several measured teardowns agree). XMP keys — medium-high for the key names and GlowStyle enum (two independent teardown projects), lower for exact XMP serialisation format (no sample preset file retrieved).

---

## Findings

### 1. CineStill 800T halation — why, colour, triggers, strength, vs bloom

**What the film is**
- CineStill 800T is Kodak VISION3 500T 5219 motion-picture negative, respooled for stills, with two changes: (1) the rem-jet is removed beforehand so it can be processed in ordinary C-41, and (2) it is developed in C-41 instead of ECN-2; CineStill rates it EI 800 in C-41 where Kodak rates the same emulsion EI 500 in ECN-2. "The first gives the halation, the second gives the colour." — https://offwhitecolor.com/blogs/insights/cinestill-800t-look-halation-film-emulation (index + opened, 2026-12-27)
- CineStill's own product page: "Color negative motion picture emulsion… Safe for C-41 photo lab processing (Remjet backing free)… Resulting in a slight halation effect… Tungsten balanced… Can be push-processed up to 3200 ISO"; exposure latitude no-push EI 200–1000, 1-stop push EI 800–2000, 2-stop EI 1250–3200, 3-stop EI 1600–3200 (added contrast). — https://cinestillfilm.com/collections/wholesale-20/products/800tungsten-c41-36exp-35mm-high-speed-color-negative-135 (opened, 2026-12-27)

**Why it halates — mechanism**
- The rem-jet is a black carbon anti-halation backing that normally absorbs light reaching the back of the film (and protects against scratches/static); ECN-2 normally removes it in a prebath. Without it, light that has passed through the emulsion is scattered by the silver-halide grains, crosses the clear acetate base, and at the back surface is totally internally reflected back into the emulsion. — https://offwhitecolor.com/blogs/insights/cinestill-800t-look-halation-film-emulation (opened)
- Colour order is why it's red: on the way back the light meets the bottom layer first, and in colour negative the bottom layer is red-sensitive. If the source is bright enough for reflected light to also reach the green layer above it, the glow turns **orange near the light and fades to red at its outer edge**; the light source itself stays white. — https://clackcam.com/guides/halation/ and https://prodostudios.com/en/blog/film-halation-red-glow/ (both index)

**Measured / modelled geometry (single source — treat as a model, not a CineStill spec)**
- Critical angle ≈ **42.5°** for a base with refractive index 1.48. For a **0.13 mm** acetate base the halation ring **starts ≈0.24 mm from the light on the film, ≈0.7% of the width of a 35mm frame**, and fades from there — i.e. there is often a small dark gap between a light and its glow, because the reflected light lands at a distance set by base thickness and the critical angle. Source: OFFWHITECOLOR, which says it models "the geometry from physics, and the strength estimated from published CineStill photographs." — https://offwhitecolor.com/blogs/insights/cinestill-800t-look-halation-film-emulation (opened)

**CineStill's own definition (the authoritative trigger conditions)**
- "A byproduct of our propriety remjet 'Premoval' process, halation appears as a **pink/red 'glow' around in-focus, over-exposed point light sources**. It's **most visible when those light sources are surrounded by a darker background**… The effect is **significantly reduced with medium format** film due to the larger negative and shallower depth of field. Halation can also be tamed a bit by using a diffusion filter, longer focal length lenses, **reducing exposure**, and throwing bright highlights out of focus." — https://cinestillfilm.com/collections/wholesale-20/products/800tungsten-c41-36exp-35mm-high-speed-color-negative-135 (opened)

**Which light sources trigger it**
- Bare bulbs, neon tubes/signs, car headlights, streetlamps, candles, and specular glints (e.g. sun catching chrome). "Halation needs a bright point source against something darker… An evenly lit scene with nothing bright in it produces almost no halation at all, and a roll of 800T shot in flat light will come back looking like a slightly cool, slightly grainy 800 speed film and nothing more." — https://brooklynfilmcamera.com/blogs/guides/cinestill-800t-review-the-night-photography-film (index)
- Adobe's own Halation-style guidance names the same use case: neon signs, night scenes, city lights. — https://helpx.adobe.com/camera-raw/desktop/edit-and-enhance-images/tone-and-color/vignette-grain-effects-camera-raw.html (opened)

**Strength vs exposure**
- It is threshold-and-brightness driven, not uniform: "It only appears around strong light. Mid-tones and faces are untouched. It grows with brightness. A lit window barely glows; a bare bulb gets a wide ring." — https://offwhitecolor.com/blogs/insights/cinestill-800t-look-night-footage (index)
- CineStill's wording ties it to *over-exposed* highlights (above), and its taming advice (reduce exposure, defocus) confirms exposure-dependence. No source found publishes a numeric halation-strength-vs-stops curve — see Could not verify.

**How it differs from ordinary bloom/glow**
| Property | CineStill halation | Ordinary bloom / diffusion glow |
|---|---|---|
| Colour | Red, shifting to orange closest to the source; only the red (+ some green) layer is re-exposed | Takes the colour of the light itself (white/warm); no systematic red shift |
| Shape | A **ring offset from the source**, often with a small dark gap before the glow starts (base-thickness geometry, §above) | A soft haze centred on and spreading directly outward from the highlight |
| Selectivity | Only in-focus, over-exposed point sources on dark backgrounds; midtones/faces untouched | Applies to highlights broadly; Diffusion-style glow softens the whole frame |
| Cause | Light reflected *inside the film*, re-exposing emulsion a second time | Lens/sensor/optical diffusion or a digital blur-and-blend of highlights |

Sources for the table: OFFWHITECOLOR (both articles above), Clack/Prodo (index), and Adobe's style definitions in §4 (Diffusion "softens the whole image", Bloom "spreads outward from highlights").

### 2. CineStill 400Dynamic vs 800T

| | CineStill 400Dynamic (400D) | CineStill 800T |
|---|---|---|
| Balance | Daylight, ~5500K | Tungsten, 3200K |
| Speed | ISO 400, rateable EI 200–800 with no push; pushable to 3 stops (3-stop push EI 1000–2000) | ISO/EI 800; no-push EI 200–1000; pushable to EI 3200 |
| Origin | "Specifically designed for still photography to be processed in C-41" — not a respooled cinema stock; engineered without rem-jet from the start, with a process-surviving anti-static lubricant coating | Kodak VISION3 500T cinema stock with rem-jet removed before sale |
| Halation | CineStill: "Halation can occur at in-focus, overexposed highlights**" — reviewers: present but **subtle/restrained**, around bright highlights and specular sources, not across the whole frame | CineStill: same trigger wording; reviewers: **pronounced/strongest in the CineStill lineup**, red blooming around every light at night |
| Grain / palette | Fine grain; soft colour palette, natural saturation, rich warm skin tones, wide dynamic range; some reviewers note an occasional mint-green cast | Visible, honest grain for ISO 800 in 35mm (see §3); cool/teal shadows at night |
| Best use | Daylight, golden hour, mixed light; no filter needed in sun | Tungsten interiors, neon and streetlights at night; heavy blue cast in daylight without an 85-type filter |

Sources:
- CineStill 400D official: "fine-grain, daylight-balanced color negative film that delivers a soft color palette with natural saturation and rich, warm skin tones… base sensitivity of ISO 400… rated from 200 to 800 (without push processing) and pushed up to 3-stops… 400D was specifically designed for still photography." — https://CineStillfilm.com/collections/the-400d-film-family/products/400dynamic-35mm (opened, 2026-12-27)
- Brooklyn Film Camera comparison table (5500K vs 3200K; halation "Present, subtle" vs "Present, pronounced"; "Pick 400D over 800T for daylight… Pick 800T for tungsten-lit interiors and neon at night"): https://brooklynfilmcamera.com/blogs/guides/cinestill-400d-review (index)
- Blue Moon Camera: 400D "was engineered without a rem-jet layer from the start. It still produces the distinct halation effect… with a red/orange glow around bright light sources, though the effect is generally more subtle and controlled than on 800T." — https://bluemooncamera.com/shop/product/4260243555040/cinestill-400d-film--4x5--25-sheets (index)
- Analog Cafe review: 400D renders "red halos around gleaming light points", is "exceptionally fine-grained", has "impressive dynamic range", and inverted scans "tend to render colours with a slight mint colour cast"; notably halation did **not** affect large bright planes like overcast skies in their frames. — https://www.analog.cafe/r/cinestill-400d-film-review-p6iq (index)
- EMULSIVE hands-on: outdoor halation "slightly tamer than 800T… reddish-orange-tinged specular highlights (orange balls)… didn't overwhelm the frame"; grain "nice and controlled… comparable to Kodak Portra 400"; a "slightly flat 'cinematic look'". — https://emulsive.org/articles/film-stock-review-cinestill-400d-by-ryan-gabbard (index)

**Answer to "does it halate the same way?":** Same mechanism and same colour (red/orange, at over-exposed in-focus highlights), but materially weaker/less pervasive in practice — and because 400D is usually shot in daylight at ISO 400 rather than at night at ISO 800, scenes contain fewer dark-background point sources for it to feed on.

### 3. The essential "CineStill look" beyond halation

1. **Tungsten white balance ≈3200K.** 800T is "balanced for exposure with tungsten illumination (3200K)" (Kodak datasheet wording for the underlying VISION3 500T). Under tungsten/practicals colours render neutral; in daylight (≈5500–5600K) it shifts blue/teal unless corrected with an 85/85B filter (and then rated ~EI 400–500 per CineStill's daylight advice). — https://clackcam.com/guides/halation/ (index); https://cinestillfilm.com/collections/wholesale-20/products/800tungsten-c41-36exp-35mm-high-speed-color-negative-135 (opened)
2. **Teal/green shadows + warm highlights — a crossover, not a grade.** Digitising CineStill's published C-41 characteristic curves vs Kodak's ECN-2 curves for the same emulsion: in the mid-tones (±2 stops around grey) C-41 contrast rises **≈+28% in the red layer, +8% green, +18% blue**. Balanced on grey, "the red channel ends up a little too low in the shadows and a little too high in the light tones. You get cool, teal shadows and warm light tones from a neutral subject." — https://offwhitecolor.com/blogs/insights/cinestill-800t-look-halation-film-emulation (opened). Note this contradicts the lazy version of the look: "Teal and orange instead of film. The 800T palette comes from tungsten balance and C-41 response, not from pushing shadows to teal." — https://offwhitecolor.com/blogs/insights/cinestill-800t-look-night-footage (index)
3. **Highlight behaviour: soft, slow roll-off in the familiar lab-scan rendering.** "A lab scanner… turns the negative into a positive with a gentle curve, so the shadows keep their detail and the highlights roll off slowly" (vs an RA-4 print, which is much punchier, with paper contrast almost 3× the negative's). The underlying VISION3 500T is credited by Kodak with "2 stops of extended highlight latitude" (curves: ≥5.8 stops above and 5.2 stops below mid grey, per a datasheet summary). — OFFWHITECOLOR (opened); https://clackcam.com/films/vision3-500t/ (index)
4. **Grain: fine for an 800-speed film, visible in 35mm, part of the look.** Kodak calls VISION3 500T's granularity "exceptionally low" with dye layering that reduces grain in shadows. Shooters: 800T grain is "present and honest for an 800 speed film… finer than pushed Portra 400 at the same effective speed and coarser than Portra 800 at box speed. In 120 it nearly disappears. In 35mm it is part of the look, and it gets more pronounced in the shadows if you underexpose." Pushing increases contrast and grain (CineStill FAQ). — https://brooklynfilmcamera.com/blogs/guides/cinestill-800t-review-the-night-photography-film (index); https://clackcam.com/films/vision3-500t/ (index); CineStill product page (opened)
5. **Muted cinematic colour / gentle contrast, deep but readable shadows, soft skin** — the cinema-stock character carried through C-41: "color is muted and contrast is gentle, with deep but readable shadows. Skin stays soft, and blues and teals dominate the dark areas." — https://theeditingstudio.co/blog/cinestill-800t-lightroom-preset (opened)
6. **Practical recipe translation of the above** (one educator's starting point, full table in §6): WB 3000–3600K, Tint +5; teal shadow grading; warm highlight grading; Grain Amount 25–35 / Size 30 / Roughness 50 for ISO-800 grain. — same source (opened)

### 4. Adobe Lightroom / Camera Raw Glow controls — official documentation

**Where and when (correcting the "2025-era" framing)**
- Camera Raw 18.6, August 2026: Glow added with **three** styles (Diffusion, Bloom, Halation). — https://gregbenzphotography.com/lightroom-acr/adobe-camera-raw-orton-glow/ (opened; dated Aug 26, 2026) and Adobe announcement https://community.adobe.com/announcements-561/camera-raw-v18-6-light-up-your-images-with-glow-create-transparent-cutouts-with-trim-and-view-photo-details-with-the-new-metadata-info-panel-1638849 (index, published 2026-08-27)
- Camera Raw 19.0, November 2026: adds **Motion and Streak** styles + Direction/Softness. — https://helpx.adobe.com/camera-raw/desktop/whats-new/release-notes.html (index)
- Lightroom Classic 16.0 / Lightroom desktop 10.0, **10 November 2026**: Glow arrives in Lightroom (Effects panel, below Grain; also inside masks), with all five styles and ten Adobe "Style: Glow" presets. — https://www.presetpro.com/lightroom-classic-16-new-features/ (index); Adobe Help pages below are "Last updated on Nov 10, 2026".

**What Adobe's official documentation says each control does**

Location: Develop/Edit > **Effects** > Glow section. Dragging **Amount** above zero enables the Style menu and the fine-tune sliders.

| Control | Adobe's exact definition (paraphrased only for length) | Range / default (see note) |
|---|---|---|
| **Amount** (the "Glow" slider) | "Drag the Amount slider to add a soft, dreamy glow effect"; Glow "gives a photo a soft, luminous look by spreading light outward from the highlights and bright light sources… good for dreamy, atmospheric, film-like, or nostalgic edits" | Global **0 to 100, default 0**. In a mask **−100 to +100** |
| **Style** | Dropdown; definitions below | See enum in §5 |
| **Range** | "Set which tones glow. Lower values keep the glow in the brightest highlights; higher values spread it to more tones." (ACR wording: "Sets the tone where Glow is applied, from the brightest highlights to broader tonal ranges") | **0 to 100, default 50** |
| **Spread** | "Control how far the glow reaches from bright areas. Higher values make it wider and softer." | **0 to 100, default 50** |
| **Warmth** | "Make the glow cooler or warmer. **For Halation, it shifts the glow from orange to red**." ACR wording: for Diffusion/Bloom Warmth is a cool-to-warm range; **for Halation it is a yellow-to-red range** | **−100 to +100, default 0** — but for Halation there is **no colour-neutral position**: warmth (yellow→red) is applied at all values |
| **Direction** (Motion/Streak only) | "Set the angle of the light trail" | **−180 to +180, default 0** (positive turns clockwise, per measured teardown) |
| **Softness** (Motion/Streak only) | "Control how soft or diffused the light trail looks" / "how hard or soft the streak edges appear" | **0 to 100, default 50** |

Sources: Adobe Help, Lightroom Classic — https://helpx.adobe.com/lightroom-classic/desktop/process-and-develop-photos/retouch-photos.html (opened, 2026-12-27; "Apply glow effects" section); Adobe Help, Camera Raw — https://helpx.adobe.com/camera-raw/desktop/edit-and-enhance-images/tone-and-color/vignette-grain-effects-camera-raw.html (opened). **Important:** Adobe's Help pages give **no numeric ranges or defaults at all** — the range/default column comes from the measured teardowns in §5 (Photocraft #27269/#28641/#28646 and Greg Benz), which agree with each other and with UI reports (e.g. Warmth −100 blue to +100 orange seen in screen recordings). Benz confirms Warmth default 0 for Diffusion/Bloom and that Halation's Warmth has no neutral position despite sharing the same range.

**The five Style options (Adobe's definitions)**
- **Diffusion:** "Softens the whole image with a dreamy, luminous glow" / "a hazy, film-like softening that spreads across the frame."
- **Bloom:** "Adds a bright glow that spreads outward from highlights" / "a soft, even glow across highlights."
- **Halation:** "**Wraps highlights in a warm red or orange glow, like film halation**" (LrC); ACR: "A colored, retro halo around bright edges and light sources. Suited to neon signs, night scenes, and vintage looks"; Lightroom (cloud): "Adds a colored warm red or orange glow around bright edges and light sources, like film halation. Ideal for neon signs, night scenes, and vintage looks."
- **Motion:** "Stretches the glow in one direction to add a feeling of movement" / streaks extending in one direction from the brightest highlights.
- **Streak:** "Stretches highlight glow in two opposite directions."

Sources: the two Adobe Help pages above (opened), plus https://helpx.adobe.com/lightroom/web/edit-photos/apply-effects/adjust-effects.html (index).

**Does Adobe position Halation as CineStill emulation? No.** Adobe says "like film halation" / "inspired by film" generically and never names CineStill or any film stock in the Help pages, release announcements, or community posts found. The CineStill connection is third-party: e.g. "Halation is a popular effect which adds orange to red light around bright lights, most commonly seen on film with the Remjet layer removed, such as Cinestill 800T." — https://www.stephenknightphotography.com/post/review-glow-effects-in-lightroom (index)

**Other documented behaviour worth knowing for preset-building**
- Only **Amount** is per-mask; **Style, Range, Spread, Warmth (and Direction/Softness) are global and shared across all masks** — changing them in a mask changes them everywhere. Adobe ACR Help (opened, above) and https://focusphotoschool.com/adobe-photoshop-lightroom-classic-image-editing-advanced/additional-image-enhancements/glow-in-adobe-lightroom-classic/ (index)
- Hold **Alt/Option while dragging Range, Spread or Warmth** to see a mask/overlay view of where Glow is being applied. — Greg Benz (opened); Focus Photo School (index)
- Adobe ships **ten Glow presets** under Presets > Premium > **Style: Glow**: Sheer and Dream (Diffusion), Soft Bloom and Strong Bloom (Bloom), **Gentle Aura and Amber Aura (Halation)**, Fast Motion and Slow Motion (Motion), Cinematic Glow and Cinematic Flare (Streak). Their internal numeric values were **not** published anywhere found. — https://www.presetpro.com/lightroom-classic-16-new-features/ (index)
- In the original ACR 18.6 release the default Style was reported as **Diffusion** (see §5 conflict note). — https://www.creative-photographer.com/glow-tool-acr/ (index)

### 5. XMP / Camera Raw settings field names (crs:) for Glow in .xmp presets — CRITICAL SECTION

**Bottom line:** The key names below are **verified from two independent third-party teardowns that parsed/measured real Adobe-written settings files**. They are **not** in any Adobe documentation found. Adobe's official Camera Raw XMP namespace page predates the feature and lists no Glow keys.

**The keys**

In an .xmp preset/sidecar these are properties in the Camera Raw settings namespace (`http://ns.adobe.com/camera-raw-settings/1.0/`, prefix `crs`), i.e. written as `crs:Glow="…"` etc. alongside other develop settings:

| XMP key | UI control | Value format | Range | Default |
|---|---|---|---|---|
| `crs:Glow` | Amount | Integer | 0 to 100 (global); −100 to +100 as a local/mask correction amount | 0 |
| `crs:GlowStyle` | Style | **Integer enum — NOT a string** | 0 = Diffusion, 1 = Bloom, **2 = Halation**, 3 = Motion, 4 = Streak | 0 (Diffusion) — see conflict note |
| `crs:GlowRange` | Range | Integer | 0 to 100 | 50 |
| `crs:GlowSpread` | Spread | Integer | 0 to 100 | 50 |
| `crs:GlowWarmth` | Warmth | Integer | −100 to +100 | 0 |
| `crs:GlowDirection` | Direction (Motion/Streak only) | Integer | −180 to +180 | 0 |
| `crs:GlowDirectionalSoftness` | Softness (Motion/Streak only) | Integer | 0 to 100 | 50 |

**Evidence, key by key**
1. **A real Adobe-written sidecar containing `crs:Glow` exists.** The LrGenius develop-model registry (built by parsing a 28,681-file corpus of Lightroom/Camera Raw XMP) reports: "One new sidecar, **written by the Camera Raw 18.7 engine, carried `crs:Glow`**, the switch of the Glow panel whose **`GlowRange`/`GlowWarmth`/`GlowSpread`/`GlowStyle` rows already existed (unobserved)**; the full sweep failed on it (`UnknownKey Glow`) until it got its own row (global, `Any`, UNKNOWN, **observed in XMP only** so far)." — https://github-wiki-see.page/m/LrGenius/LrGeniusAI/wiki/Dev-Develop-Model (index + opened)
2. **A real settings file with the sub-values:** "A DNG was opened with a settings file beside it that has **`Glow` 0, `GlowRange` 50, `GlowSpread` 50**… **Glow Range and Spread are 50 by default**, and the two glow values do nothing while Glow is 0." The same issue lists all sub-settings by name: "Range, Spread, Warmth, Style, Direction and Softness of Glow." — https://github.com/storytold/photocraft/issues/28641 (opened, published 2026-12-23)
3. **Ranges/defaults measured against the reference application** (Camera Raw filter scripting parameters): "Amount | 0 to 100 | 0; Two more values | 0 to 100 | 50 each; One more value | −100 to +100 | 0; A choice of three | 0, 1, 2 | 0. The last four act only when Amount is above 0." — https://github.com/storytold/photocraft/issues/27269 (index)
4. **GlowStyle enum + Direction/Softness keys measured:** "`GlowStyle` is not stored in the order of the list: **0 Diffusion, 1 Bloom (default), 2 Halation, 3 Motion, 4 Streak**… Direction (**−180 to 180, default 0**, positive turns clockwise) and Softness (**0 to 100, default 50**). The settings are… read from and written to settings files (**`GlowStyle` 3 and 4, `GlowDirection`, `GlowDirectionalSoftness`**)." — https://github.com/storytold/photocraft/issues/28646 (opened, published 2026-12-23)
5. **Independent code-level corroboration of the enum order** (a separate Camera Raw reimplementation): "styles are **0 diffusion, 1 bloom, 2 halation**" and fields `glow` (0–100), `glowStyle`, `glowRange`, `glowSpread`, `glowWarmth`. — https://git.zacharyzhang.com/ZacharyZhang-NY/OmaPhoto/raw/commit/9c0a23ea7ef0c3b8aa6ecb41bf629949cd2cb384/kernels/AdjustPixels.h (index)

**So, for a Halation preset, the Glow block to write is (format inferred — see caveats):**
```xml
crs:Glow="30"
crs:GlowStyle="2"
crs:GlowRange="35"
crs:GlowSpread="40"
crs:GlowWarmth="40"
```
(Style 2 = Halation; Warmth positive moves the halo orange → red. Add `crs:GlowDirection` / `crs:GlowDirectionalSoftness` only for Motion/Streak.)

**Caveats — read before trusting the block above**
- **Adobe has not documented these keys.** Adobe's official "Camera Raw namespace" page lists the crs namespace URI/prefix and older keys (e.g. `crs:VignetteAmount`) but **no Glow keys — it was last updated 2026-03-02, five months before Glow shipped**. — https://developer.adobe.com/xmp/docs/xmp-namespaces/crs (opened)
- **No actual Adobe-written .xmp preset file containing Glow values was retrieved** in this research, so the exact serialisation (attribute vs element form, integer vs real formatting, whether a preset must also carry a newer `crs:ProcessVersion` / `crs:Version` for Glow to be honoured) is **inferred** from (a) the measured scripting-parameter ranges above and (b) the universal crs convention for develop sliders. The key *names*, the *integer-enum* nature of GlowStyle, and the ranges/defaults are the verified parts.
- **Conflict on the GlowStyle default:** Photocraft #27269 measured the style choice default as **0**, and two ACR-era sources say the UI default Style is Diffusion (Creative Photographer; Greg Benz's workflow implies Diffusion is a selectable starting model) — but Photocraft #28646 annotates "**1 Bloom (default)**". This may reflect a change between Camera Raw 18.6/18.7 and Lightroom Classic 16, or an error in one teardown. It does not affect Halation presets, which should always set `crs:GlowStyle="2"` explicitly.
- **Local/mask storage was not verified:** no source found shows the exact XMP structure for a masked (local) Glow amount (presumably a `LocalGlow`-style field inside a correction/mask structure, by analogy with other local sliders, but that name was **not** observed — do not use it without testing). Only the global keys above were observed in real files.
- One ACR-era source calls Halation's third slider "**Color**" rather than Warmth in the UI (shifting yellow-to-red); the stored key is still reported as `GlowWarmth` by the teardowns. — https://www.matiash.com/blog/acr-18-6 (index)

### 6. Published starting-point recipes for CineStill 800T halation

**No numeric recipe from Adobe or from CineStill was found.** Adobe publishes no numbers at all; CineStill publishes no Lightroom guidance. What exists:

**(i) Published CineStill-specific recipe — moderate (the closest thing to an official starting point)**
Lou & Marks Presets, "Lightroom Glow Recipe: CineStill 800T Nighttime Halation" (Dec 2026): Base = a CineStill 800T preset, then **Style: Halation; Amount: 15–35; Range: concentrate on the brightest artificial light sources (i.e. low); Spread: small to medium; Warmth: toward a warm red-orange appearance.** Advice: keep halation concentrated on bright sources, preserve rich shadows, don't warm the whole image, finish with a little film grain. — http://loumarkspresets.com/blogs/lightroom/lightroom-glow-tool (opened)

**(ii) Published strong-look demo values**
A Lightroom Mobile tutorial demo of Halation on a night street scene used **Amount ≈60–70, Range ≈69, Spread ≈69, Warmth ≈39**. Low-authority source (social video summary) — treat as an existence proof of a strong setting, not an educator's recommendation. — https://www.facebook.com/reel/1143218988190383/ (index)

**(iii) Published workflow guidance (no numbers, but consistent across educators)**
Set Style first; temporarily raise Amount to 100 to see where the glow lands, dial Range → Spread → Warmth with Alt/Option held for the overlay view, then **back Amount down**; pull Range **left/low** so only true specular sources (neon tubes, headlights) glow and skin stays clean; keep Spread low for a tight rim rather than street-wide fog; push Warmth right for deeper red; use a negative-Amount mask over faces to remove fringe from skin. — https://gregbenzphotography.com/lightroom-acr/adobe-camera-raw-orton-glow/ (opened); https://www.alexruskman.com/articles/how-to-add-film-halation-in-lightroom (opened, 2026-11-24)

**(iv) Derived starting points (my synthesis from (i)–(iii) — NOT published verbatim anywhere)**

| Look | Style | Amount (Glow) | Range | Spread | Warmth |
|---|---|---|---|---|---|
| **(a) Strong night-neon** | Halation (`GlowStyle=2`) | **55–70** | **50–69** | **55–69** | **+35 to +50** |
| **(b) Cleaner, subtler night** | Halation (`GlowStyle=2`) | **15–25** | **20–35** | **25–40** | **+20 to +40** |

Rationale: (a) brackets demo (ii) while keeping Range at/above the 50 default so neon fields and wet reflections join in; (b) takes the low end of recipe (i) with the low-Range/tight-Spread discipline of (iii), which is what keeps the fringe a thin red ring on lamps only. Warmth in Halation is yellow→red across its whole −100…+100 range, so positive values are the red end; there is no neutral 0 in effect terms.

**(v) Base grade to put under the halation (published starting point, The Editing Studio, 2026-11-18 / updated 2026-12-23)**
White balance **3000–3600K, Tint +5**; Exposure +0.2 to +0.5; Contrast +5 to +10; Highlights **−40** / Whites −15; Shadows +15 / Blacks +15 to +25; Colour Grading shadows **Hue 190–200, Sat 15–20** (teal); highlights **Hue 30–40, Sat 10–15** (warm); HSL Red Sat +10 / Orange Sat −5; Blue Hue −10 / Sat −10; **Grain Amount 25–35, Size 30, Roughness 50**; Luminance NR 10–20. Their halation instruction: "Keep Range low so only the lamps glow, and move Warmth until the ring is red. A thin ring looks like film, a big cloud looks like fog." — https://theeditingstudio.co/blog/cinestill-800t-lightroom-preset (opened)

---

## Could not verify

- **Any 2025 release** of the Glow/Halation feature. All sources date it to Camera Raw 18.6 (Aug 2026) and Lightroom Classic 16.0 (10 Nov 2026). If "Matt" demonstrated it in a 2025-dated context, that context could not be found on the web as of 2026-12-26.
- **Adobe documentation of numeric ranges/defaults for Glow** — Adobe Help defines the controls only in words. Ranges/defaults here are from measured third-party teardowns (which agree with each other).
- **Exact XMP serialisation** of Glow in a real Adobe-written preset .xmp (no sample file retrieved), the required ProcessVersion for Glow to be honoured, and the local/mask Glow field name/structure. Key names, GlowStyle integer enum, ranges and defaults *were* verified from real-file teardowns (§5).
- **GlowStyle default** — conflicting claims: 0/Diffusion (Photocraft #27269 + ACR-era UI reports) vs "1 Bloom (default)" (Photocraft #28646). Unresolved; always set the style explicitly.
- **Internal numeric values of Adobe's own Style: Glow presets** (Gentle Aura, Amber Aura, etc.) — names and style assignments are documented; values are not published.
- **A numeric halation-strength curve for real 800T** (halo radius/intensity vs stops overexposed). Only qualitative exposure-dependence (CineStill, OFFWHITECOLOR) and one modelled geometry estimate (ring onset ≈0.24mm / 0.7% of frame width, single source) were found.
- **Any CineStill-published Lightroom/Glow recipe** — none exists in the sources found; all recipes are third-party preset sellers/educators.
- Some low-credibility pages (e.g. frameandfocal.com) publish very precise-sounding 800T lab numbers (RMS granularity, spectral percentages, named institute reports) that could not be corroborated by Kodak, CineStill, or any second source; they were **excluded** from this report.

## Sources

Topic 1 — film
- CineStill 800T product page (official) — https://cinestillfilm.com/collections/wholesale-20/products/800tungsten-c41-36exp-35mm-high-speed-color-negative-135 — opened 2026-12-27
- CineStill 400Dynamic product page (official) — https://CineStillfilm.com/collections/the-400d-film-family/products/400dynamic-35mm — opened 2026-12-27
- OFFWHITECOLOR, CineStill 800T Look: Halation, C-41 Colour and a Real Film Emulation — https://offwhitecolor.com/blogs/insights/cinestill-800t-look-halation-film-emulation — opened 2026-12-27
- OFFWHITECOLOR, CineStill 800T Look for Video — https://offwhitecolor.com/blogs/insights/cinestill-800t-look-night-footage — index
- Clack, What is halation — https://clackcam.com/guides/halation/ — index
- Clack, Kodak Vision3 500T — https://clackcam.com/films/vision3-500t/ — index
- Prodo Studios, Film halation explained — https://prodostudios.com/en/blog/film-halation-red-glow/ — index
- Brooklyn Film Camera, CineStill 800T Review — https://brooklynfilmcamera.com/blogs/guides/cinestill-800t-review-the-night-photography-film — index
- Brooklyn Film Camera, CineStill 400D Review — https://brooklynfilmcamera.com/blogs/guides/cinestill-400d-review — index
- Blue Moon Camera, CineStill 400D 4x5 listing — https://bluemooncamera.com/shop/product/4260243555040/cinestill-400d-film--4x5--25-sheets — index
- Analog Cafe, CineStill 400D Review — https://www.analog.cafe/r/cinestill-400d-film-review-p6iq — index
- EMULSIVE, CineStill 400D review — https://emulsive.org/articles/film-stock-review-cinestill-400d-by-ryan-gabbard — index
- Kubus Photo, CineStill 800T guide — https://www.kubusphoto.com/blog/cinestill-800t-guide — index

Topic 2 — Adobe Glow
- Adobe Help, Lightroom Classic: Retouch photos (Glow section) — https://helpx.adobe.com/lightroom-classic/desktop/process-and-develop-photos/retouch-photos.html — opened 2026-12-27, page dated Nov 10, 2026
- Adobe Help, Camera Raw: Vignette, grain, and dehaze effects (Glow section) — https://helpx.adobe.com/camera-raw/desktop/edit-and-enhance-images/tone-and-color/vignette-grain-effects-camera-raw.html — opened 2026-12-27
- Adobe Help, Lightroom (web): Adjust Effects — https://helpx.adobe.com/lightroom/web/edit-photos/apply-effects/adjust-effects.html — index
- Adobe Help, Lightroom mobile: Adjust Effects (Glow presets location) — https://helpx.adobe.com/lightroom/mobile/adjust-light-and-color/adjust-effects-in-lightroom-for-mobile.html — index
- Adobe Community, Camera Raw v18.6 announcement — https://community.adobe.com/announcements-561/camera-raw-v18-6-light-up-your-images-with-glow-create-transparent-cutouts-with-trim-and-view-photo-details-with-the-new-metadata-info-panel-1638849 — index
- Adobe Community, Camera Raw 19.0 (Motion/Streak) — https://community.adobe.com/announcements-561/adobe-camera-raw-19-0-is-here-motion-and-streak-glow-virtual-copies-and-batch-generative-remove-1653739 — index
- Adobe Camera Raw release notes — https://helpx.adobe.com/camera-raw/desktop/whats-new/release-notes.html — index
- Greg Benz, NEW in ACR v18.6: Glow — https://gregbenzphotography.com/lightroom-acr/adobe-camera-raw-orton-glow/ — opened 2026-12-27
- Greg Benz, What's new in Lightroom Classic 16 — https://gregbenzphotography.com/lightroom-acr/whats-new-in-lightroom-classic-16-for-landscape-photography/ — index
- Focus Photo School, How To Use Glow in Lightroom Classic — https://focusphotoschool.com/adobe-photoshop-lightroom-classic-image-editing-advanced/additional-image-enhancements/glow-in-adobe-lightroom-classic/ — index
- Creative Photographer, How To Use The New Glow Tool In ACR — https://www.creative-photographer.com/glow-tool-acr/ — index
- Brian Matiash, ACR 18.6 Glow — https://www.matiash.com/blog/acr-18-6 — index
- PresetPro, Lightroom Classic 16: Every New Feature (ten Glow presets) — https://www.presetpro.com/lightroom-classic-16-new-features/ — index
- Stephen Knight Photography, Review: Glow Effects in Lightroom — https://www.stephenknightphotography.com/post/review-glow-effects-in-lightroom — index

XMP keys
- Adobe Developer, Camera Raw (crs) namespace — https://developer.adobe.com/xmp/docs/xmp-namespaces/crs — opened 2026-12-27 (last updated 2026-03-02; no Glow keys)
- LrGenius, Dev Develop Model wiki (crs:Glow observed in a Camera Raw 18.7 sidecar) — https://github-wiki-see.page/m/LrGenius/LrGeniusAI/wiki/Dev-Develop-Model — opened/index
- Photocraft issue #28641 (real settings file: Glow/GlowRange/GlowSpread, defaults) — https://github.com/storytold/photocraft/issues/28641 — opened 2026-12-27
- Photocraft issue #28646 (GlowStyle enum, GlowDirection, GlowDirectionalSoftness) — https://github.com/storytold/photocraft/issues/28646 — opened 2026-12-27
- Photocraft issue #27269 (measured ranges/defaults) — https://github.com/storytold/photocraft/issues/27269 — index
- OmaPhoto AdjustPixels.h (style enum 0/1/2 corroboration) — https://git.zacharyzhang.com/ZacharyZhang-NY/OmaPhoto/raw/commit/9c0a23ea7ef0c3b8aa6ecb41bf629949cd2cb384/kernels/AdjustPixels.h — index

Recipes
- Lou & Marks Presets, Lightroom Glow Tool (CineStill 800T recipe, Amount 15–35) — http://loumarkspresets.com/blogs/lightroom/lightroom-glow-tool — opened 2026-12-27
- Alex Ruskman, How to Add Film Halation in Lightroom — https://www.alexruskman.com/articles/how-to-add-film-halation-in-lightroom — opened 2026-12-27
- The Editing Studio, CineStill 800T Look in Lightroom (base grade table) — https://theeditingstudio.co/blog/cinestill-800t-lightroom-preset — opened 2026-12-27
- Facebook reel, Lightroom Mobile Halation demo (Amount 60–70 / Range 69 / Spread 69 / Warmth 39) — https://www.facebook.com/reel/1143218988190383/ — index, low authority
