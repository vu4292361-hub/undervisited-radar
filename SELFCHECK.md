# SELFCHECK — Undervisited Radar

Checked 2026-12-06 against the kit at
`undervisited-radar-kit/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-kit/`.

## Rule-by-rule checks

- [x] **Entrypoint `main.py` at repo root, Python 3, stdlib only.**
  Imports are `json, math, os, statistics, sys` — all stdlib. No
  third-party packages, no network, no file reads besides the input.
- [x] **Reads `/input/<id>.in`, writes `/output/<id>.out`.** Also accepts
  an input/output path pair on the command line and stdin/stdout as a
  fallback. Verified all three modes locally.
- [x] **Output format.** `{"ranked": [...]}` — at most 10 ids, each a
  string, each once, each an eligible game (`visits` < 25,000) in the
  snapshot. Verified on all 13 examples: no ineligible, duplicate, or
  unknown ids; empty list `{"ranked": []}` on the three no-breakout weeks.
- [x] **2-second time cap.** ~0.06–0.08 s per case locally (Python
  startup included), on snapshots of 269–337 games. ~25x headroom.
- [x] **Deterministic.** Two runs on p07 byte-identical (`cmp` clean).
  No randomness, no dict-order dependence, ties break by game id.
- [x] **Handles the short example.** ex1 has 7 daily counts and no
  `creator` field; all feature code is length-generic and uses
  `.get()` defaults. Output is exactly `["g114"]` (kit checker: pass).
- [x] **Handles degenerate input.** Empty/missing `games` → `[]`;
  unparseable input → `{"ranked": []}`; games with no daily data get a
  zero series and rank last. No crashes observed.
- [x] **No live data.** Model fitted only on the kit's 12 practice
  snapshots and their reference outcomes; no Roblox API or web fetch.
- [x] **LICENSE present (MIT), README with the three make.fun badges.**

## Validation numbers (honest)

Local grade with the kit's own checker
(`node examples/reference/checker/main.ts`) + nDCG scoring:

| case | kind | score | bar | result |
|------|------|-------|-----|--------|
| ex1  | example | 1.00 | 1.0 | PASS |
| p01  | quiet | 0.23 | 0.4 | FAIL |
| p02  | quiet | 0.47 | 0.4 | PASS |
| p03  | quiet | 0.77 | 0.4 | PASS |
| p04  | normal | 0.55 | 0.4 | PASS |
| p05  | normal | 0.22 | 0.4 | FAIL |
| p06  | normal | 0.46 | 0.4 | PASS |
| p07  | viral | 0.56 | 0.4 | PASS |
| p08  | viral | 0.79 | 0.4 | PASS |
| p09  | viral | 0.77 | 0.4 | PASS |
| p10  | none | 1.00 | 0.4 | PASS |
| p11  | none | 1.00 | 0.4 | PASS |
| p12  | none | 1.00 | 0.4 | PASS |

**Dev score: 84/100 (11/13 passed).** Leave-one-case-out
cross-validation of the same design (weights refit without the held-out
case): mean nDCG 0.63, 9/12 passed — so the in-sample 10/12 is not
pure overfitting, but p01/p05 show the failure mode: quiet/normal weeks
where a breakout is a late riser (flat at the snapshot) or a very young
launch, which no snapshot feature can see. The week gate is the
highest-value component: without it the same ranker scores mean 0.31
and fails all three no-breakout weeks.

Known limits: ~15% of practice breakouts are late risers with no
snapshot signal (flat ~70–120/day at the snapshot); young launches
(age 1–3) break out mostly in viral weeks and are near-random
otherwise, so they are ranked below established growers.
