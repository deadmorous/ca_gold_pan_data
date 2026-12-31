"""Calibration of the distance between runs of one rule (vibe 000014, A3): same-rule pairs of
tagged runs of the same size and protocol (one run per trajectory), with compatible tags or
conflicting tags (both tagged in a behaviour aspect, neither tag set containing the other;
a subset counts as compatible: one run tagged more fully); distances under candidate signatures.

    PYTHONPATH=ca_gold_pan/python:build/release/ca_gold_pan/python/module \
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-31_similar-runs/calibrate.py
"""
import itertools
from pathlib import Path

import numpy as np

from ca_gold_pan.catalog import Catalog

HERE = Path(__file__).resolve().parent
ASPECTS = ("moving_structures", "texture", "dynamics", "periods")
SERIES = ("activity", "state_entropy", "occupied", "extent", "ctx_entropy", "spatial_corr_d1")
FINALS = ("period_hist_final", "dominant_state_frac_final", "ctx_entropy_s2_final",
          "spatial_corr_final", "shift_match_final")
SCALE = {"spatial_corr_d1": 2.0, "spatial_corr_final": 2.0}    # values in [-1, 1]


def load():
    con = Catalog(HERE.parent.parent).connect()
    cols = ["scan", "run_index", "rule", "init_recipe", "seed", "width", "height", "steps",
            "time_bins",
            "cycle_period", *ASPECTS, *SERIES, *FINALS]
    rel = con.sql(f"SELECT {', '.join(cols)} FROM runs_marked WHERE scan IS NOT NULL AND ("
                  + " OR ".join(f"{a} IS NOT NULL" for a in ASPECTS) + ")")
    runs, seen = [], set()
    for row in rel.fetchall():      # one run per trajectory (scans repeat trajectories)
        r = dict(zip(cols, row))
        key = (r["rule"], r["init_recipe"], r["width"], r["height"], r["seed"], r["steps"])
        if key not in seen:
            seen.add(key)
            runs.append(r)
    return runs


def groups(run, names):
    out = {}
    for n in names:
        v = run[n]
        v = np.array([np.nan if x is None else x for x in (v if isinstance(v, list) else [v])],
                     float) / SCALE.get(n, 1.0)
        out[n] = v
    return out


def group_diff(a, b):
    d = np.abs(a - b)
    both = np.isnan(a) & np.isnan(b)
    one = np.isnan(a) ^ np.isnan(b)
    d[both] = 0.0
    d[one] = 1.0
    return d


def distances(r, s, names):
    """Per group: the mean absolute difference."""
    ga, gb = groups(r, names), groups(s, names)
    return {n: float(group_diff(ga[n], gb[n]).mean()) for n in names}


def library_distance(r, s):
    """The distance of ca_gold_pan.similar (the groups as implemented)."""
    from ca_gold_pan import similar
    g = similar.groups({n: [r[n], s[n]] for n in similar.COLUMNS})
    return float(similar.distances(g, 0, np.array([1]))[0])


def relation(r, s):
    same, conflict = 0, 0
    for a in ASPECTS:
        if r[a] is not None and s[a] is not None:
            x, y = set(r[a]), set(s[a])
            if x <= y or y <= x:    # equal, or one tagged more fully than the other
                same += 1
            else:
                conflict += 1
    if conflict:
        return "conflict"
    return "same" if same else None


def main():
    runs = load()
    pairs = []
    for r, s in itertools.combinations(runs, 2):
        if (r["rule"], r["width"], r["height"], r["steps"], r["time_bins"]) != (
                s["rule"], s["width"], s["height"], s["steps"], s["time_bins"]):
            continue
        rel = relation(r, s)
        if rel is None:
            continue
        cyc = (r["cycle_period"] or 0) == (s["cycle_period"] or 0)
        pairs.append((rel, cyc, {**distances(r, s, SERIES + FINALS),
                                 "library": library_distance(r, s)}, r, s))
    print(f"tagged runs {len(runs)}; same-rule, same-size pairs: {len(pairs)} "
          f"(same {sum(p[0] == 'same' for p in pairs)}, "
          f"conflict {sum(p[0] == 'conflict' for p in pairs)}); "
          f"different cycle period: {sum(not p[1] for p in pairs)} "
          f"(conflict {sum(not p[1] and p[0] == 'conflict' for p in pairs)})")
    candidates = {
        "library (each series a group, the finals one group)": ("library",),
        "max over all columns as groups": SERIES + FINALS,
        "max over series": SERIES,
        "max over finals": FINALS,
    }
    for label, names in candidates.items():
        print(f"\n== {label}")
        d = {"same": [], "conflict": []}
        for rel, cyc, g, r, s in pairs:
            d[rel].append(max(g[n] for n in names) if cyc else np.inf)
        for rel in d:
            a = np.array(d[rel])
            fin = a[np.isfinite(a)]
            print(f"  {rel:8} pairs {len(a):4}, different cycle {np.sum(~np.isfinite(a)):3}; "
                  f"distance quantiles 1/5/10/25/50 %: "
                  f"{np.round(np.quantile(fin, [.01, .05, .1, .25, .5]), 3).tolist()}")
        for delta in (0.01, 0.02, 0.03, 0.05, 0.075, 0.1):
            c = np.mean(np.array(d["conflict"]) <= delta)
            s = np.mean(np.array(d["same"]) <= delta)
            print(f"  delta {delta:5}: conflicting pairs under it {100 * c:5.1f} %, "
                  f"same-tag pairs {100 * s:5.1f} %")
    # The conflicting pairs closest under the first candidate.
    names = ("library",)
    close = sorted(((max(g[n] for n in names), r, s, g) for rel, cyc, g, r, s in pairs
                    if rel == "conflict" and cyc), key=lambda x: x[0])[:10]
    print("\n== closest conflicting pairs (max over all groups): distance, runs, the group "
          "deciding it, tags")
    for dist, r, s, g in close:
        top = max((k for k in g if k != "library"), key=g.get)
        tags = lambda x: "; ".join(f"{a}={','.join(x[a])}" for a in ASPECTS if x[a])
        print(f"  {dist:.3f} {r['scan']}:{r['run_index']} {s['scan']}:{s['run_index']} ({top})"
              f"\n      {tags(r)}\n      {tags(s)}")




def islands_examples(deltas=(0.01, 0.02, 0.03, 0.04, 0.05, 0.075)):
    """Representatives per rule of scan islands-examples (its runs in ordinal order), per
    delta."""
    from ca_gold_pan import similar
    con = Catalog(HERE.parent.parent).connect()
    names = ", ".join(similar.COLUMNS)
    rules = con.sql("SELECT DISTINCT rule_origin FROM runs WHERE scan = 'islands-examples' "
                    "ORDER BY 1").fetchall()
    print(f"\n== islands-examples: runs and representatives per delta")
    print(f"  {'rule':45} {'runs':>5} " + " ".join(f"{d:>6}" for d in deltas))
    for (origin,) in rules:
        rel = con.sql(f"SELECT {names} FROM runs WHERE scan = 'islands-examples' AND "
                      f"rule_origin = ? ORDER BY run_index", params=[origin])
        cols = dict(zip(rel.columns, map(list, zip(*rel.fetchall()))))
        g = similar.groups(cols)
        counts = [int(np.sum(similar.representatives(g, d) == np.arange(len(g))))
                  for d in deltas]
        name = origin.split("/rules/")[-1]
        print(f"  {name:45} {len(g):5} " + " ".join(f"{c:6}" for c in counts))


if __name__ == "__main__":
    main()
    islands_examples()
