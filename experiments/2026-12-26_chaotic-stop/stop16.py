# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""A chaotic stop at the boundaries of the protocol's 16 time bins (every 62.5 steps), from
the metrics the judging pass measures anyway: no probe of its own. Evaluated on every run of
the corpus1 rescan (runs_all), against the full tests' verdicts.

The stop test at the end of bin e over the k bins e-k+1..e: no cycle detected by then
(cycle_start + cycle_period > step), activity / (1 - Σp²) > act (means), |corr| < corr and
MI/H < mem in every bin, sd of the k bins' activity < 0.03 * activity * sqrt(4096 / area).
Probes at the ends of bins first..last.

    cd path/to/graph_computation && PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module \\
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-26_chaotic-stop/stop16.py
"""
import sys
from pathlib import Path

import numpy as np

from ca_gold_pan.catalog import Catalog

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent
STEPS, BINS = 1000, 16
END = [STEPS * (b + 1) // BINS for b in range(BINS)]       # last step of each bin
SERIES = ("activity", "state_sumsq", "state_entropy", "spatial_corr_d1", "temporal_mi_lag1")
COST = {2: dict(vanished=10.7, chaotic=32.9, kept=20.0, rest=46.6 - 20.0 + 8.9),
        5: dict(vanished=10.3, chaotic=27.9, kept=35.7, rest=78.0 - 35.7 + 22.5)}


def load(con, scan):
    rows = con.execute(f"""
        SELECT run_index, coalesce(dull_reason, 'kept') AS verdict, width * height AS area, cycle_start,
               cycle_period, t.target IS NOT NULL AS tagged, {', '.join(SERIES)}
        FROM runs_all r LEFT JOIN (SELECT DISTINCT target FROM tags_long
                                   WHERE aspect <> 'periods') t ON t.target = r.trajectory
        WHERE scan = '{scan}'""").fetchnumpy()
    d = {"verdict": rows["verdict"].astype(str), "area": rows["area"].astype(np.float64),
         "tagged": np.asarray(rows["tagged"], dtype=bool),
         "run_index": rows["run_index"].astype(np.int64)}
    cs, cp = rows["cycle_start"].astype(np.int64), rows["cycle_period"].astype(np.int64)
    d["detected"] = np.where(cs >= 0, cs + cp, np.iinfo(np.int64).max)
    for c in SERIES:
        d[c] = np.array([np.asarray(v, dtype=np.float32) for v in rows[c]], dtype=np.float32)
    return d


def stop_steps(d, first, last, k, act_min=0.55, corr_max=0.2, mem_max=0.1):
    result = np.zeros(len(d["verdict"]), dtype=np.int64)
    for e in range(max(first, k - 1), last + 1):
        b = slice(e - k + 1, e + 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            act = np.nanmean(d["activity"][:, b], axis=1)
            noise = 1 - np.nanmean(d["state_sumsq"][:, b], axis=1)
            ok = (noise > 0) & (act / noise > act_min)
            ok &= np.all(np.abs(d["spatial_corr_d1"][:, b]) < corr_max, axis=1)
            ent = d["state_entropy"][:, b]
            ok &= np.all(np.where(ent > 0, d["temporal_mi_lag1"][:, b] / ent, 1) < mem_max, axis=1)
            sd = np.std(d["activity"][:, b], axis=1, ddof=1) if k > 1 else np.zeros(len(act))
            ok &= sd < 0.03 * act * np.sqrt(4096 / d["area"])
        ok &= d["detected"] > END[e]
        result[(result == 0) & ok] = END[e]
    return result


def scan_time(d, n, stops):
    c = COST[2 if n == 2 else 5]
    before = after = 0.0
    for v in ("vanished", "chaotic", "kept"):
        m = d["verdict"] == v
        full = c[v] + (c["rest"] if v == "kept" else 0)
        before += m.sum() * full
        after += np.where(stops[m] > 0, c[v] * stops[m] / STEPS, full).sum()
    return after / before


def main():
    variants = eval(sys.argv[1]) if len(sys.argv) > 1 else [
        (f, l, k, *m) for f, l, k in ((3, 3, 2), (3, 4, 2), (4, 4, 2), (4, 5, 2), (4, 4, 3),
                                      (5, 5, 3), (5, 6, 3), (5, 5, 4))
        for m in ((0.55, 0.2, 0.1), (0.55, 0.15, 0.05))]
    con = Catalog(DATA).connect()
    totals = {v: np.zeros(5, dtype=np.int64) for v in variants}
    times = {v: [] for v in variants}
    scans = [f"corpus1-{n}{k}" for n in (2, 3, 4, 5) for k in "ns"]
    for scan in scans:
        d = load(con, scan)
        kept, chaotic, vanished = (d["verdict"] == v for v in ("kept", "chaotic", "vanished"))
        for v in variants:
            s = stop_steps(d, *v)
            st = s > 0
            totals[v] += [kept.sum(), (st & kept).sum(), (st & kept & d["tagged"]).sum(),
                          chaotic.sum(), (~st & chaotic).sum()]
            times[v].append(scan_time(d, int(scan[8]), s))
        print(f"{scan} done", file=sys.stderr, flush=True)
    print(f"{'bins':>5} {'k':>2} {'act corr mem':>14} | {'kept stopped':>14} {'tagged':>6} "
          f"{'chaotic missed':>15} | time with stop: " + " ".join(s[8:] for s in scans))
    for v in variants:
        kept, ks, kt, ch, cm = totals[v]
        first, last, k = v[:3]
        m = v[3:] or (0.55, 0.2, 0.1)
        print(f"{first:2d}-{last:<2d} {k:2d} {' '.join(map(str, m)):>14} | {ks:6d} "
              f"{100 * ks / kept:6.3f}% {kt:6d} {cm:7d} {100 * cm / ch:6.2f}% | "
              + " ".join(f"{t:4.2f}" for t in times[v]))


if __name__ == "__main__":
    main()
