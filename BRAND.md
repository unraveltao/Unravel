# Unravel visual identity

Version: 1.0 · Approved concept: B2-2 · 2026-12-28

The interwoven geometric U is the approved Unravel mark. This identity is monochrome and is the single source of truth for Unravel-facing visuals in this repository.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/assets/svg/unravel-horizontal-white.svg">
  <img alt="UNRAVEL" src="assets/brand/assets/svg/unravel-horizontal-black.svg" width="420">
</picture>

## Assets

- [SVG masters](assets/brand/assets/svg/): symbol, wordmark, horizontal and stacked lockups (black and white). Wordmarks are outlined paths; no font dependency.
- [Transparent PNGs](assets/brand/assets/png/): symbol at 512 and 1024 px; all other forms at 1200 and 2400 px widths.
- [ICO files](assets/brand/assets/ico/): black and white transparent versions plus contrasting solid-background versions; each contains 16, 24, 32, 48, 64, 128 and 256 px.
- [Positive and negative previews](assets/brand/preview/): background-specific illustration, not production transparency.
- [Full visual guidelines (HTML)](assets/brand/BRAND.html): download and open locally for the original approved preview and usage guide.

## Usage rules

- Use **#000000** on light backgrounds and **#FFFFFF** on dark backgrounds; use a solid contrasting surface on busy backgrounds.
- Horizontal lockup is the default; stacked lockup for centered compositions; symbol for app icons and favicons; standalone wordmark only where context is clear.
- Keep the wordmark uppercase **UNRAVEL**. Use the provided vector paths, never recreate the lettering by typing it in another font.
- Maintain the lockup geometry and proportions. Leave clear space of at least one quarter of the visible symbol height around the artwork.
- Initial minimum-size recommendations: visible symbol height 24 CSS px, horizontal lockup width 160 CSS px, stacked lockup width 120 CSS px. The 16 px ICO is a compatibility size; fine details may be lost. Check at actual display sizes.
- No stretching, rotation, skewing, arbitrary recoloring, strokes, shadows, gradients, textures, or edits to the mark or wordmark. Do not use screenshots of previews as production artwork.
- For new sub-brand lockups or master-asset changes, obtain explicit maintainer approval. Keep upstream attribution and component-specific identity intact.

## Developer acceptance

For visual changes, reference the canonical assets, verify the light and dark variants, and inspect contrast, spacing and small-size legibility. Use repository-relative asset references where possible. Report any unsupported constraints rather than silently replacing the mark.

The supplied master is vector-traced from the approved concept, not a manually rebuilt geometric grid. Minimum sizes and clear space are initial guidelines; trademark clearance, print proofs and cross-platform visual testing remain outstanding. Existing project and upstream license/notice files are unchanged.
