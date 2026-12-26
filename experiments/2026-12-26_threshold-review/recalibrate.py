# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""The chaotic stop (experiment 2026-12-26_chaotic-stop, stop16.py) against the verdicts of
looser tests: vanished {period: 64, cells: 64}, chaotic {memory: 0.3}. Runs stopped that the
new tests keep, tagged ones among them, chaotic runs missed, and the time with the stop over
the time with lookahead alone (the new verdicts' shares).

    PYTHONPATH=ca_gold_pan/python:build/release/ca_gold_pan/python/module \\
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-26_threshold-review/recalibrate.py

(from the graph_computation checkout, with the data repository next to it).
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "2026-12-26_chaotic-stop"))
import stop16  # noqa: E402
from features import chaotic_sql, connect, vanished_sql  # noqa: E402

VANISHED = dict(period=64, cells=64)
CHAOTIC = dict(memory=0.3)


def main():
    variants = [(4, 4, 3, 0.55, c, m) for c in (0.15, 0.2) for m in (0.05, 0.1, 0.15, 0.2, 0.25)]
    variants += [(3, 3, 2, 0.55, 0.15, 0.1), (5, 5, 3, 0.55, 0.15, 0.1)]
    f = connect()
    cat = stop16.Catalog(stop16.DATA).connect()
    scans = [f"corpus1-{n}{k}" for n in (2, 3, 4, 5) for k in "ns"]
    totals = {v: np.zeros(5, dtype=np.int64) for v in variants}
    times = {v: [] for v in variants}
    shares = []
    for scan in scans:
        d = stop16.load(cat, scan)
        new = dict(f.execute(f"""
            SELECT run_index, CASE WHEN coalesce({vanished_sql(**VANISHED)}, false) THEN 'vanished'
                                   WHEN {chaotic_sql(**CHAOTIC)} THEN 'chaotic' ELSE 'kept' END
            FROM f WHERE scan = '{scan}'""").fetchall())
        d["verdict"] = np.array([new[i] for i in d["run_index"]])
        kept, chaotic = d["verdict"] == "kept", d["verdict"] == "chaotic"
        shares.append((scan, kept.mean(), chaotic.mean(), (d["verdict"] == "vanished").mean()))
        for v in variants:
            s = stop16.stop_steps(d, *v)
            st = s > 0
            totals[v] += [kept.sum(), (st & kept).sum(), (st & kept & d["tagged"]).sum(),
                          chaotic.sum(), (~st & chaotic).sum()]
            times[v].append(stop16.scan_time(d, int(scan[8]), s))
        print(f"{scan} done", file=sys.stderr, flush=True)
    print("New verdicts (kept / chaotic / vanished):")
    for scan, k, c, v in shares:
        print(f"  {scan}: {k:.3f} / {c:.3f} / {v:.3f}")
    print(f"\n{'bins':>5} {'k':>2} {'act corr mem':>15} | {'kept stopped':>14} {'tagged':>6} "
          f"{'chaotic missed':>15} | time with stop: " + " ".join(s[8:] for s in scans))
    for v in variants:
        kept, ks, kt, ch, cm = totals[v]
        print(f"{v[0]:2d}-{v[1]:<2d} {v[2]:2d} {' '.join(map(str, v[3:])):>15} | {ks:6d} "
              f"{100 * ks / kept:6.3f}% {kt:6d} {cm:7d} {100 * cm / ch:6.2f}% | "
              + " ".join(f"{t:4.2f}" for t in times[v]))


if __name__ == "__main__":
    main()
