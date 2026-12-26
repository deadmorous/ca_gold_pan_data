# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Flag trivial runs of a scan: `vanished` and `chaotic` (see README.md).

    source path/to/graph_computation/ca_gold_pan/python/env.sh
    python3 flags.py                 # writes flags.csv, prints shares and the known-runs check

Reads the catalog with `ca_gold_pan sql` ($CA_GOLD_PAN_CMD, else `ca_gold_pan` through bash).
"""
import collections
import csv
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAN = "corpus1-5s"

# vanished: a cycle within VANISH_STEPS steps, an almost empty end, and the end still or
# blinking (period <= VANISH_PERIOD): fireworks from a pixel cycle at once and look empty
# (few dots) but keep replicating with period 32 or 62.
# Or, at any time: a blank end (one state on BLANK_DOMINANT of the cells: nothing, or one
# tiny remnant such as a 2x2 square), still or blinking.
# Or a uniform field (one state on UNIFORM_DOMINANT of the cells) cycling with any period:
# all cells switch state together, with period 3 or 4 (205390), added after the review.
VANISH_STEPS = 20
EMPTY_DOMINANT = 0.99
VANISH_PERIOD = 2
BLANK_DOMINANT = 0.999
UNIFORM_DOMINANT = 0.9999
# chaotic: judged on the last third of the time bins.
CHAOS_ACTIVITY = 0.3   # mean activity above
CHAOS_CORR = 0.2       # |neighbour correlation| below, in every bin (0.1 before the
                       # review: chaos with a dominant state, 238330, has 0.12-0.18)
CHAOS_MI = 0.1         # temporal mutual information (lag 1) below, in every bin
CHAOS_STEADY = 0.01    # standard deviation of activity over the bins below

QUERY = f"""
WITH x AS (
  SELECT run_index, init_name, trajectory, cycle_start, cycle_period,
         dominant_state_frac_final AS dom,
         tail_mean(activity, 1/3) AS act,
         list_max(list_transform(series_tail(spatial_corr_d1, 1/3), lambda v: abs(v))) AS corr,
         list_max(series_tail(temporal_mi_lag1, 1/3)) AS mi,
         list_stddev_samp(series_tail(activity, 1/3)) AS act_sd
  FROM runs WHERE scan = '{SCAN}')
SELECT *,
  (cycle_start >= 0 AND (dom >= {UNIFORM_DOMINANT} OR (cycle_period <= {VANISH_PERIOD}
   AND ((cycle_start <= {VANISH_STEPS} AND dom >= {EMPTY_DOMINANT}) OR dom >= {BLANK_DOMINANT}))))
   AS vanished,
  (cycle_start < 0 AND act > {CHAOS_ACTIVITY} AND corr < {CHAOS_CORR} AND mi < {CHAOS_MI}
   AND act_sd < {CHAOS_STEADY}) AS chaotic
FROM x ORDER BY run_index
"""


def command() -> list[str]:
    cmd = os.environ.get("CA_GOLD_PAN_CMD")
    return shlex.split(cmd) if cmd else ["bash", "-c", 'ca_gold_pan "$@"', "ca_gold_pan"]


def sql(query: str) -> tuple[list[str], list[list]]:
    r = subprocess.run(command() + ["sql", "--json", "--page-size", "0", query],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(r.stderr.strip())
    data = json.loads(r.stdout)
    return [c["name"] for c in data["columns"]], data["rows"]


def main():
    names, rows = sql(QUERY)
    col = {n: i for i, n in enumerate(names)}
    with open(HERE / "flags.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["run", "init_name", "vanished", "chaotic", "cycle_start", "cycle_period", "dom", "act",
                    "corr", "mi", "act_sd"])
        for r in rows:
            w.writerow([f"{SCAN}:{r[col['run_index']]}", r[col["init_name"]],
                        int(r[col["vanished"]]), int(r[col["chaotic"]]), r[col["cycle_start"]],
                        r[col["cycle_period"]]]
                       + [None if r[col[k]] is None else round(r[col[k]], 4)
                          for k in ("dom", "act", "corr", "mi", "act_sd")])

    # shares per start
    by_start = collections.defaultdict(lambda: [0, 0, 0])
    for r in rows:
        s = by_start[r[col["init_name"]]]
        s[0] += 1
        s[1] += r[col["vanished"]]
        s[2] += r[col["chaotic"]]
    print(f"{'start':18s} {'runs':>7s} {'vanished':>9s} {'chaotic':>8s} {'kept':>6s}")
    tot = [0, 0, 0]
    for start in sorted(by_start):
        n, v, c = by_start[start]
        tot = [a + b for a, b in zip(tot, (n, v, c))]
        print(f"{start:18s} {n:7d} {v / n:9.3f} {c / n:8.3f} {(n - v - c) / n:6.3f}")
    n, v, c = tot
    print(f"{'all':18s} {n:7d} {v / n:9.3f} {c / n:8.3f} {(n - v - c) / n:6.3f}")

    # known runs: tags of current marks (any author) of the flagged trajectories
    _, tagged = sql(f"""
        SELECT r.run_index, string_agg(DISTINCT t.tag, ' ' ORDER BY t.tag)
        FROM runs r JOIN tags_long t ON t.target = r.trajectory
        WHERE r.scan = '{SCAN}' AND t.aspect <> 'periods' GROUP BY r.run_index""")
    tags = {idx: ts.split() for idx, ts in tagged}
    flag = {r[col["run_index"]]: ("vanished" if r[col["vanished"]] else
                                  "chaotic" if r[col["chaotic"]] else None) for r in rows}
    for name in ("vanished", "chaotic"):
        hidden = [i for i in tags if flag.get(i) == name]
        count = collections.Counter(t for i in hidden for t in tags[i])
        print(f"\n{name}: hides {len(hidden)} of {len(tags)} tagged runs; their tags:")
        print("  " + ", ".join(f"{t} {k}" for t, k in count.most_common()))
        for i in hidden:
            print(f"  {SCAN}:{i}: {' '.join(tags[i])}")


if __name__ == "__main__":
    main()
