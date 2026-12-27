# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""The table features (features.py) of tagged fractal, filler and crystallization runs, on
the background of the run's recipe, against all corpus1 rules of the same space.

    PYTHONPATH=ca_gold_pan/python:build/release/ca_gold_pan/python/module \\
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-27_rule-table-spatial/check.py

(from the graph_computation checkout, with the data repository next to it).
"""
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from features import features, parse  # noqa: E402
from ca_gold_pan.catalog import Catalog  # noqa: E402

GROUPS = {"fractal": {"fractal", "fractal-fill", "sierpinski"}, "balloon": {"balloon"},
          "crystal": {"crystallization", "fast-crystallization"},
          "fill": {"dumb-fill", "slow-fill", "total-fill"}}
# Outer (background) state of the recipes; None: no uniform background.
OUTER = {"pixel-1": 0, "patch-5": 0, "disk-16": 0, "pixel-0-on-1": 1}


def background(init: str, n: int):
    base, flip = init.removesuffix("~flip"), init.endswith("~flip")
    if base not in OUTER:
        return None
    return n - 1 - OUTER[base] if flip else OUTER[base]


def main():
    con = Catalog(HERE.parent.parent).connect()
    tagged = con.execute("""
        SELECT r.rule, r.init_name, list(DISTINCT t.tag) FROM tags_long t
        JOIN runs_marked r ON r.trajectory = t.target GROUP BY ALL""").fetchall()
    runs = []
    for rule, init, tags in tagged:
        groups = [g for g, s in GROUPS.items() if s & set(tags)]
        if groups:
            runs.append((rule, init, groups[0], sorted(tags)))
    spaces = sorted({r[0].split(":")[0] for r in runs})
    pop = {}
    for sp in spaces:
        scan = f"corpus1-{sp}"
        rules = [r for (r,) in con.execute(
            f"SELECT DISTINCT rule FROM runs_all WHERE scan = '{scan}'").fetchall()]
        n = int(sp[:-1])
        pop[sp] = {v: [features(r, v) for r in rules] for v in sorted({0, 1, n - 1})}
        print(f"population {scan}: {len(rules)} rules", file=sys.stderr, flush=True)

    def rate(rows, key, fn=bool):
        return np.mean([fn(x[key]) for x in rows])

    print("Population (corpus1, per space and background v): share fixed | grow1 given fixed |"
          " xor given grow1 | affine >= 2 given grow1 | mean still | mean still_hi")
    for sp, byv in pop.items():
        for v, rows in byv.items():
            fx = [x for x in rows if x["fixed"]]
            g = [x for x in fx if x["grow1"]]
            print(f"  {sp} v={v}: {rate(rows, 'fixed'):.2f} | {rate(fx, 'grow1'):.2f} | "
                  f"{rate(g, 'xor'):.2f} | {np.mean([x['affine'] >= 2 for x in g]):.2f} | "
                  f"{np.mean([x['still'] for x in rows]):.2f} | {np.mean([x['still_hi'] for x in rows]):.2f}")

    print("\nTagged runs: features on the run's background, still as percentile in the population")
    agg = defaultdict(list)
    for rule, init, group, tags in sorted(runs, key=lambda r: (r[2], r[0])):
        sp = rule.split(":")[0]
        n = int(sp[:-1])
        v = background(init, n)
        vv = v if v is not None else 0
        x = features(rule, vv)
        prow = pop[sp].get(vv) or pop[sp][0]
        pct = lambda k: 100 * np.mean([p[k] < x[k] for p in prow])
        agg[group].append((v is not None, x))
        bg = f"v={v}" if v is not None else "noise"
        print(f"  {group:8} {rule:40} {init:18} {bg:6} fixed={int(x['fixed'])} grow1={int(x['grow1'])} "
              f"xor={int(x['xor'])} affine={x['affine']} still={x['still']:.2f} (p{pct('still'):.0f}) "
              f"still_hi={x['still_hi']:.2f} (p{pct('still_hi'):.0f}) nc={x['nochange']:.2f}  "
              f"{','.join(t for t in tags if not t.isdigit())}")


if __name__ == "__main__":
    main()
