# Graphify dependency cross-check — bounded preflight (2026-12-29)

Relates to #12, #13 and #14. Extends the frozen [R02 Blood fixture](../../round-02/a-performance/baseline), not a replacement compiler dependency oracle. This is a **partial experiment, NOT accepted for integration**.

## Executed local preflight

- Graphify-Labs/graphify pinned ref `1ecd1cd3829bd02332ef0f11e3ea66ded9602560`, package graphifyy 0.9.137, Apache-2.0. Installed optional Blood Tree-sitter grammar was absent; this run exercised the existing regex fallback. Native extraction used the same R02 12-stage Blood package (16 files). Independently authored expected edges were sealed before extraction; the coordinator subsequently derived all 15 symbols and 14 unique qualified call edges from the fixture source using a separate check. The repeated 177 call sites in main collapse to one unique caller/callee edge.
- Actual native graph: 47 nodes, 31 `contains` edges, 15/15 function symbols; **0 call edges**, 14/14 expected calls missing, call recall 0%, precision undefined (no predicted calls). No claim about the optional grammar, other projects, later versions, or actual compiler invalidation correctness. Graphify's explicit call-filtered affected queries yield zero hits at depths 2,12,13 on this extracted graph.
- The exact pinned `CODE_EXTENSIONS` contains Blood/Rust but not Unravel `.u` or AnTT `.antt`. A dispatch negative control copied a small Blood source under a `.u` filename: no extractor, 0 nodes/0 edges. **This tests extension dispatch only, not valid Unravel semantics**; native Unravel graph extraction is unsupported, NOT_RUN.
- Original extraction receipt SHA-256 and the independent expected checksum are in [preflight-summary.json](preflight-summary.json). [Native graph](native-blood-graph.json) preserves the actual extracted node and edge records, with only source-list absolute paths removed. [Unsupported dispatch](unsupported-dispatch.json) is similarly sanitized.

## Actual imported-edge traversal controls

This second lane uses Graphify's **actual** `affected_nodes` on manually supplied graphs with caller → dependency edges, and an independently computed complete reverse-reachability reference. It tests graph traversal, **not extraction**. Default depth 2 returns only 3 of 14 impacts even on the healthy chain; explicit depth 13 reaches all 14. The graph cannot check its own missing or stale edges.

| Control | Expected full affected | Actual Graphify | Missing | Extra |
|---|---:|---:|---:|---:|
| Baseline | 14 | 14 | 0 | 0 |
| Missing stage5 → stage4 | 8 | 0 | 8 | 0 |
| Spurious alt → stage4 | 8 | 9 | 0 | 1 |
| Reversed stage5 → stage4 | 8 | 0 | 8 | 0 |
| Stale graph after stage5 redirects to alt | 0 | 8 | 0 | 8 |

The independent oracle exposes 4/4 injected differences; it is not Graphify self-validation. Raw, machine-readable direct edges and expected/actual affected sets are in [synthetic-reachability.json](synthetic-reachability.json). The independent coordinator recomputed both graph traversal and reference sets and replayed all five actual Graphify controls (exit 0) with [replay-imported.py](replay-imported.py). To reproduce in an existing exact-version Python environment, run `python replay-imported.py synthetic-reachability.json`. This uses the pinned Graphify implementation and disables Python socket networking; it does not invoke a model or compile a project. Native extraction reproduction uses the existing fixed R02 baseline paths, `graphify.extract.extract(paths, cache_root=isolated_cache, root=baseline, parallel=False, max_workers=1)`; preserve the fallback configuration and do not count contains edges as calls.

One local pilot: extraction + unsupported dispatch + affected control wall 0.4992 s (outer 1.603 s), imported traversal outer wall 0.4010 s; its Windows process peak working set 38,735,872 bytes. Not matched five-repetition cold/warm performance evidence, not a speedup claim. No model tokens in deterministic extraction. Full proof/build/test invalidation, cache soundness and proof of extraction completeness NOT_RUN.

## Server and compiler scope

Read-only server preflight found no Graphify, no networkx/numpy/tree-sitter/rapidfuzz or corresponding ready wheel cache and no pip in default Python. No install/paid service or server Graphify run. No verified project-specific Claude write/allowance route; no substitution. Existing Unravel CLI offers incremental/watch and MIR commands, not complete query DAG export. The pinned [query keys](https://github.com/unraveltao/Unravel/blob/0075c51287f0333c0287a4be68f4db3716a7dbcf/rattle/compiler/driver/src/query.u) and resolver include interface, ownership, layout and imported dependencies beyond calls. [REFERENCE.md](https://github.com/unraveltao/Unravel/blob/0075c51287f0333c0287a4be68f4db3716a7dbcf/rattle/docs/REFERENCE.md) documents that incremental development checks produce no verdict, patched executable bytes differ, and some trait-only changes require restarting. A same-IR export is not an independent oracle for missing dependencies.

## Decision

Retain Graphify as a possible navigation/diagnostic aid; **do not introduce it into the trusted invalidation path**. Next one bounded question: export typed compiler-observed dependencies with revision/toolchain/proof identity and compare a separately implemented source/semantic oracle on a small actual Unravel fixture. Unknown edges must conservatively revalidate; compare clean vs incremental outputs, real proof verdict and full regression, with seeded missing/stale/cycle controls before any speed claim. It is unnecessary to install a full server Graphify solely for unsupported .u extraction. Local Astra acceptance is BLOCKED: one specifically authorized Codex CLI invocation requested exact GPT-6.3 Astra, medium, default/standard. The authenticated CLI emitted a thread/turn start but WebSocket connection refused (10061) and HTTPS fallback could not connect; the wrapper stopped at 120.34 s, exit1, no completed response or usage receipt. No substitute model retried. The deterministic evidence above is not Astra review, formal proof or cross-site acceptance. No main modification, auto-merge, release, or CI triggered.
