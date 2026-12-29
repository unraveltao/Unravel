# Dual-site language research — Round 01

Status: baseline research authorized; no candidate promoted. GitHub tracks the three independent workstreams:
- #12 — incremental compiler/runtime performance, with Blood comparison.
- #13 — formal proof and independent checker acceptance.
- #14 — binary semantic equivalence / decompilation.

The reference is mathematical unsigned 32-bit saturating addition: `min(a+b, 4294967295)`. The [frozen CSV](saturating-add-u32.csv) is a **test oracle**, not proof. It includes 49 ordered edge pairs from [0, 1, 2, 2147483647, 2147483648, 4294967294, 4294967295], followed by 128 deterministic pairs from a 32-bit linear congruential generator. Initial state 0x5EED1234. Each draw: state := (1664525*state+1013904223) mod 2^32; successive draws a,b. Decimal values, header a,b,expected, LF. Use the original fixture unchanged and hold separate negative/mutated inputs.

## Acceptance and feedback
1. Preserve the source/toolchain IDs and exact fixture hash. Establish initial observation on each track, under matched conditions where relevant.
2. Developer/researcher produces evidence: executable identity, commands, output/exit, elapsed time, peak memory if measured, proof status and assumptions, counterexamples. No simulated results.
3. Independent verifier repeats the same scoped check from the candidate; label PASS, FAIL, UNKNOWN, NOT_RUN, distinguish sampled equality from proof. No model substitution or implied acceptance.
4. Keep candidates only if correct and the improvement criterion is met. Record failure and rollback evidence; feed specific defects back into the next iteration.
5. Report baseline vs candidate, accepted vs unverified, regressions, actual costs and remaining blockers. No automatic merge/release or changes to main. Avoid heavy concurrent work; no paid fallback. Use existing #3, #9 and #10 as the broader roadmap and preview gate, not new duplicate tasks.

Round-01 starting state: shared synthetic oracle committed and read-back verified; actual three-track executions pending.