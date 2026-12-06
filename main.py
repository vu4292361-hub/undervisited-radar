#!/usr/bin/env python3
"""Undervisited Radar: rank the Roblox games most likely to pass 100,000
visits within 30 days.

Method (fitted only on the kit's 12 public practice snapshots):
  * For each eligible game (< 25,000 visits) a robust level L and a robust
    daily log-growth rate r are estimated from its 14 daily visit counts.
    L is the median of the last up-to-7 nonzero days, so a single day's
    spike cannot inflate it; r is the Theil-Sen median pairwise slope of
    log(daily + 1), shrunk toward a prior of 0.08/day (few observations
    trust the prior more).  The projected 30-day total is
    visits + L * sum_{t=1..30} (1 + r)^t, capped, with a small bonus for
    favorites share and session length (staying power).
  * A logistic model over 11 features (projected total, days of history,
    age, favorites share, session length, log-fit R^2, level, slope, spike
    size, recent trend, last-day level) turns the features into a breakout
    probability.  Games with p >= 0.25 are ranked, likeliest first, at most
    10.  The model was fitted by plain gradient descent on the 2,325
    eligible games of the practice set (68 breakouts).
  * Week gate: in a week where nothing broke out the whole platform drifts
    down.  When the median per-game last-7/first-7 drift of the established
    games (>= 25,000 visits) is below 0.89, the answer is the empty list:
    any pick scores 0 on such a week, the empty list scores 1.  On the
    practice set the established drift is 0.84-0.87 on no-breakout weeks
    and 0.92-1.25 on breakout weeks.
  * Games released 91+ days ago never broke out in the practice set
    (0 of 744), so they are never picked.

I/O contract (per the kit RULES.txt): the grader mounts one case at
/input/<id>.in and reads the answer from /output/<id>.out; outside the
container MAKEFUN_INPUT_DIR and MAKEFUN_OUTPUT_DIR stand in for those
paths.  For local testing the program also accepts an input path and an
output path as arguments, and otherwise reads stdin and writes stdout.
"""

import json
import math
import os
import statistics
import sys

# --- fitted constants (logistic model on the 12 practice snapshots) ---
# Feature order: [log_total, log_nd, log_days, fav*10, sess/10, r2,
#                 log_L, r, log_spike, log_rec, log_last_ratio]
MU = [9.739783, 2.353285, 2.708039, 0.528009, 1.393087, 0.473122,
      5.213624, 0.009704, 1.532612, 0.036557, 0.057261]
SD = [1.419795, 0.585981, 1.102535, 0.302704, 0.782387, 0.353846,
      1.22034, 0.110346, 1.465938, 0.542638, 0.502809]
W = [1.190088, -0.282499, 0.119119, 0.382434, 0.170162, 0.277049,
     0.418835, 0.347303, -0.400117, 0.257158, 0.139812]
BIAS = -4.476306

TAU = 0.25          # minimum breakout probability to list a game
GATE_DRIFT = 0.89   # median established-game drift below this -> empty list
AGE_CUT = 91        # games this old never broke out in practice
R_PRIOR = 0.08      # prior daily log-growth rate for few observations
SHRINK_K = 2.0      # shrinkage strength for the growth estimate
R_CAP = 0.25        # cap on the daily growth rate used for projection
S_CAP = 500.0       # cap on the 30-day growth multiplier
ELIGIBLE_VISITS = 25000


def robust_level_slope(daily):
    """Median of the last up-to-7 nonzero days (level) and the Theil-Sen
    slope of log(daily + 1) over nonzero days (growth), plus log-fit R^2."""
    nz = [(i, v) for i, v in enumerate(daily) if v > 0]
    nd = len(nz)
    if nd == 0:
        return 0.0, 0.0, 0, 0.0
    level = statistics.median([v for _, v in nz[-7:]])
    if nd >= 2:
        slopes = []
        for a in range(nd):
            ia, va = nz[a]
            la = math.log(va + 1.0)
            for b in range(a + 1, nd):
                ib, vb = nz[b]
                slopes.append((math.log(vb + 1.0) - la) / (ib - ia))
        slope = statistics.median(slopes)
    else:
        slope = 0.0
    r2 = 0.0
    if nd >= 3:
        pts = [(i, math.log(v + 1.0)) for i, v in nz]
        n = len(pts)
        xm = sum(p[0] for p in pts) / n
        ym = sum(p[1] for p in pts) / n
        den = sum((p[0] - xm) ** 2 for p in pts)
        if den:
            sl = sum((p[0] - xm) * (p[1] - ym) for p in pts) / den
            ss_tot = sum((p[1] - ym) ** 2 for p in pts)
            ss_res = sum((p[1] - (ym + sl * (p[0] - xm))) ** 2 for p in pts)
            r2 = 1.0 - ss_res / ss_tot if ss_tot else 0.0
    return level, slope, nd, r2


def project_total(game):
    """Projected visits 30 days out, and the feature dict. None if the
    game can never be picked (too old, or no nonzero day)."""
    daily = game.get("daily_visits") or []
    days = game.get("days_since_release") or 1
    visits = game.get("visits") or 0
    if days >= AGE_CUT:
        return None
    level, slope, nd, r2 = robust_level_slope(daily)
    if level <= 0:
        return None
    raw_slope = slope  # the feature uses the raw slope; the projection shrinks it
    r = (nd * slope + SHRINK_K * R_PRIOR) / (nd + SHRINK_K)
    r = max(-0.02, min(R_CAP, r))
    if abs(r) < 1e-9:
        mult = 30.0
    else:
        mult = (((1.0 + r) ** 31) - (1.0 + r)) / r
    mult = min(mult, S_CAP)
    fav = 0.0
    if visits:
        fav = min(1.0, (game.get("favorites") or 0) / visits)
    sess = game.get("avg_session_min") or 0.0
    total = visits + level * mult
    total *= 1.0 + 1.5 * max(0.0, fav - 0.04) + 0.01 * max(0.0, sess - 13.0)
    # extra features: spike size, recent trend, last-day level
    med = statistics.median(daily) if daily else 0.0
    spike = max(daily) / max(1.0, med) if daily else 1.0
    nz = [v for v in daily if v > 0]
    tail = nz[-6:]
    if len(tail) >= 6:
        rec = (sum(tail[-3:]) / 3.0) / max(1.0, sum(tail[:3]) / 3.0)
    else:
        rec = 1.0
    last_ratio = (daily[-1] if daily else 0) / max(1.0, level)
    feats = [math.log(total), math.log(nd + 1), math.log(days),
             fav * 10.0, sess / 10.0, r2,
             math.log(level + 1.0), raw_slope, math.log(min(spike, 50.0)),
             math.log(rec), math.log(min(last_ratio, 20.0))]
    return total, feats


def breakout_prob(feats):
    z = BIAS
    for wi, xi, mu, sd in zip(W, feats, MU, SD):
        z += wi * (xi - mu) / sd
    z = max(-30.0, min(30.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def no_breakout_week(games):
    """True when the platform itself is drifting down: the median
    established game lost visits week over week.  Only applied on full
    14-day snapshots with enough established games."""
    if not games:
        return False
    first = games[0].get("daily_visits") or []
    if len(first) < 14:
        return False
    est = [g for g in games if (g.get("visits") or 0) >= ELIGIBLE_VISITS]
    if len(est) < 20:
        return False
    drifts = []
    for g in est:
        d = g.get("daily_visits") or []
        if len(d) < 14:
            continue
        f7 = sum(d[:7])
        l7 = sum(d[7:])
        if f7 > 0:
            drifts.append(l7 / f7)
    if not drifts:
        return False
    return statistics.median(drifts) < GATE_DRIFT


def rank(snapshot):
    games = snapshot.get("games") or []
    if no_breakout_week(games):
        return []
    scored = []
    for game in games:
        gid = game.get("id")
        if not isinstance(gid, str):
            continue
        if (game.get("visits") or 0) >= ELIGIBLE_VISITS:
            continue
        res = project_total(game)
        if res is None:
            continue
        _, feats = res
        p = breakout_prob(feats)
        if p >= TAU:
            scored.append((p, gid))
    # likeliest first; id breaks ties so the output is deterministic
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [gid for _, gid in scored[:10]]


def main(argv):
    in_path = out_path = None
    if len(argv) >= 3:
        in_path, out_path = argv[1], argv[2]
    elif len(argv) == 2:
        in_path = argv[1]
    if in_path is None:
        # Outside the grader's container, MAKEFUN_INPUT_DIR and
        # MAKEFUN_OUTPUT_DIR stand in for /input and /output; inside it
        # the mounts are at /input and /output themselves.
        in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
        try:
            names = sorted(os.listdir(in_dir))
        except OSError:
            names = []
        ins = [n for n in names if n.endswith(".in")]
        if ins:
            in_path = os.path.join(in_dir, ins[0])
            out_path = os.path.join(out_dir, ins[0][:-3] + ".out")
    if in_path is not None:
        with open(in_path, "r", encoding="utf-8-sig") as fh:
            snapshot = json.load(fh)
    else:
        snapshot = json.load(sys.stdin)
    picks = rank(snapshot)
    text = json.dumps({"ranked": picks}, ensure_ascii=False)
    if out_path is not None:
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    else:
        sys.stdout.write(text + "\n")


if __name__ == "__main__":
    main(sys.argv)
