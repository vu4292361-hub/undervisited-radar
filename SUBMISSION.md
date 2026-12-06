# SUBMISSION — Undervisited Radar (DRAFT — do not submit from this file)

- **Competition:** Undervisited Radar: Rank the Next Roblox Breakout
  (`u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4`)
- **Repo:** https://github.com/vu4292361-hub/undervisited-radar
- **Entry point:** `main.py` (Python 3, stdlib only)
- **License:** MIT
- **Local dev grade:** 84/100 — 11/13 public examples passed
  (ex1 + p02–p04, p06–p12; p01 0.23 and p05 0.22 below the 0.4 bar).
  Leave-one-case-out CV: mean nDCG 0.63, 9/12 passed.
- **Runtime:** ~0.07 s per case (cap 2 s). Deterministic: two runs
  byte-identical.

## Method (one paragraph)

Spike-cleaned daily counts → 16 robust features (recent level, log
growth slopes, favourites share, session length, age) → rank-average
of a logistic breakout model and a linear log-final-visits model,
both fitted only on the 12 practice snapshots → shortlist length
adapted to the week type, read off the platform drift (median
log-slope of established games): 0 picks when nothing will break out,
3 quiet, 7 normal, 10 viral.

## Submit steps (for the parent agent)

1. Push the repo to GitHub (`vu4292361-hub/undervisited-radar`) and set
   the GitHub About: website `https://make.fun`, topic `makefun`.
2. Seal the recording for this build session first, then submit with
   the make.fun CLI from inside the unpacked kit, e.g.:
   `node cli/makefun.mjs submit --competition u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4 --recording <id> --repo-url https://github.com/vu4292361-hub/undervisited-radar --commit <sha> --title "Undervisited Radar" --keypair <wallet.json>`
   (title must name what it does, never the handle or repo name —
   use e.g. "Spike-Robust Breakout Ranker").
3. Deadline: 2026-12-07 04:00 Beijing (2026-12-06 20:00 UTC).
   This draft was built fresh in a recorded session; do NOT submit any
   earlier commit of this repo (the previous draft's files were deleted
   and replaced by this build).
