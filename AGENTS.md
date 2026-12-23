# Working with Unravel

<!-- Modified for Unravel: native .u source and independent compiler name. -->

Unravel currently inherits the Rust-like Rattle language whose contracts and proofs are written in AnTT, a proof assistant. Neither is Rust, Lean or Agda, so read the matching skill before you write any.

| To write | Read |
|---|---|
| Rattle code, contracts or proofs (`.u` or legacy `.rt` files, `specs/`, `proofs/`) | [skills/rattle/SKILL.md](skills/rattle/SKILL.md), then the one below |
| AnTT definitions or proofs (`.antt` files) | [skills/antt/SKILL.md](skills/antt/SKILL.md) |

The compiler has to be [built from source](rattle/README.md#building-from-source) first, which takes hours. Check for `rattle/build/unravel` before you start that. For a core-only smoke test, see [UNRAVEL.md](UNRAVEL.md).
