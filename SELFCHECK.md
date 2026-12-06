# SELFCHECK — Undervisited Radar

Checked 2026-12-06 against the kit at
`undervisited-radar-kit/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-kit/`.

Round 3 (2026-12-06 ~20:55 CST): genuine revision of `main.py` — a
fading gate plus a shorter quiet-week list (see "Round-3 change" below).
Re-graded with the kit's own checker after the edit; numbers below are
the round-3 numbers.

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
  Re-verified after the round-3 edit (2026-12-06 ~21:00 CST).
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
| p01  | quiet | 0.39 | 0.4 | FAIL |
| p02  | quiet | 0.61 | 0.4 | PASS |
| p03  | quiet | 0.77 | 0.4 | PASS |
| p04  | normal | 0.55 | 0.4 | PASS |
| p05  | normal | 0.26 | 0.4 | FAIL |
| p06  | normal | 0.57 | 0.4 | PASS |
| p07  | viral | 0.56 | 0.4 | PASS |
| p08  | viral | 0.86 | 0.4 | PASS |
| p09  | viral | 0.77 | 0.4 | PASS |
| p10  | none | 1.00 | 0.4 | PASS |
| p11  | none | 1.00 | 0.4 | PASS |
| p12  | none | 1.00 | 0.4 | PASS |

**Dev score: 84/100 (11/13 passed)** — same pass count as the
round-2 baseline (84/100), but mean nDCG rose 0.68 → 0.72 and no case
got worse: p01 0.23 → 0.39, p02 0.47 → 0.61, p04 0.55 → 0.55,
p05 0.22 → 0.26, p06 0.46 → 0.57, p08 0.79 → 0.86. The two failing
cases are still below the bar, so this is a real improvement in
ranking quality, not a new pass. Leave-one-case-out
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

## Round-3 change (2026-12-06 ~21:00 CST)

Diagnosis of the two failing weeks showed the top picks were fading
spike games, not growers: p01's #2 pick was a launch-spike game
already declining (recent slope −0.096) and p05's #2 pick a two-day
spike now falling fast (recent slope −0.10) — both kept high ranks
because their whole-window slope and total visits still looked good.
Two focused changes in `main.py`:

1. **Fading gate.** A game whose recent-window log-slope (feature 4)
   is below −0.03 is demoted 10 rank positions in the combined order
   (`FADE_SLOPE = -0.03`, `FADE_PENALTY = 10.0`).
2. **Quiet-week list 3 → 2 picks.** Quiet weeks have only 2–4
   breakouts, so each extra wrong pick dilutes the score more than it
   can add; with the fading gate in place the shorter list wins or
   ties on all three practice quiet weeks (p01 0.30 → 0.39,
   p02 0.47 → 0.61, p03 unchanged 0.77). Alone, the shorter list
   would have scored 0.00 on p01 — the two changes only work together.

Alternatives tried offline and rejected (all verified against the kit
checker, not kept): reweighting the logistic/OLS rank average (p01
0.00), active-window (post-release-only) features (44/100), a young-
launch level boost (p02 0.47 → 0.30), and fixing the spike ratio for
young games against active days only (p06 0.46 → 0.36). The fading
gate + shorter quiet list was the only variant that improved six
cases and worsened none.

Re-verified after the edit with the kit checker: 84/100, mean nDCG
0.72 (baseline 0.68); p07 two runs byte-identical; ~0.06 s per case.
