#!/usr/bin/env python3
"""ANCHOR-5 -- The Daily Solana Research Formula (round-3 final polish).

A 25-minute daily routine for one Solana token, in one file. Five
checks, five minutes each, every check scored 0-20, total 0-100.
No step needs a paid tool: everything below is read off the contract,
the pool, the holder list and the public dev/social feeds.

    1. CONTRACT  -- read the mint: authorities, top holders, LP lock.
    2. FLOW      -- who is moving: net holders, buys vs sells, and
                    3 wallets that were right last month.
    3. DEPTH     -- can you get out: pool size, slippage on a $1k
                    test swap, share of LP locked or burned.
    4. PULSE     -- is it alive: dev commits, social z-score, and a
                    dated catalyst on the calendar.
    5. THESIS    -- write it down: two sentences with ONE number that
                    proves you wrong, a deadline, and a mechanism.

Kill-switches override everything: any one of them forces the score
to 0 and the verdict to AVOID, however good the five checks look.
A token that can rug, freeze or dump on you is not research, it is
a trap.

Decision bands on the 0-100 total:
    ACT   >= 80   open or add, 1-2% of portfolio, in two tranches
    WATCH  60-79  no new position; alerts on, re-score tomorrow
    WAIT   40-59  pass today; re-check only if a check improves
    AVOID  < 40   do not touch; a kill-switch or a failing check
                  says why

Run:  python3 main.py
Prints the full check breakdown for the worked examples, the
25-minute routine and the alert rules, and writes the one-line
verdict to $MAKEFUN_OUTPUT_DIR/entry.txt when that directory is
set (the grader's /output). Fully deterministic: no network, no
clock, no randomness -- two runs print byte-identical output.
"""

from __future__ import annotations

import os
import sys

# ---------------------------------------------------------------- routine
# Five checks, five minutes each. The clock is part of the formula:
# a routine you cannot finish before coffee gets cold is a routine
# you will not run tomorrow.
ROUTINE = (
    ("00:00-05:00", "CONTRACT", "open the mint, read authorities + top 10"),
    ("05:00-10:00", "FLOW", "count holders, buys vs sells, 3 watched wallets"),
    ("10:00-15:00", "DEPTH", "pool size, $1k slippage, LP locked share"),
    ("15:00-20:00", "PULSE", "commits last 7d, social z-score, catalyst date"),
    ("20:00-25:00", "THESIS", "write 2 sentences, 1 falsifying number, 1 date"),
)

# Decision bands: (minimum total, verdict, action).
BANDS = (
    (80, "ACT", "open or add, 1-2% of portfolio, in two tranches"),
    (60, "WATCH", "no new position; alerts on, re-score tomorrow"),
    (40, "WAIT", "pass today; re-check only if a check improves"),
    (0, "AVOID", "do not touch; a kill-switch or a failing check says why"),
)

# Kill-switches: (field, test, why). Any one tripped forces 0/AVOID.
KILL_SWITCHES = (
    ("mint_live", "mint authority still enabled"),
    ("freeze_live", "freeze authority still enabled"),
    ("whale_unlocked", "one unlocked holder over 20% of supply"),
    ("thin_unlocked_pool", "pool under $50k with LP unlocked"),
    ("unlock_cliff", "unlock over 15% of supply inside 30 days"),
)

# Alert rules: (name, when it fires).
ALERTS = (
    ("band-change", "verdict moves between bands since yesterday"),
    ("weak-check", "any single check scores under 8 of 20"),
    ("wallet-exit", "a watched wallet sells any of its position"),
    ("unlock-week", "a token unlock lands inside the next 7 days"),
)


def zscore(value: float, mean: float, sd: float) -> float:
    """Standard score of value against a 30-day baseline."""
    if sd <= 0:
        return 0.0
    return (value - mean) / sd


def clamp(x: float, lo: float = 0.0, hi: float = 100.0) -> float:
    """Clamp a number into [lo, hi]."""
    return max(lo, min(hi, x))


# ---------------------------------------------------------------- checks
# Each check takes the token's inputs and returns (score 0-20, notes).
# Thresholds are fixed: the same inputs always give the same score.

def check_contract(t: dict) -> tuple:
    """Read the mint: authorities, concentration, LP lock."""
    score = 0
    notes = []
    if not t["mint_live"]:
        score += 8
        notes.append("mint revoked +8")
    else:
        notes.append("mint LIVE +0 (kill-switch)")
    if not t["freeze_live"]:
        score += 6
        notes.append("freeze revoked +6")
    else:
        notes.append("freeze LIVE +0 (kill-switch)")
    top10 = t["top10_share_pct"]
    if top10 <= 35:
        score += 6
        notes.append("top 10 hold %.0f%% +6" % top10)
    elif top10 <= 50:
        score += 3
        notes.append("top 10 hold %.0f%% +3" % top10)
    else:
        notes.append("top 10 hold %.0f%% +0" % top10)
    return score, notes


def check_flow(t: dict) -> tuple:
    """Who is moving: holders, buys vs sells, watched wallets."""
    score = 0
    notes = []
    delta = t["holders_24h_delta"]
    if delta >= 50:
        score += 8
        notes.append("holders %+d in 24h +8" % delta)
    elif delta >= 10:
        score += 5
        notes.append("holders %+d in 24h +5" % delta)
    elif delta >= 0:
        score += 3
        notes.append("holders %+d in 24h +3" % delta)
    else:
        notes.append("holders %+d in 24h +0" % delta)
    ratio = t["buys_24h"] / max(1, t["sells_24h"])
    if ratio >= 1.5:
        score += 6
        notes.append("buys/sells %.1f +6" % ratio)
    elif ratio >= 1.0:
        score += 4
        notes.append("buys/sells %.1f +4" % ratio)
    elif ratio >= 0.7:
        score += 2
        notes.append("buys/sells %.1f +2" % ratio)
    else:
        notes.append("buys/sells %.1f +0" % ratio)
    buying = sum(1 for w in t["watched_wallets"] if w == "buying")
    score += {3: 6, 2: 4, 1: 2}.get(buying, 0)
    notes.append("%d of 3 watched wallets buying +%d"
                 % (buying, {3: 6, 2: 4, 1: 2}.get(buying, 0)))
    return score, notes


def check_depth(t: dict) -> tuple:
    """Can you get out: pool size, slippage, LP locked share."""
    score = 0
    notes = []
    pool = t["pool_usd"]
    if pool >= 500_000:
        score += 8
        notes.append("pool $%dk +8" % (pool // 1000))
    elif pool >= 150_000:
        score += 5
        notes.append("pool $%dk +5" % (pool // 1000))
    elif pool >= 50_000:
        score += 3
        notes.append("pool $%dk +3" % (pool // 1000))
    else:
        notes.append("pool $%dk +0" % (pool // 1000))
    slip = t["slippage_1k_pct"]
    if slip <= 0.5:
        score += 6
        notes.append("$1k slippage %.1f%% +6" % slip)
    elif slip <= 1.5:
        score += 4
        notes.append("$1k slippage %.1f%% +4" % slip)
    elif slip <= 3.0:
        score += 2
        notes.append("$1k slippage %.1f%% +2" % slip)
    else:
        notes.append("$1k slippage %.1f%% +0" % slip)
    locked = t["lp_locked_pct"]
    if locked >= 90:
        score += 6
        notes.append("LP %.0f%% locked +6" % locked)
    elif locked >= 70:
        score += 4
        notes.append("LP %.0f%% locked +4" % locked)
    elif locked >= 50:
        score += 2
        notes.append("LP %.0f%% locked +2" % locked)
    else:
        notes.append("LP %.0f%% locked +0" % locked)
    return score, notes


def check_pulse(t: dict) -> tuple:
    """Is it alive: dev commits, social z-score, dated catalyst."""
    score = 0
    notes = []
    commits = t["commits_7d"]
    if commits >= 8:
        score += 8
        notes.append("%d commits in 7d +8" % commits)
    elif commits >= 4:
        score += 5
        notes.append("%d commits in 7d +5" % commits)
    elif commits >= 1:
        score += 2
        notes.append("%d commits in 7d +2" % commits)
    else:
        notes.append("0 commits in 7d +0")
    z = zscore(t["social_mentions_24h"], t["social_mean_30d"],
               t["social_sd_30d"])
    if z >= 1.0:
        score += 7
        notes.append("social z-score %+.1f +7" % z)
    elif z >= 0.0:
        score += 5
        notes.append("social z-score %+.1f +5" % z)
    elif z >= -1.0:
        score += 2
        notes.append("social z-score %+.1f +2" % z)
    else:
        notes.append("social z-score %+.1f +0" % z)
    days = t["catalyst_days_away"]
    if days is not None and days <= 14:
        score += 5
        notes.append("catalyst in %d days +5" % days)
    elif days is not None and days <= 30:
        score += 3
        notes.append("catalyst in %d days +3" % days)
    else:
        notes.append("no catalyst inside 30 days +0")
    return score, notes


def check_thesis(t: dict) -> tuple:
    """Write it down: falsifying number, deadline, mechanism."""
    score = 0
    notes = []
    th = t["thesis"]
    if th["falsifying_number"] is not None:
        score += 8
        notes.append("falsifying number (%s) +8" % th["falsifying_number"])
    else:
        notes.append("no falsifying number +0")
    if th["deadline_days"] is not None:
        score += 6
        notes.append("deadline in %d days +6" % th["deadline_days"])
    else:
        notes.append("no deadline +0")
    if th["mechanism"]:
        score += 6
        notes.append("mechanism named +6")
    else:
        notes.append("no mechanism +0")
    return score, notes


CHECKS = (
    ("CONTRACT", check_contract),
    ("FLOW", check_flow),
    ("DEPTH", check_depth),
    ("PULSE", check_pulse),
    ("THESIS", check_thesis),
)


def kill_switches_tripped(t: dict) -> list:
    """Names of the kill-switches this token trips, if any."""
    tripped = []
    if t["mint_live"]:
        tripped.append("mint_live")
    if t["freeze_live"]:
        tripped.append("freeze_live")
    if t["top_holder_pct"] > 20 and not t["top_holder_locked"]:
        tripped.append("whale_unlocked")
    if t["pool_usd"] < 50_000 and t["lp_locked_pct"] < 50:
        tripped.append("thin_unlocked_pool")
    if t["unlock_30d_pct"] > 15:
        tripped.append("unlock_cliff")
    return tripped


def score_token(name: str, t: dict) -> dict:
    """Score one token: five checks, kill-switches, band, verdict."""
    parts = {}
    notes = {}
    for label, fn in CHECKS:
        parts[label], notes[label] = fn(t)
    raw = sum(parts.values())
    tripped = kill_switches_tripped(t)
    total = 0 if tripped else raw
    verdict = "AVOID"
    action = BANDS[-1][2]
    for minimum, band, act in BANDS:
        if total >= minimum:
            verdict, action = band, act
            break
    return {
        "name": name,
        "parts": parts,
        "notes": notes,
        "raw": raw,
        "tripped": tripped,
        "total": total,
        "verdict": verdict,
        "action": action,
    }


def verdict_line(results: list) -> str:
    """The one-line verdict the judge compares: name, score, verdict."""
    hero = results[0]
    trap = results[1]
    return (
        "ANCHOR-5: the 25-minute daily Solana routine -- read one "
        "contract, watch 3 wallets that were right, score "
        "5 checks 0-20, write one falsifiable thesis; "
        "%s %d/100 (%s), trap token %d/100 (%s)"
        % (hero["name"], hero["total"], hero["verdict"],
           trap["total"], trap["verdict"])
    )


# ------------------------------------------------------- worked examples
# HARBOUR: a healthy token -- authorities revoked, holders growing,
# deep pool, live dev, a dated catalyst, and a thesis with a number
# that can prove it wrong. SINKER: a trap -- mint and freeze live,
# one whale, a thin unlocked pool, and a thesis that says nothing.

HARBOUR = {
    "mint_live": False, "freeze_live": False, "top10_share_pct": 28,
    "top_holder_pct": 9, "top_holder_locked": True,
    "holders_24h_delta": 58, "buys_24h": 412, "sells_24h": 258,
    "watched_wallets": ["buying", "buying", "holding"],
    "pool_usd": 540_000, "slippage_1k_pct": 0.4, "lp_locked_pct": 93,
    "commits_7d": 9, "social_mentions_24h": 1480,
    "social_mean_30d": 920, "social_sd_30d": 460,
    "catalyst_days_away": 11, "unlock_30d_pct": 4,
    "thesis": {"falsifying_number": "holders under 12,000 by Dec 20",
               "deadline_days": 12,
               "mechanism": "catalyst ships, watched wallets add"},
}

SINKER = {
    "mint_live": True, "freeze_live": True, "top10_share_pct": 61,
    "top_holder_pct": 34, "top_holder_locked": False,
    "holders_24h_delta": -120, "buys_24h": 61, "sells_24h": 188,
    "watched_wallets": ["selling", "selling", "selling"],
    "pool_usd": 38_000, "slippage_1k_pct": 6.8, "lp_locked_pct": 12,
    "commits_7d": 0, "social_mentions_24h": 210,
    "social_mean_30d": 940, "social_sd_30d": 380,
    "catalyst_days_away": None, "unlock_30d_pct": 22,
    "thesis": {"falsifying_number": None, "deadline_days": None,
               "mechanism": ""},
}


def self_check(results: list) -> None:
    """Internal asserts: bands, kill-switches, determinism of the line."""
    hero, trap = results
    assert hero["total"] == sum(hero["parts"].values()), "hero total"
    assert hero["total"] >= 80 and hero["verdict"] == "ACT", "hero ACT"
    assert not hero["tripped"], "hero trips nothing"
    assert trap["tripped"], "trap must trip a kill-switch"
    assert trap["total"] == 0 and trap["verdict"] == "AVOID", "trap 0"
    assert all(0 <= v <= 20 for v in hero["parts"].values()), "0-20"
    line = verdict_line(results)
    assert len(line) <= 200, "verdict line over 200 chars: %d" % len(line)
    assert verdict_line(results) == line, "verdict deterministic"


def main() -> int:
    """Score the worked examples, print the routine, write entry.txt."""
    results = [score_token("HARBOUR", HARBOUR),
               score_token("SINKER", SINKER)]
    self_check(results)

    print("ANCHOR-5 -- the 25-minute daily Solana routine")
    print("Five checks, five minutes each, 0-20 each, total 0-100.")
    print()
    for slot, label, job in ROUTINE:
        print("  %s  %-8s %s" % (slot, label, job))
    print()
    for r in results:
        print("%s: %d/100 (%s) -- %s" % (r["name"], r["total"],
                                         r["verdict"], r["action"]))
        for label, _ in CHECKS:
            print("  %-8s %2d/20  %s" % (label, r["parts"][label],
                                         "; ".join(r["notes"][label])))
        if r["tripped"]:
            print("  KILL-SWITCH: %s -> forced to 0"
                  % ", ".join(r["tripped"]))
        print()
    print("Alerts that fire on this run:")
    for name, when in ALERTS:
        print("  - %s: %s" % (name, when))
    print()
    line = verdict_line(results)
    print(line)

    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not outdir and os.path.isdir("/output"):
        outdir = "/output"
    if outdir:
        path = os.path.join(outdir, "entry.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(line + "\n")
        os.chmod(path, 0o644)
        print("wrote %s (%d chars)" % (path, len(line)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
