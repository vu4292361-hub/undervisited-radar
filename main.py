#!/usr/bin/env python3
"""Undervisited Radar: rank the Roblox games most likely to break out.

Reads one JSON snapshot of game records and writes a ranked shortlist of at
most 10 eligible game ids (total visits under 25,000) most likely to pass
100,000 visits within the following 30 days, likeliest first.

Method (fitted only on the kit's 12 public practice snapshots):
  * Per game, spike-clean the 14 daily visit counts (an isolated one-day
    spike is replaced by its neighbours' median), then build 16 features:
    robust recent level (median of the last 3 days), last-day level,
    7-day median level, log-slopes of 3-day rolling medians over the whole
    window / the recent window / the early window, the late-vs-early
    median growth, favourites share, session length, age, a young-game
    flag, a spike flag, total visits, and level x growth interactions.
  * Two scorers are combined by rank average: a logistic model for
    P(breakout) and a linear model for log(final visits).  Both use the
    same standardised features; their weights were fitted on the practice
    snapshots (logistic with positives upweighted 5x, OLS ridge 1.0).
  * The week type is read off the platform drift: the median log-slope of
    the established games (25,000+ visits).  In the practice set this
    cleanly separates the week kinds (no-breakout ~ -0.025, quiet ~ -0.01,
    normal ~ 0.0, viral ~ +0.027).  The shortlist length adapts to it:
    0 picks when the drift says nothing will break out (any pick scores
    0 that week), 2 in a quiet week, 7 in a normal week, 10 in a viral
    week.  Short lists matter: extra wrong picks dilute the score, and
    in a quiet week (2-4 breakouts) a single correct top pick already
    scores ~0.61.
  * Fading games are demoted: a game whose recent-window log-slope is
    clearly negative is pushed 10 rank positions down the combined
    order.  Its whole-window slope and total visits still look good
    (a 2-4 day spike in the middle of the window inflates both), so
    without this the ranker spends its top picks on games already
    declining — the failure behind the two weakest practice weeks.

I/O: the grader mounts one case at /input/<id>.in and reads
/output/<id>.out.  This program also accepts an input/output path pair
on the command line, and otherwise reads stdin and writes stdout, so it
can be run either way.  Output is {"ranked": [...]}.  Pure stdlib,
deterministic (ties break by game id), no network, no randomness.
"""

import json
import math
import os
import statistics
import sys

MAX_VISITS = 25000
BREAKOUT_VISITS = 100000

# --- fitted constants (practice snapshots only) ---------------------------
# Feature order:
#  0 bias, 1 log1p(recent level), 2 log1p(last day), 3 log1p(7d median),
#  4 recent slope, 5 whole-window slope, 6 early slope, 7 late/early growth,
#  8 favourites share x5, 9 log(session), 10 log1p(age), 11 young flag,
#  12 log spike ratio, 13 log1p(visits),
#  14 log1p(level) x clipped whole slope, 15 log1p(level) x clipped recent slope
MU = [0.0, 4.566641, 4.549613, 4.084062, 0.028886, 0.025776, 0.011508,
      0.546801, 0.262336, 2.459892, 3.651685, 0.095484, 0.731521,
      8.060291, 0.239583, 0.283214]
SD = [1.0, 1.662419, 1.652557, 1.926789, 0.108555, 0.088265, 0.075149,
      1.314974, 0.149235, 0.620091, 1.480906, 0.293882, 1.099076,
      1.31499, 0.443495, 0.584643]
LOG_W = [-3.553354, -0.439023, 0.347036, 0.691953, 0.439079, 0.039057,
         0.787957, -0.0588, 0.455884, 0.429768, -1.072951, 0.709557,
         -0.126846, 0.556504, 0.301993, -0.165797]
OLS_W = [9.049839, -1.656543, 1.400014, 0.676616, 0.718855, -0.245689,
         0.256041, -0.007671, 0.047746, 0.071945, -0.268523, 0.728487,
         0.052587, 1.013724, 0.307343, -0.546808]

# Week-drift cutoffs (median log-slope of established games) and list caps.
DRIFT_NONE = -0.018   # at or below: expect no breakouts -> empty list
DRIFT_QUIET = -0.002  # at or below: quiet week -> 2 picks
DRIFT_NORMAL = 0.012  # at or below: normal week -> 7 picks; above: viral -> 10

# Fading gate: a game whose recent-window slope (feature 4) is below this
# is demoted by FADE_PENALTY rank positions in the combined order.
FADE_SLOPE = -0.03
FADE_PENALTY = 10.0


def median(xs):
    return statistics.median(xs)


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def clip(x, lo, hi):
    return lo if x < lo else (hi if x > hi else x)


def clean_spikes(d):
    """Replace isolated one-day spikes by the median of their neighbours.

    A day counts as an isolated spike when it is more than 3x the median
    of all other days and both neighbours are under a third of it.
    """
    d = list(d)
    for i, x in enumerate(d):
        others = [d[j] for j in range(len(d)) if j != i]
        if not others:
            continue
        if x > 3.0 * max(median(others), 1):
            nb = [d[j] for j in (i - 1, i + 1) if 0 <= j < len(d)]
            if nb and max(nb) < x / 3.0:
                d[i] = median(nb)
    return d


def rolling_slope(d, lo_win, hi_win):
    """OLS slope of log 3-day rolling medians over windows lo_win..hi_win.

    Windows are numbered from 1; window i covers days i..i+2 (0-based).
    Only windows with a positive median are used.
    """
    wins = [median(d[i:i + 3]) for i in range(0, len(d) - 2)]
    pts = [(i + 1, math.log(w)) for i, w in enumerate(wins)
           if w > 0 and lo_win <= i + 1 <= hi_win]
    if len(pts) < 2:
        return 0.0
    mx = mean([p[0] for p in pts])
    my = mean([p[1] for p in pts])
    den = sum((x - mx) ** 2 for x, _ in pts)
    if den == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in pts) / den


def features(game):
    d = [int(v) for v in game.get("daily_visits") or []]
    if not d:
        d = [0]
    dc = clean_spikes(d)
    visits = int(game.get("visits") or 0)
    fav = game.get("favorites") or 0
    sess = game.get("avg_session_min") or 0
    age = int(game.get("days_since_release") or 1)

    level = median(dc[-3:])
    if level <= 0:
        level = dc[-1]
    prev = median(dc[:-3]) if len(dc) > 3 else 0
    spike = dc[-1] / max(prev, 1)
    if spike < 1.0:
        spike = 1.0
    r_rec = clip(rolling_slope(dc, 6, 12), -0.1, 0.4)
    r_all = clip(rolling_slope(dc, 1, 12), -0.1, 0.4)
    r_early = clip(rolling_slope(dc, 1, 6), -0.1, 0.4)
    half = len(dc) // 2
    early = median(dc[:half]) if half else 0
    late = median(dc[half:]) if half < len(dc) else 0
    growth = clip(math.log((late + 1) / (early + 1)), -1.0, 4.0)
    fav_rate = min(float(fav) / max(visits, 1), 0.3)
    log_level = math.log1p(level)
    return [
        1.0,
        log_level,
        math.log1p(dc[-1]),
        math.log1p(median(dc[-7:])),
        r_rec,
        r_all,
        r_early,
        growth,
        fav_rate * 5.0,
        math.log(max(float(sess), 0.5)),
        math.log1p(age),
        1.0 if age <= 3 else 0.0,
        min(math.log(spike), 3.0),
        math.log1p(visits),
        log_level * clip(r_all, 0.0, 0.4),
        log_level * clip(r_rec, 0.0, 0.4),
    ]


def linear(weights, feats):
    total = weights[0]
    for j in range(1, len(weights)):
        total += weights[j] * (feats[j] - MU[j]) / SD[j]
    return total


def sigmoid(z):
    if z > 30:
        return 1.0
    if z < -30:
        return 0.0
    return 1.0 / (1.0 + math.exp(-z))


def platform_drift(games):
    """Median whole-window log-slope of the established (25k+) games."""
    slopes = []
    for g in games:
        if int(g.get("visits") or 0) >= MAX_VISITS:
            d = [int(v) for v in g.get("daily_visits") or []]
            if len(d) >= 3:
                slopes.append(rolling_slope(d, 1, 12))
    if not slopes:
        return 0.0
    return median(slopes)


def list_cap(drift):
    if drift <= DRIFT_NONE:
        return 0
    if drift <= DRIFT_QUIET:
        return 2
    if drift <= DRIFT_NORMAL:
        return 7
    return 10


def rank(snapshot):
    games = snapshot.get("games") or []
    eligible = [g for g in games if int(g.get("visits") or 0) < MAX_VISITS]
    if not eligible:
        return []
    scored = []
    for g in eligible:
        f = features(g)
        p_log = sigmoid(linear(LOG_W, f))
        p_ols = linear(OLS_W, f)
        # Fading gate: a game already declining over the recent window
        # is demoted, however good its whole-window slope looks.
        fade = FADE_PENALTY if f[4] < FADE_SLOPE else 0.0
        scored.append((g["id"], p_log, p_ols, fade))
    # Rank each scorer descending; ties break by game id (deterministic).
    by_log = sorted(scored, key=lambda t: (-t[1], t[0]))
    by_ols = sorted(scored, key=lambda t: (-t[2], t[0]))
    rank_log = {gid: i for i, (gid, _, _, _) in enumerate(by_log)}
    rank_ols = {gid: i for i, (gid, _, _, _) in enumerate(by_ols)}
    combined = sorted(scored,
                      key=lambda t: ((rank_log[t[0]] + rank_ols[t[0]]) / 2.0
                                     + t[3],
                                     t[0]))
    cap = list_cap(platform_drift(games))
    return [gid for gid, _, _, _ in combined[:cap]]


def run_text(text):
    try:
        snapshot = json.loads(text)
    except Exception:
        return {"ranked": []}
    if not isinstance(snapshot, dict):
        return {"ranked": []}
    return {"ranked": rank(snapshot)}


def main(argv):
    # Command-line pair: main.py <input> <output>
    if len(argv) >= 3:
        with open(argv[1], "r", encoding="utf-8") as fh:
            text = fh.read()
        result = run_text(text)
        with open(argv[2], "w", encoding="utf-8") as fh:
            fh.write(json.dumps(result))
        return 0
    # Grader layout: one case mounted at /input/<id>.in, answer to /output/<id>.out
    in_dir = "/input"
    out_dir = "/output"
    if os.path.isdir(in_dir):
        os.makedirs(out_dir, exist_ok=True)
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
        for name in names:
            case = name[:-3]
            with open(os.path.join(in_dir, name), "r",
                      encoding="utf-8") as fh:
                text = fh.read()
            result = run_text(text)
            with open(os.path.join(out_dir, case + ".out"), "w",
                      encoding="utf-8") as fh:
                fh.write(json.dumps(result))
        return 0
    # Fallback: stdin -> stdout
    text = sys.stdin.read()
    sys.stdout.write(json.dumps(run_text(text)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
