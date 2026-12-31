# Unravel Benchmark V0.1

**Status:** proposed; source inventory checked, current execution NOT_RUN. No new numerical baseline claimed.
**Source snapshot:** `0075c51287f0333c0287a4be68f4db3716a7dbcf`; historical fixtures retain their own immutable refs in [cases.json](cases.json).

## Goal

One stable measuring stick, not a new benchmark engine. Reuse existing Rattle/AnTT gates, experiment fixtures and measurement tools. Keep developer-preview acceptance (#10) distinct from research (#12–#14). No aggregate language score; faster wrong code or weaker proof is not progress. No compiler, installed toolchain, CI or main-branch changes.

## Fixed case registry

[cases.json](cases.json) is authoritative for IDs, pinned sources, expected results, metrics and profiles. READY_SOURCE / READY_PINNED_RESEARCH means the referenced assets exist, not a current passing execution. Changing inputs, semantics, expected outputs or measurement boundaries requires a case revision and a new baseline.

| ID | Workload | Level |
|---|---|---|
| C01 | Reference-stage smoke | L1 |
| C02 | Native positive/negative verification | L1 |
| C03 | Compiler/module regression | L1 |
| C04 | AnTT correctness gate | L1 |
| C05 | Frozen native arithmetic oracle and wrong-output control | L1 |
| P01 | Dependency cache full vs incremental | L2 |
| P02 | AnTT evaluator fixed microcases | L2 |
| P03 | AnTT realistic proof workload | L2 |
| P04 | Mathematical proof and negative controls | L2 |
| X01 | Full source bootstrap and reproducibility | L3 |
| X02 | Cross-prover performance | L3 |
| X03 | Binary semantic equivalence | L3 |
| X04 | Stale artifact receipt control | L3 |
| X05 | Parcel fault comparison and runtime throughput | L3 (pending) |

L1 runs relevant correctness gates once per candidate handoff: record each selected or NOT_RUN case and why. C01 is a smoke test, not replacement for C02. C04 must obey upstream gate scope. L2 runs only at a release/benchmark checkpoint or material performance change, after corresponding L1 pass on the same revision and proof mode. L3 requires an explicit approved hypothesis or release prerequisite, not an endlessly expanding list.

## Unified metrics

| Field | Definition |
|---|---|
| wall_ms | Monotonic elapsed time, ms; record stage boundaries, n, median, min–max |
| check_wall_ms / build_wall_ms / proof_wall_ms | Separate check, compile/link and proof; do not conflate |
| cpu_ms | User + system CPU time, measured scope (process/tree) recorded |
| peak_rss_bytes | Peak resident memory of measured scope, max across valid runs; do not mix process vs tree or system-wide memory |
| artifact_bytes | Executable bytes with matched strip/link options |
| admit_ms_if_reported | AnTT item admission time, not full process time |
| kernel_steps / work counts | Actual checked/compiled definitions, affected set and step count if exposed, not estimated cache hits |
| throughput_ops_s | Known completed correct operations / runtime seconds; requires nonconstant workload and fixed denominator |
| correctness | Expected vs actual status, outputs, failure reason; count wrong answers, false accepts/rejects, traps separately |
| proof | Verdict, kernel-checked declarations, assumptions/trust scope, UNPROVED distinct from runtime pass |
| digest / exit | Source/input/toolchain/output/binary/proof hashes as applicable; actual exit, diagnostics and execution authorization |

Retain raw values, original units and scope; seconds × 1000 to ms, KiB × 1024 to bytes. Existing `measure.sh` uses lower median and decimal memory conversion; `cross/summarize.py` uses median RSS and base-subtracted wall time. Label native summaries rather than treating them as canonical metrics. Canonical median uses average of middle two for even n; CV = sample standard deviation / mean when mean > 0. Retain ranges and raw observations; no P95/P99 on 5–10 runs, no silent trimming of outliers or failed executions. Old summary without raw samples is historical only. If baseline is zero or measurement resolution inadequate, do not claim a percent speedup.

For paired base/candidate trials, retain pair ID, absolute times and median(candidate/base) per stage; speedup = baseline/candidate. Only compare equal workload, target, algorithm, flags, proof/check policy, CPU/thread count, cache state and resource limits. New compiler store does not mean cold OS cache. Cold/warm check, build/link, runtime and proof are separate lanes. Never rank an unmatched lane.

## Bounded stopping protocol

Proposed operational limits, not universal industry standards or statistical significance claims.

- **L1:** one execution of the selected existing gate; max 30 min/site. Unexpected wrong output, unintended rejection, stale artifact or invalid proof stops affected lane immediately. A negative control passes only for the intended rejection (goal/diagnostic identity); an unrelated setup error is UNKNOWN, not PASS. No automatic retries until an actual fix or approved new run.
- **L2:** preselect cases/lanes in registry order and freeze input/expected output, target list, tool versions, commands and hashes. Max 90 min/site and 120 s/timed process. Five independent matched pairs initially; alternate A/B and B/A. Setup/warm-up only for steady-state lanes (one excluded setup/warm-up per arm, logged); no warming cold-start lane. Preserve fresh and retained caches according to exact lane protocol. Separate output locations and never run stale/failed outputs.
- After five complete valid pairs, stop if both time CVs <= 5% and time/RSS change < 10%. If either CV > 5% or absolute time/RSS change >= 10%, allow at most one additional block of five pairs **within the original budget**; retain all samples. Stop at 10 pairs even if noisy. If CV cannot be computed, resolution inadequate, stability fails or blocks disagree, label INCONCLUSIVE. If budget ends before five valid pairs, stop INCONCLUSIVE with partial evidence. A stable repeated >= 10% slowdown or memory increase is a review flag; an improvement is a scoped candidate finding, not automatic promotion. Compare same RSS scope. No claims of statistical significance.
- Any unexpected correctness/proof failure or stale artifact immediately blocks performance promotion. Record failure and preserve samples. Missing tooling/permissions/infrastructure gives NOT_RUN (never started) or UNKNOWN (attempted but undecidable); do not repeatedly retry.
- **L3:** one approved hypothesis, default max 120 min/site and 10 matched pairs. Stop on scoped evidence supporting/falsifying hypothesis, correctness failure, resource ceiling or budget exhausted. X01 multihour bootstrap needs separately approved existing workflow budget, never auto-triggered.
- **Resources:** local 16 GiB host: ceiling 8 GiB measured process-tree memory, retain >= 4 GiB host headroom, abort if cap cannot be enforced or pressure appears. Check server limits before running; no new paid services, tool downloads or default/system changes. Use disposable checkout, cache and output directory. Stop remaining cases at aggregate budget and list NOT_RUN. Full bootstrap guide estimates 32 GiB RAM and hours; do not run locally by default.

## Existing execution paths (no new runner)

Commands below are referenced recipes, **not newly executed results**. Use a compatible pinned installed toolchain, isolated workspace and enforced limits. Do not execute historical receipt content blindly.

- C01: [UNRAVEL.md](../UNRAVEL.md), existing stage0 smoke; exit 42, application UNPROVED.
- C02/C03: complete compiler and pinned Bazel, from rattle:
```sh
bazel test //examples/unravel_verified:unravel_verified_test
bazel build //examples/unravel_rejected:unravel_rejected # expected rejection; inspect exact goal evidence
bazel test //compiler/driver/tests:driver_tests_run
```
  Enumerate/freeze affected existing Bazel targets for additional regressions; use `rattle/tests/defs.bzl` expected output/exit oracles. Driver test is unproved. Main CI's broad grep alone does not prove strict rejection; verify intended goal/diagnostic and consult #9 candidate checks.
- C04: `FMT_CHECK=1 ./devloop.sh --landing <crate>` for upstream-permitted scoped checks; use full devloop when required by its rules for kernel, cache, scheduling or limits. Document all omissions; full gate over budget is NOT_RUN, not green.
- C05/P01/P04/X03/X04: follow pinned R01/R02/R03 sources and report recipes. C05 CSV SHA-256 `0537cadc8a0ef065e6b991dbeadca56759181f543031417fac4eec9ec25389bc`. P01 uses exact 12-stage/16-file baseline and existing variant directories: no edit, equivalent body, semantic mutant, dependency redirect, invalid signature, revert; each repetition uses separate fresh stores and recorded warm store. Restore baseline before each variant as R02 specifies. Blood source is present; do not infer Rust or Unravel equivalent incremental support. P04 mathematical proof is not proof of compiled binary.
- P02/P03: with absolute pinned release AnTT path `$ANTT` in the antt checkout, Linux GNU time and fixed single CPU/thread lane. Capture stdout, stderr, time and exit separately, enforce cap:
```sh
/usr/bin/time -f '%e %U %S %M' "$ANTT" nf bench/nat-rec.core.antt n64k
/usr/bin/time -f '%e %U %S %M' "$ANTT" nf bench/nat-rec.core.antt n64kR
/usr/bin/time -f '%e %U %S %M' "$ANTT" check --timings bench/memo-shared.core.antt
/usr/bin/time -f '%e %U %S %M' "$ANTT" check --timings bench/workload/Nat.core.antt
/usr/bin/time -f '%e %U %S %M' "$ANTT" check --timings bench/workload/List.core.antt
/usr/bin/time -f '%e %U %S %M' "$ANTT" check --timings bench/workload/gen/Fan16.core.antt
```
  Existing `bench/measure.sh BIN 5` is useful as optional full-suite summary, not the fixed subset; it removes raw temporary samples and may stop at accept fixtures needing axioms, so do not weaken proof to make green. Use the same native timing command per case and retain per-run receipts for the canonical profile. Existing `bench/workload/measure_parallel.py` is for separately selected parallel lanes.
- X01: existing manual CI only with approved budget. X02: use `bench/cross/run.sh` with preselected bounded cases and raw TSV; `summarize.py` is optional native summary. Separate elaborator, checker and actual runtime. X05: retain as pending until exact Parcel fixture and matched nonconstant throughput lane recovered; no invented data.

## Evidence and pass criteria

Use existing raw CSV/TSV/logs; no migration or new harness needed. One manifest per site/attempt references evidence files and SHA-256, with:

- registry version/case ID/revision; baseline and candidate source/binary/toolchain identity; OS, CPU/affinity/threads, RAM, release flags, proof mode, cache setup; exact input/output oracle digests, commands, stage boundary, resource caps, time;
- per-sample pair ID, raw values + units + measured scope, stdout/stderr, exit, diagnostic, correctness and proof status/assumptions; explicit unsupported/not-run; attempt counts, aggregate statistics, stop reason and remaining cases;
- reviewer/site and actual local independent replay or precise blocker. Review of server evidence is not an independent native run. Keep raw/private logs out of public repo; retain evidence beyond ephemeral workflow artifact expiration.

PASS/FAIL means a correctness gate result; NOT_RUN = not attempted, UNKNOWN = attempted but unable to determine, UNSUPPORTED = established capability unavailable, INCONCLUSIVE = insufficient/noisy performance, UNPROVED = proof status (runtime can pass separately). Expected rejection retains actual nonzero exit/result. No promotion if relevant correctness or proof scope differs.

## Prior evidence is historical, not fresh baseline

- [R01](https://github.com/unraveltao/Unravel/blob/bcfd99ad66f5b204b29e26a8a4853fb3d1638d62/research/dual-site/round-01/REPORT.md) single observations, 177-pair oracle.
- [R02](https://github.com/unraveltao/Unravel/blob/3749d5024784a720145d69e0e3b6ac49642769d3/research/dual-site/round-02/REPORT.md) Blood 0.0.25 five repetitions; no-edit median fresh→warm check 210.68→16.27 ms, build 2175.77→25.74 ms. This is Blood vs itself, not Unravel speedup.
- [R03](https://github.com/unraveltao/Unravel/blob/090bfe0bf5f5f309a937a349f47decc69e77dd6f/research/dual-site/round-03/REPORT.md) stale-artifact control receipts.
- [Issue #12](https://github.com/unraveltao/Unravel/issues/12) recorded Parcel/Graphify scoped observations. Private later ZIP assets not inspected; recover exact authorized evidence before incorporating.
- [Prior CI](https://github.com/unraveltao/Unravel/actions/runs/52678943881) passed scoped candidate checks, not today's baseline.

## First bounded acceptance

Freeze installed compatible compiler/checker and baseline commit/digest. Select L1 preflight and P02 fixed microcases first; no full bootstrap or new installs. Execute selected correctness tests, then five matched comparisons; same-binary replay can characterize noise but not version improvement. If a matched candidate exists, compare it; otherwise use measurements as initial version baseline with scope/dispersion. Respect stops and local/server separation. Report completed, blocked, skipped, evidence, and next action. No integration/merge/release without owner approval.

Done condition for V0.1: inventory + stable IDs + measurement and stop protocol + first actual scoped baseline. This contribution supplies inventory and protocol; initial execution and owner acceptance pending. No new test code or benchmark engine.
