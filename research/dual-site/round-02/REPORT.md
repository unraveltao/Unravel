# Stage 1 checkpoint — two research iterations

2026-12-29. Independent local coordinator evidence review under compiler-verification / evidence-review guidance; no integrated candidate, no main modification, no merge/release, no new Claude/Astra provider calls or paid service. The intended two-site model-based review is **not yet available**: the server lacks the matching candidate toolchain and the exact reviewer/developer route. These are genuine isolated local research experiments, not a substitute claim.

Shared [177-pair oracle](../round-01/saturating-add-u32.csv), SHA-256 `0537cadc8a0ef065e6b991dbeadca56759181f543031417fac4eec9ec25389bc`. [Round 1 measured baseline and source artifacts](../round-01/REPORT.md).

## A — Cache and dependency invalidation (#12)

Blood 0.0.25, pinned binary as in R1; same package, 16 source/config files, 12-stage qualified dependency chain. Five independent repetitions with one logical CPU; new isolated stores vs retained stores, not cold OS caches. Recheck body, dependency, signature, revert, no-op and deliberate semantic fault. Coordinator recomputed **65/65** gates, **185/185** process exit receipts, **30/30** matched warm/fresh exit pairs and **25/25** successful binaries identical. Fresh and warm output/version provenance matters.

| Change | Fresh check → warm check (ms, median n=5) | Fresh build → warm build (ms) |
|---|---:|---:|
| No edit | 210.68 → 16.27 | 2175.77 → 25.74 |
| Equivalent body | 186.27 → 21.55 | 2189.76 → 156.96 |
| Wrong semantic mutation | 186.87 → 22.68 | 2154.92 → 148.85 |
| Dependency redirection | 200.50 → 27.02 | 2243.63 → 231.77 |
| Revert | 208.55 → 22.23 | 2204.71 → 210.45 |
| Invalid signature, rejected | 134.83 → 29.19 | 116.34 → 47.83 |

**Critical observed behavior:** after invalid arity, 5/5 warm builds rejected with exit1 but preserved the old binary SHA AND mtime; 5/5 fresh failed builds had no executable. Harness never ran old outputs and verified the exact rejection. This is a conventional CLI behavior, not necessarily a Blood bug. It is a required fail-closed condition for the acceptance/cache design. All five wrong-semantics builds also returned expected negative runtime exit14 in both arms. Report SHA `28e4e82785e80cc2ae9d2505b80d68176d4b24af5d68e6c5793457eae8f6777d`, gates `f74093e68d6af2c816947c00a2cc0e178dae708496c3a5a84bb8f539dad8f999`, receipts `7bb54a9a8d50c2e86f3ee3cc006c0f049a1c764497571999f3af9bd297d7b157`.

Reproduction: copy the [baseline package](a-performance/baseline) into a disposable working directory. For each of five independent repetitions, create fresh check/build stores and separate output locations. For no-op check and build keep same warm stores; for body, mutant, dependency redirect and signature break copy the corresponding file in [variants](a-performance/variants) over the matching baseline file (restore baseline before each variant), use the same warm stores from that repetition; also run same source with independently fresh stores and output. Isolate native execution, compare each exit and executable digest; never run an output from a failed build. Revert from the original baseline files. Commands follow R1. Scope: one package, not an interpackage benchmark, no runtime-throughput claim.

Independent Unravel opt5 common-fixture control: compiler SHA-256 `eefa17d31689fd1e4de990847b70a2d8adbcdd76364fc7d4b05673540768b451`. Coordinator freshly built default unproved mode, valid 177 assertions exit0 and max-1 mutant exit14, both build exit0 (0.44606/0.46893s). Existing Rust/Blood and Unravel optimization modes differ; do not rank those compilers from these measurements. Unravel source SHA valid `4e40dc1edd2e7f1dc794dda3fa3360345bac5713e5fd5878d545530e4154eda5`, mutant `d977931d21df615f9891c132f61b1397469b84992ac0718c143be5dae1b8dfa8`. Proof state UNPROVED.

## B — Mathematical branch implementation proof (#13)

AnTT formally accepted the parameterized saturated-add spec (4/4 kernel_checked; coordinator independent repeat 3/3 accepted/rejected controls). Follow-up implementation-branch theorem (exact sources in [round-01/b-proof/branch-equivalence](../round-01/b-proof/branch-equivalence)) proves `candidate cap a b = ite (dec_le a (cap - b)) (a+b) cap` equals `min (a+b) cap` for a,b<=cap in natural numbers. Actual exit0, accepted, five declarations kernel_checked with clean trust, no extra user axioms, no holes or native extensions; false proposition and missing definition rejected with exit1. Coordinator confirmed exact source and report SHA and inspected actual JSON. ValidV2 source `93620c2bcef3f04a927564881ab2f697166817c9efbc62837b33ee11da351571`, report `5d36d1e456ad0fe268065084ee8bc789864a82a5571da5bec089ba580b2a72e4`. This covers all mathematically admissible u32 inputs rather than 177 sampled values; it is not yet a verified compilation theorem for the actual executable.

## C — Byte-bound validation and wrong-code controls (#14)

R1 original byte identity preserved; one harmless self-authored test opcode changes CMOVC to CMOVNC, flipping the carry selection. Original and modified ELF are both successfully decompiled and marked complete by Zword; the recovered conditions differ. Identity extractor maps ELF executable PT_LOAD to function bytes; **9/9** expected guards: stale binary digest rejected; new or spoofed metadata with unsupported bytes yields UNKNOWN; reused stale certificate, wrong function boundary and modified claim rejected. Binding OK is *not* proof validation. Three solver checks match: manually translated x86-model carry vs independent ripple UNSAT; flipped machine vs recovered expression UNSAT; flipped machine vs mathematical spec SAT. Coordinator independently reconciled all 177 rows: original 177/177; flipped machine matches explicit flipped model 177/177; differs from correct oracle 171/177. Witness (4116085031,349132505) gives 4294967295 correct vs 170250240 flipped. Actual solver/bwrap exit0, two generated compressed proofs, no independent kernel verification. R2 result SHA `999ffcb97f8f5375564ef01ec4e4104a068da89dad37d202eda4967ac0edbd46`; evidence manifest `a693652a2ce6c68bb6b3256df8b4d98aacb92d39d882456a8f81c839f28602b3`.

Source map: 21 pinned source blob/line spans at public baseline e217a350; Lean Decoder/Encodable decodeBytes, opcode maps, carry condition via Decode/Field, Arith/Scalar addFlags/cond, zero extension in ReadWrite, RET stack/CET/fault conditions; matching AnTT definitions located. This is source inspection only. Next bridge actual verified ELF bytes through formal decoder and Instr.run to RAX projection before RET; if claiming RET behavior, include stack/shadow and faults.

Reproduction: [changed assembly and verifier](c-binary) supplement the R1 C instructions. Assemble/link flip-cmov.S to flip-cmov.so as in R1, extract .text to flip-cmov.text, independently Zword-decompile and save zword-flip.stdout, copy shared CSV as oracle.csv. Mount preserved R1 artifacts read-only as /r1, R2 inputs as /input, pinned Z3 package as /solver, new disposable /output, run identity-verify.py in isolated bwrap. Do not reuse generated proof on mismatched bytes/claim. Controls outside whitelist MUST NOT be verified.

## Proposed integrated experiment (not yet implemented)

A single proof-aware incremental build receipt should bind exact source/dependency fingerprints, compiler/toolchain/flags, proof statement and proof artifact, emitted artifact and function bytes. Invalidate dependents precisely after changes; do not execute or publish stale output even when a compiler leaves it on disk; separate build exit, proof verdict and binary semantic check. Start as an isolated harness, not feature changes in the compiler. Cold vs warm comparisons must have the same semantics and proof status; negative/wrong-byte/stale-proof cases must fail closed, unknown must remain unknown. Run locally and on the server if the same fixed toolchain is available; do not claim dual-site acceptance otherwise.
