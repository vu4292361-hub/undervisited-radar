# Undervisited Radar

[![bounty](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/vu4292361-hub/undervisited-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/vu4292361-hub/undervisited-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

[Undervisited Radar: Rank the Next Roblox Breakout](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) — $500 USDC, 15 places.

`main.py` (Python 3.13, standard library only) reads one snapshot of
Roblox game records and writes a ranked shortlist of at most 10 game ids
under 25,000 total visits: the games most likely to pass 100,000 visits
within the following 30 days, likeliest first.

## How it works

The hidden snapshots are simulated, so the model was fitted only on the
kit's 12 public practice snapshots (2,325 eligible games, 68 breakouts).
Three findings drive it:

1. **Smooth growth beats spikes.** A one-day spike (flat for ~11 days,
   then a 10–40x day that decays) is the most common false positive: it
   inflates any recent-mean or raw-trend estimate but almost never breaks
   out. The level is therefore the *median* of the last up-to-7 nonzero
   days, and the growth rate is the *Theil–Sen* median pairwise slope of
   log(daily + 1) — both robust to a spike. Breakouts have a median
   log-fit R² of 0.93; non-breakouts 0.42.
2. **Young games are unproven.** A 2–4 day history can show a 0.3/day
   slope that is pure noise, so the slope is shrunk toward a 0.08/day
   prior (few points trust the prior more), and the 30-day projection
   `visits + level * sum(1+r)^t` is capped. Games 91+ days old never
   broke out in practice (0 of 744) and are never picked.
3. **A no-breakout week shows in the platform.** When the median
   established game (≥ 25,000 visits) lost visits week over week, the
   week is a no-breakout week: any pick scores 0, the empty list scores
   1. Practice medians: 0.84–0.87 on no-breakout weeks, 0.92–1.25 on
   breakout weeks; the gate is 0.89.

A logistic model over 11 features (projected total, days of history,
age, favorites share, session length, log-fit R², level, raw slope,
spike size, recent trend, last-day level) gives each game's breakout
probability; games with p ≥ 0.25 are listed, likeliest first.

## Usage

The grader mounts one case at `/input/<id>.in` and reads the answer from
`/output/<id>.out` (outside the container, `MAKEFUN_INPUT_DIR` and
`MAKEFUN_OUTPUT_DIR` stand in for those paths). For local testing:

```sh
python3 main.py examples/input/p01.in /tmp/p01.out
# or: python3 main.py < snapshot.json   (reads stdin, writes stdout)
```

## Results (dev examples, kit checker)

`grade-local --driver process`: **84 of 100 points, 11 of 13 cases pass**
at the 0.4 bar. Per case: ex1 1.00, p03 0.77, p04 0.49, p05 0.59,
p06 0.54, p07 0.71, p08 0.87, p09 0.75, p10–p12 1.00 (empty list).
The two misses are the quiet weeks p01 (0.23) and p02 (0.30): each had
only 2 breakouts, one of them a young game whose series was already
declining at the snapshot. Leave-one-case-out refit: 76/100. Runtime
~0.06 s per case (cap 2 s); two runs byte-identical.

## License

MIT — see `LICENSE`.
