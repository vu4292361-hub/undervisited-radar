# SELFCHECK — Undervisited Radar

Rule-by-rule checks against the kit's RULES.txt / competition.yaml.

## Contract

| Rule | Check |
|---|---|
| Entrypoint `main.py` at repo root, Python 3.13, stdlib only | PASS — `main.py` only imports `json, math, os, statistics, sys` |
| Reads `/input/<id>.in`, writes `/output/<id>.out` | PASS — plus `MAKEFUN_INPUT_DIR`/`MAKEFUN_OUTPUT_DIR` stand-ins (what the process driver sets), argv paths, and stdin/stdout fallback |
| Answer is JSON `{"ranked": [...]}` | PASS — `json.dumps({"ranked": picks})` |
| At most 10 ids, each once, each a string, each an eligible game in the snapshot | PASS — picks are unique eligible ids by construction, sliced to `[:10]` |
| Empty list is a valid answer | PASS — returned on no-breakout weeks and when no game reaches p ≥ 0.25 |
| Time cap 2 s per case, 1 CPU, 1024 MB, no network | PASS — ~0.06 s per case measured locally; no network calls, no file reads outside the input |
| Deterministic: two runs write the same bytes | PASS — no randomness, no time, no dict-order dependence; ties broken by id; `grade-local` reports "L1 regrade reproduced byte for byte" |
| Repo ≤ 1 MiB, source only, no binary/minified/generated files | PASS — 1 file, 9,088 bytes; compressed size 2,683.661 bytes per grade-local |
| LICENSE (OSI-approved) | PASS — MIT |

## Validation (kit's own grader)

`node cli/makefun.mjs grade-local --kit . --bot <repo> --driver process --worktree`
(run 2026-12-06 ~21:00 Beijing; Docker is not installed on this machine and
there is no python3.13 binary, so the process driver ran with a `python3.13`
shim pointing at the system Python 3.12.3 — the entry uses nothing
version-specific, but the official docker grade on the server is still the
one that counts):

- **84 of 100 points, 11 of 13 tests passed** (dev bar 0.4; ex1 bar 1.0).
- Per case (kit checker scores): ex1 1.0000 pass; p01 0.2346 fail;
  p02 0.2987 fail; p03 0.7654 pass; p04 0.4852 pass; p05 0.5856 pass;
  p06 0.5442 pass; p07 0.7137 pass; p08 0.8701 pass; p09 0.7453 pass;
  p10 1.0000 pass (empty); p11 1.0000 pass (empty); p12 1.0000 pass (empty).
- The two misses are the quiet weeks (2 breakouts each). In p01 one
  breakout is a 3-day-old game whose last three days were already
  declining (1195 → 954 → 810) and it only just crossed 100k; in p02 the
  top-ranked candidates are young games whose 2–4 day slopes did not hold.
- Leave-one-case-out refit of the same model: 76/100 (9 of 12 practice
  cases pass; p01, p02, p04 miss). The week gate passed all 3
  no-breakout weeks in-sample and in LOCO.
- The fitted model was trained only on the 12 practice snapshots
  (2,325 eligible games, 68 breakouts). No live Roblox data was fetched;
  the hidden snapshots are simulated, so live data would not apply.

## Honest limits

- A few breakouts are flat at the snapshot and start rising only inside
  the 30 days after it; nothing in the snapshot shows that, and this
  entry cannot catch them (e.g. p03 g81621, p04 g11256, p06 g22940).
- Young (1–4 day) games carry the biggest uncertainty: their latent
  growth rate is barely identified, so the model shrinks their slope
  hard toward the prior and still misses some and over-ranks others.
- The no-breakout gate rests on a 0.865–0.919 gap in median
  established-game drift across the 12 practice weeks; a hidden week
  landing inside that gap could be gated the wrong way (cost: that one
  case, 5–6 points).
- Hidden bars go up to 0.6 on five of the fifteen breakout weeks; this
  entry's practice scores clear 0.6 on p03, p07, p08, p09 only, so the
  0.6-bar hidden weeks are the risk.
