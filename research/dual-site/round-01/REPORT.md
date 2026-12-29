# Round 01 — Research baseline and independent review

Date: 2026-12-29. **Partial acceptance of scoped experiments, not an integrated language candidate.** All tracks used the same frozen synthetic oracle (177 rows, SHA-256 `0537cadc8a0ef065e6b991dbeadca56759181f543031417fac4eec9ec25389bc`). Independent recomputation confirms 83 overflowing pairs and 94 non-overflow pairs.

## A — Blood performance (#12)

Blood 0.0.25 #e480e909, executable SHA-256 `1b4f8035447afe307ce1c48239579948ddab8b0014e09f44661e7eafd63192de`; Rust 1.99.0-nightly d453bdd8f. Single logical CPU, local WSL, isolated Blood stores. Cold means new compiler store, not cold OS cache. Single observation per state; these are descriptive, not statistically adequate. Both normal binaries returned 0 for the 177 embedded assertions; the max-1 mutation returned 14 at the expected first mismatch (1, 4294967295), proving the smoke test can observe a wrong result. Coordinator checked source assertions against CSV (177/177), all 13 process exit/time receipts, and source/result hashes.

| Operation | Time (ms) | Peak RSS (KiB) | Exit |
|---|---:|---:|---:|
| Blood check, new store | 429.701 | 95156 | 0 |
| Blood check, unchanged warm store | 18.585 | 24984 | 0 |
| Blood check, equivalent body edit | 24.473 | 44948 | 0 |
| Blood check, revert | 15.656 | 44756 | 0 |
| Blood build -opt 2, new store | 2249.635 | 201080 | 0 |
| Blood build -opt 2, warm no-op | 70.765 | 74444 | 0 |
| Rust batch build -C opt-level=2 | 218.228 | 100832 | 0 |

Blood valid and warm executable digests both `93cbe2cd8c1300f3c4054272f7ee7d9004d084609e77cd7aada894c54125b1d7`. Source assertions may be optimized; these runs do **not** measure runtime throughput. Unravel same-fixture baseline and repeated dependency graph comparison remain follow-up work. Exact retained result SHA-256: `a935ae87710a7d06ef53e97e99ac66cd30871dae85a67dd992e5c373afef35bb`.

Reproduction: copy only package.blood and main.blood into a disposable package (the variant files deliberately duplicate names; do not include them simultaneously). Run `taskset -c 0 blood --db <new-store> check`, repeat the same store; replace only main.blood with equivalent-edit.blood and revert. Separately run `blood --db <new-build-store> build --opt 2 -o <out>` twice, repeat with isolated mutant.blood as the main file. Run outputs inside a read-only sandbox. Compile main.rs separately with `rustc -C opt-level=2 -C overflow-checks=yes main.rs -o <out>`. Keep output and mode distinct. Full benchmark requires repetitions, equivalent optimization and a nonconstant workload.

## B — Mathematical specification and implementation branch (#13)

Existing AnTT version 0.0.0, kernel build src-1cdaee743…/bid-d66dd4fb…, checker SHA-256 `2bbd534247daf59257c2c56f8f475aa5e0343533e15f7792142278eb25c88870`. Standard library and checker/toolchain are trusted. First proof defines `sat cap a b = min (a+b) cap`, proves low/high cases and bounded result. Actual accepted, 4/4 declarations kernel_checked, no holes/unadmitted dependencies/extra assumed axioms/native extension/on_trust. False and missing-proof controls rejected:user (exit 1), correct exit 0. The coordinator independently reran all three from disposable copies with no cache, 3/3 expected verdicts; mathematical definition source SHA `fac977f62083450e231b39b6d280af5338c4dd31493ec3e3b60582eec1b16a92`.

Follow-up accepted: `candidate cap a b = ite (dec_le a (cap - b)) (a+b) cap`, equivalent to min under a,b<=cap. 5/5 kernel_checked, exit0, false+absent controls exit1. Coordinator inspected actual returned reports/digests. Source `93620c2bcef3f04a927564881ab2f697166817c9efbc62837b33ee11da351571`, report `5d36d1e456ad0fe268065084ee8bc789864a82a5571da5bec089ba580b2a72e4`. This bridges the *mathematical branch algorithm*, not source compiler correctness or executable proof. The earlier incorrect source/import files are included as historical negative attempts; do not confuse them with final sources.

Reproduction: each proof subdirectory needs a local `antt-project.json` using `{"name":"satproof","src":".","mounts":{"std":"<pinned AnTT standard library path>"}}` for specification, name `branchproof` for branch-equivalence. Run `antt report --no-cache --process-memory 1024MiB ValidV4.antt` or `EquivalentV2.antt`, separately False.antt and Absent.antt. Check verdict, each kernel_checked boolean, trust and actual process exit; exclude initial setup errors from passing negative controls. AnTT alone is not independent verification of the hardware/compiler.

## C — Binary semantic equivalence (#14)

GCC 15.2.0, GNU ld 2.46, Zword 0.2.6, Z3 4.13.4.0. Self-authored ELF SHA `3d7371a18190aeb0e2d9f5e5368117ff2cc61194c14d3732f253018619debb9c`; candidate ELF `c723202421efe7bccd6169af143ccafdcef3f41789361ca9d0692b7191ea3407`. Original saturating-add instruction bytes `89f801f0baffffffff0f42c2c3`. Zword returned complete/exit0. Exact whitelist for return-value semantics: MOV, ADD, MOV, CMOVC, RET under the stated calling convention, with a hand-modeled bit-sliced addition and carry. Z3 actual UNSAT machine vs recovered expression (0.115s), UNSAT machine vs 33-bit mathematical oracle (0.034s); SAT mutant (0.033s). Solver witness 2055209600 + 2239759875: correct 4294967295, mutant 2179, independently observed in both native implementations. Native original and recovered 177/177, wrapping mutant mismatches 83/177. Unsupported IMUL case explicitly Unknown/NOT_RUN. Actual coordinator readback: 45/45 evidence-manifest entries, 177 ordered rows matched the oracle, exact 83 mutant mismatches. Worker solver proof blobs are solver-generated, not checked by an independent formal kernel. No claims about arbitrary binaries, memory, all machine state, or compiler semantics.

Reproduction in disposable directory using the published source: `gcc -c -o fixture.o fixture.S`; `ld -shared -nostdlib -z noexecstack -o fixture.so fixture.o`; `objcopy --dump-section .text=text.bin fixture.so`; `zword decompile fixture.so sat_add32 --detail full --evidence --store <isolated-store>` save JSON as sat_add32.stdout. `gcc -shared -nostdlib -fPIC -O2 -Wall -Werror -o candidate.so candidate.c`. Copy frozen CSV. The provided solver script assumes a read-only /input mount with those files, /solver containing the pinned Python Z3 package, and disposable writable /output; launch under isolated bwrap with no network, then verify actual statuses and hashes. The script rejects different machine bytes rather than guessing semantics. Proof output/raw logs remain in private evidence storage. Solver result SHA `d7c91c6639ddae9f5b5fa4574b16d4027421ae42cfbb5b156db690c39c8b2f2a`.

## Stage disposition and next iteration

- A: test oracle and smoke PASS, initial cold/warm measurement observed; causal speed advantage, scale, end-to-end throughput UNKNOWN. Next test cache invalidation across dependencies; stale result and signature break must fail closed.
- B: scoped mathematical theorems and negative/missing controls PASS; source-to-binary and wider trusted base UNKNOWN. Next bind accepted proof to exact source and expected executable evidence.
- C: return-only equivalence under explicit whitelist PASS within model, unknown controls correctly unverified; x86-model integration and independent kernel check NOT_RUN. Next perturbed bytes and stale digest rejection, map supported semantics to formal x86 model.
- All work used existing tools, no new paid provider, no changes to main; independent same-site coordinator checks, not a two-site Claude/Astra acceptance. Server toolchain and approved model access remain blockers. No automatic promotion.
