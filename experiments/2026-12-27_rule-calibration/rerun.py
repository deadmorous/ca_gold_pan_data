# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reruns a sample of corpus1 with full metrics (the rescan keeps none for runs ended by a
dull stop): per scan 2000 rules in a stable random order, all 9 recipes at seed 1, plus every
tagged corpus1 run. Verdicts from corpus1's drop tests, applied at the end (no stops, no
lookahead). For runs of the fill recipes, the mean-field prediction from the recipe's own
start. Output: runs.parquet, one row per run, tail features over the last third of the bins
as in the dull tests.

    cd path/to/graph_computation && PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module \\
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-27_rule-calibration/rerun.py
"""
import time
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

import _ca_gold_pan as core
from ca_gold_pan import run as run_mod
from ca_gold_pan.catalog import Catalog
from ca_gold_pan.spec import Protocol
from ca_gold_pan.store import RecipeStore

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent
RULES_PER_SCAN = 2000
DROP = [("vanished", {"period": 64, "cells": 64}), ("chaotic", {"memory": 0.3})]
VERDICTS = {-1: "kept", 0: "vanished", 1: "chaotic"}
METRICS = ("activity", "state_entropy", "global_cycle", "periods", "spatial_corr",
           "temporal_mi")
TAIL = slice(10, 16)    # bins 11..16 of 16: the last third, as ca::dull

SAMPLE = f"""
WITH sampled AS (
    SELECT scan, rule FROM (
        SELECT scan, rule, row_number() OVER (PARTITION BY scan ORDER BY hash(rule, 'calibration')) AS k
        FROM (SELECT DISTINCT scan, rule FROM runs_all WHERE scan LIKE 'corpus1-%'))
    WHERE k <= {RULES_PER_SCAN}),
tagged AS (
    SELECT target, string_agg(DISTINCT aspect || ':' || tag, ' ' ORDER BY aspect || ':' || tag) AS tags
    FROM tags_long WHERE aspect <> 'periods' GROUP BY target)
SELECT r.scan, r.run_index, r.trajectory, r.rule, r.init_recipe, r.init_name, r.seed,
       coalesce(r.dull_reason, 'kept') AS verdict_scan, coalesce(r.dull_step, 1000) AS steps_run,
       t.tags, s.rule IS NOT NULL AS sampled
FROM runs_all r
LEFT JOIN sampled s USING (scan, rule)
LEFT JOIN tagged t ON t.target = r.trajectory
WHERE r.scan LIKE 'corpus1-%' AND ((s.rule IS NOT NULL AND r.seed = 1) OR t.target IS NOT NULL)
ORDER BY r.scan, r.run_index
"""


def start_of(init_name: str, n: int) -> list[float] | None:
    """The shares of a fill recipe's initial state; None for seeded recipes."""
    base = init_name.removesuffix("~flip")
    if base == "fill-uniform":
        p = [1 / n] * n
    elif base == "fill-sparse":
        p = [0.9, 0.1] + [0.0] * (n - 2)
    else:
        return None
    return p[::-1] if init_name.endswith("~flip") else p


def prediction(code: str, p0: list[float]) -> tuple[float, float]:
    """Mean-field normalized activity and memory over the steps of the tail."""
    s = core.mean_field_series(code, p0, 1000)
    tail = slice(625, 1000)
    sumsq = (s["shares"][tail] ** 2).sum(axis=1).mean()
    act = s["activity"][tail].mean()
    return act / (1 - sumsq) if sumsq < 1 else float("nan"), float(s["memory"][tail].mean())


def tail_features(cols: dict, k: int) -> dict:
    act = cols["activity"][k][TAIL]
    sumsq = cols["state_sumsq"][k][TAIL]
    mi = cols["temporal_mi_lag1"][k][TAIL]
    h = cols["state_entropy"][k][TAIL]
    mem = np.where(h > 0, mi / np.where(h > 0, h, 1), 1.0)
    corr = cols["spatial_corr_d1"][k][TAIL]
    mean_act = act.mean()
    return {
        "act_n": mean_act / (1 - sumsq.mean()) if sumsq.mean() < 1 else float("nan"),
        "mem_mean": float(np.nanmean(mem)), "mem_max": float(np.nanmax(mem)),
        "corr_max": float(np.nanmax(np.abs(corr))) if np.isfinite(corr).any() else float("nan"),
        "steady": float(act.std(ddof=1) / mean_act) if mean_act > 0 else float("nan"),
        "lag_activity": [float(x) for x in cols["lag_activity"][k]],
        "cycle_start": int(cols["cycle_start"][k]), "cycle_period": int(cols["cycle_period"][k]),
        "dominant": float(cols["dominant_state_frac_final"][k]),
        "verdict_full": VERDICTS[int(cols["dull_test"][k])],
    }


def main():
    con = Catalog(DATA).connect()
    cur = con.execute(SAMPLE)
    names = [d[0] for d in cur.description]
    rows = [dict(zip(names, r)) for r in cur.fetchall()]
    print(f"{len(rows)} runs ({sum(r['sampled'] for r in rows)} sampled, "
          f"{sum(r['tags'] is not None for r in rows)} tagged)")

    runs = [run_mod.RunSpec(run_mod.given_rule(r["rule"], "inline"), r["init_recipe"],
                            r["init_name"], 64, 64, r["seed"]) for r in rows]
    store = RecipeStore.with_scratch(DATA)
    t = time.time()
    for batch in run_mod.run_batches(runs, Protocol(1000, 16, METRICS), store, 0,
                                     drop_tests=DROP):
        for k, i in enumerate(batch.positions):
            rows[i].update(tail_features(batch.columns, k))
    print(f"runs: {time.time() - t:.0f} s")

    t = time.time()
    cache: dict[tuple, tuple] = {}
    for r in rows:
        n = int(r["rule"][0])
        p0 = start_of(r["init_name"], n)
        if p0 is None:
            r["act_pred"] = r["mem_pred"] = None
            continue
        key = (r["rule"], tuple(p0))
        if key not in cache:
            cache[key] = prediction(r["rule"], p0)
        r["act_pred"], r["mem_pred"] = cache[key]
    print(f"predictions: {time.time() - t:.0f} s")
    pq.write_table(pa.Table.from_pylist(rows), HERE / "runs.parquet")


if __name__ == "__main__":
    main()
