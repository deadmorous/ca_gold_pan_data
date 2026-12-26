# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Variants of a chaotic stop on probes.parquet (run probes.py first): which runs each would
stop, against the verdicts of the full tests after 1000 steps, and the time saved.

A probe at step t (a multiple of 10) sees bins of 10 steps; the stop test over a window of
W steps is the chaotic test of ca::dull over the bins in (t - W, t], plus "no cycle detected
by t" (cycle_start + cycle_period > t). Steadiness: the sample standard deviation of the
activity of sub-windows of `sub` steps < `steady` * activity * sqrt(4096 / area).

    cd path/to/graph_computation && .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-26_chaotic-stop/stop.py
"""
import itertools
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
STEPS, BIN = 1000, 10

# ms per run per thread with lookahead (vibe 000011, 3c-1): judging pass per verdict, and
# the second pass of kept runs (all metrics minus the judging ones, plus stepping again).
COST = {2: dict(vanished=10.7, chaotic=32.9, kept=20.0, rest=46.6 - 20.0 + 8.9),
        5: dict(vanished=10.3, chaotic=27.9, kept=35.7, rest=78.0 - 35.7 + 22.5)}


def load():
    t = pq.read_table(HERE / "probes.parquet")
    d = {c: t.column(c).to_numpy(zero_copy_only=False) for c in
         ("scan", "n", "area", "dull_reason", "tags", "cycle_start", "cycle_period")}
    for c in ("activity", "state_sumsq", "state_entropy", "spatial_corr_d1", "temporal_mi_lag1"):
        col = t.column(c).combine_chunks()
        flat = col.flatten().to_numpy(zero_copy_only=False).astype(np.float64)
        d[c] = flat.reshape(len(t), -1)
    d["verdict"] = np.array([r or "kept" for r in d["dull_reason"]])
    d["detected"] = np.where(d["cycle_start"] >= 0, d["cycle_start"] + d["cycle_period"],
                             np.iinfo(np.int64).max)
    return d


def holds(d, t, window, sub, steady, act_min=0.55, corr_max=0.2, mem_max=0.1):
    """Per run: the stop test at probe step t."""
    e = t // BIN                    # bins [e - w, e) end at step t
    w = window // BIN
    b = slice(e - w, e)
    act = np.nanmean(d["activity"][:, b], axis=1)
    noise = 1 - np.nanmean(d["state_sumsq"][:, b], axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        ok = (noise > 0) & (act / noise > act_min)
        ok &= np.all(np.abs(d["spatial_corr_d1"][:, b]) < corr_max, axis=1)
        ent = d["state_entropy"][:, b]
        memory = np.where(ent > 0, d["temporal_mi_lag1"][:, b] / ent, 1.0)
        ok &= np.all(memory < mem_max, axis=1)
        s = sub // BIN
        means = d["activity"][:, b].reshape(len(act), w // s, s).mean(axis=2)
        sd = np.std(means, axis=1, ddof=1) if w // s > 1 else np.full(len(act), np.nan)
        ok &= sd < steady * act * np.sqrt(4096 / d["area"])
    return ok & (d["detected"] > t)


def stop_steps(d, first, window, sub, steady, last, *margins):
    """Per run: the step it stops at (probes at first, first + 10, ..., last), or 0."""
    result = np.zeros(len(d["n"]), dtype=np.int64)
    for t in range(max(first, window), min(STEPS, max(first, window, last)) + 1, BIN):
        new = (result == 0) & holds(d, t, window, sub, steady, *margins)
        result[new] = t
    return result


def scan_time(d, mask, stops):
    """Time with the stop over time without it (lookahead in both), from COST."""
    before = after = 0.0
    for v in ("vanished", "chaotic", "kept"):
        m = mask & (d["verdict"] == v)
        for n in np.unique(d["n"][m]):
            c = COST[2 if n == 2 else 5]
            mm = m & (d["n"] == n)
            full = c[v] + (c["rest"] if v == "kept" else 0)
            before += mm.sum() * full
            s = stops[mm]
            after += np.where(s > 0, c[v] * s / STEPS, full).sum()
    return after / before


def report(d, variants):
    scans = sorted(set(d["scan"]))
    kept, chaotic, vanished = (d["verdict"] == v for v in ("kept", "chaotic", "vanished"))
    tagged = d["tags"] != None  # noqa: E711
    print(f"runs {len(kept)}: kept {kept.sum()}, chaotic {chaotic.sum()}, vanished "
          f"{vanished.sum()}; tagged {tagged.sum()} (kept {(tagged & kept).sum()})")
    head = (f"{'first':>5} {'win':>4} {'sub':>4} {'steady':>6} {'last':>4} | {'act corr mem':>13} {'kept stopped':>14} "
            f"{'tagged':>6} {'van':>5} {'chaotic missed':>15} | time with stop: "
            + " ".join(s.removeprefix("corpus1-") for s in scans))
    print(head)
    for variant in variants:
        first, window, sub, steady, last = variant[:5]
        margins = variant[5:] or (0.55, 0.2, 0.1)
        s = stop_steps(d, *variant)
        st = s > 0
        times = " ".join(f"{scan_time(d, d['scan'] == sc, s):4.2f}" for sc in scans)
        print(f"{first:5d} {window:4d} {sub:4d} {steady:6.3f} {last:4d} | "
              f"{' '.join(map(str, margins)):>13} {(st & kept).sum():6d} {100 * (st & kept).sum() / kept.sum():6.2f}% "
              f"{(st & kept & tagged).sum():6d} {(st & vanished).sum():5d} "
              f"{(~st & chaotic).sum():7d} {100 * (~st & chaotic).sum() / chaotic.sum():6.2f}% | "
              f"{times}", flush=True)


def stopped_kept(d, variant, limit=40):
    s = stop_steps(d, *variant)
    m = (s > 0) & (d["verdict"] == "kept")
    print(f"\nKept runs stopped by {variant}: {m.sum()}; tagged ones:")
    for i in np.flatnonzero(m & (d["tags"] != None))[:limit]:  # noqa: E711
        print(f"  {d['scan'][i]} step {s[i]}: {d['tags'][i]}")


def main():
    d = load()
    grid = [(f, w, sub, st, f + extra)
            for f in (100, 200, 300, 500) for w in (60, 120, 180, 300) if w <= f
            for sub, st in ((10, 0.075), (60, 0.03)) if sub < w
            for extra in (0, 100, 1000)]
    report(d, grid if len(sys.argv) < 2 else eval(sys.argv[1]))


if __name__ == "__main__":
    main()
