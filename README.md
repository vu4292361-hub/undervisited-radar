# Undervisited Radar

[![bounty](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/vu4292361-hub/undervisited-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/vu4292361-hub/undervisited-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Entry for the make.fun bounty [Undervisited Radar: Rank the Next Roblox Breakout](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) ($500 USDC, 15 places).

`main.py` (Python 3, stdlib only) reads one JSON snapshot of Roblox game
records and writes a ranked shortlist of at most 10 eligible game ids
(total visits under 25,000) most likely to pass 100,000 visits within the
following 30 days, likeliest first.

## How it works

1. **Spike-cleaning.** Each game's 14 daily visit counts are cleaned:
   an isolated one-day spike (over 3x the median of the other days, with
   both neighbours under a third of it) is replaced by its neighbours'
   median. A single viral day that fades is the classic false positive
   here, so no feature ever trusts one day alone.
2. **Features.** 16 spike-robust features per game: recent level (median
   of the last 3 days), last-day level, 7-day median level, log-slopes of
   3-day rolling medians over the whole window / recent window / early
   window, late-vs-early median growth, favourites share, session
   length, age, a young-game flag, a spike flag, total visits, and
   level x growth interactions.
3. **Two scorers, rank-averaged, with a fading gate.** A logistic
   model for P(breakout) and a linear model for log(final visits),
   both on the same standardised features. Weights were fitted only
   on the kit's 12 public practice snapshots (logistic with positives
   upweighted 5x; OLS ridge 1.0). A game whose recent-window log-slope
   is below −0.03 is demoted 10 rank positions: its whole-window slope
   and total visits can still look good while it is already declining
   after a 2–4 day spike, and those fading games were the top picks
   behind the two weakest practice weeks.
4. **Week-type gate.** The platform drift — the median log-slope of the
   established games (25,000+ visits) — cleanly separates the week
   kinds in the practice set (no-breakout ~ -0.025, quiet ~ -0.01,
   normal ~ 0.0, viral ~ +0.027). The shortlist length adapts to it:
   0 picks when the drift says nothing will break out (any pick scores
   0 that week), 2 in a quiet week, 7 in a normal week, 10 in a viral
   week. Short lists matter: extra wrong picks dilute the nDCG-style
   score, and in a quiet week a single correct top pick already scores
   ~0.61.

## Running it

The grader mounts one case at `/input/<id>.in` and reads
`/output/<id>.out`; the program also accepts an input/output path pair
and otherwise reads stdin and writes stdout:

```sh
python3 main.py /input/p01.in /output/p01.out
cat snapshot.json | python3 main.py
```

Output is `{"ranked": ["g123", ...]}` — at most 10 ids, all eligible,
deterministic (ties break by game id), no network, no randomness.
Runtime is ~0.07 s per snapshot, far inside the 2 s cap.

## Validation

Local grade on the kit's 13 public examples (kit checker + nDCG):
**84/100, 11/13 passed** — ex1 plus 10 of 12 practice snapshots
(p01 0.39 and p05 0.26 below the 0.4 bar; all three no-breakout weeks
correctly answered with an empty list). Mean nDCG 0.72, up from 0.68
after the round-3 revision (fading gate + 2-pick quiet list).
Leave-one-case-out cross-validation of the same design: mean nDCG
0.63, 9/12 passed. See `SELFCHECK.md` for the rule-by-rule checks.
