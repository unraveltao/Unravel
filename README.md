# Unravel

**Beyond Code. Into Proof.**

<img alt="UNRAVEL" src="assets/brand/assets/svg/unravel-horizontal-black.svg#gh-light-mode-only" width="360">
<img alt="UNRAVEL" src="assets/brand/assets/svg/unravel-horizontal-white.svg#gh-dark-mode-only" width="360">

[Brand guidelines and assets](BRAND.md)

<!-- Modified for Unravel. The original Rattle documentation is linked below. -->

Unravel is an experimental systems language for people and AI agents working
on the same code. A program lives in `.u` files. Functions can state what
their callers must supply and what the implementation promises in return.
The editor helps you inspect those claims. A separate proof build checks them.

> [!WARNING]
> The toolchain is experimental and has not been security audited. Use trusted
> inputs only. Fast builds skip proofs, including safety guarantees.

## Try Unravel

On x86-64 Linux or Ubuntu under WSL2, follow the [source build guide](UNRAVEL.md)
to obtain the full compiler. Then run this command from the checkout root.

```sh
bash examples/hello-world/run.sh
```

[Hello World](examples/hello-world/main.u) prints `Hello, world!`.

```rust
#[unconfined]
fn main() {
    println!("Hello, world!");
}
```

Open the same file in [Zed](editors/zed/README.md) and click the triangle
next to `fn main`. The [Unravel language server](editors/lsp/README.md) offers
completion, hover, definition lookup and compiler diagnostics. The Zed package
is installed locally from source.

## State the contract

This [two-file example](rattle/examples/unravel_verified/src/main.u) calls
[`increment`](rattle/examples/unravel_verified/src/math.u) with 41.

```rust
#[total]
pub fn increment(value: u8) -> u8
    requires { value < 255 }
    ensures { result ≡ value + 1 }
{
    value + 1
}
```

The precondition excludes overflow. The postcondition says exactly how the
result relates to the input. The [negative example](rattle/examples/unravel_rejected/src/main.u)
returns 42 while promising 43. Its proof must fail on that goal. See the
[verification commands and observed results](UNRAVEL.md#complete-compiler-and-verification).

## Building our own compiler

The default [manual build](.github/workflows/unravel-toolchain.yml) starts
from source without a prebuilt Rattle or Unravel compiler. Cargo builds
AnTT, which runs a reference compiler. The resulting compiler then rebuilds itself.
We compare the last two optimized executables byte for byte. An optional
seed mode shortens the process and introduces an additional trust assumption.

Our next self-hosting milestone is to build the compiler from native `.u`
sources and reproduce its output from a clean checkout. We will keep the
existing source bootstrap as a reference during migration.
The compiler currently includes legacy `.rt` source. Rust, AnTT, the build
tools and external libraries are still dependencies. Matching builds establish
reproducibility for that run. They do not prove compiler correctness.

## Project map

| Area | Entry point |
| --- | --- |
| Native examples | [Hello World](examples/hello-world/) · [Modules](examples/unravel-first/) |
| Editor tools | [Language server](editors/lsp/) · [Zed](editors/zed/) |
| Compiler and standard library | [Compiler](rattle/compiler/) · [Library](rattle/library/) |
| Proof system | [AnTT](antt/README.md) · [Threat model](rattle/docs/THREAT_MODEL.md) |
| Execution model | [x86 and Linux](x86-model/README.md) |

## Origins and license

Unravel started from [Anthropic's Rattle research preview](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
This repository retains the original history, component names, proof namespaces
and [research acknowledgments](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/README.md#acknowledgments).
Unravel is developed independently of Anthropic.

Original Rattle code and documentation copyright 2026 Anthropic PBC.
See [Apache License 2.0](LICENSE), [NOTICE](NOTICE) and component-specific
licenses and notices for attribution and exceptions.
