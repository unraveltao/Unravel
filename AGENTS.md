# Working with Unravel

<!-- Modified for Unravel: native .u source and independent compiler name. -->

Unravel currently inherits the Rust-like Rattle language whose contracts and proofs are written in AnTT, a proof assistant. Neither is Rust, Lean or Agda, so read the matching skill before you write any.

| To write | Read |
|---|---|
| Rattle code, contracts or proofs (`.u` or legacy `.rt` files, `specs/`, `proofs/`) | [skills/rattle/SKILL.md](skills/rattle/SKILL.md), then the one below |
| AnTT definitions or proofs (`.antt` files) | [skills/antt/SKILL.md](skills/antt/SKILL.md) |

The compiler has to be [built from source](rattle/README.md#building-from-source) first, which takes hours. Check for `rattle/build/unravel` before you start that. For a core-only smoke test, see [UNRAVEL.md](UNRAVEL.md).

## Visual identity

For all new or updated user-facing Unravel visuals (documentation, website,
editor integrations, application icons, release graphics), read [BRAND.md](BRAND.md)
first and use the approved assets in [assets/brand/](assets/brand/).
Use the black mark on light surfaces and the white mark on dark surfaces.
Do not redraw, recolor, stretch, or modify the logo or wordmark; changes to the
master assets or brand rules require explicit maintainer approval. Check both
light and dark appearance and small-size legibility when changing a visual
surface. Preserve upstream attribution and component-specific identities.
