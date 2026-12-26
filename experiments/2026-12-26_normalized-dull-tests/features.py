# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Per-run quantities the dull tests are built from, for every run of the corpus1 scans and
example-rules, into features.parquet (not kept in git: rebuild with this script).

    cd path/to/graph_computation && PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module .venv/bin/python \
        ../ca_gold_pan_data/experiments/2026-12-26_normalized-dull-tests/features.py
"""
from pathlib import Path

from ca_gold_pan.catalog import Catalog

HERE = Path(__file__).resolve().parent
TAIL = "1/3"

QUERY = f"""
COPY (
SELECT scan, run_index, trajectory, rule, init_name, CAST(left(rule, 1) AS INT) AS n,
       width, height, width * height AS area, seed,
       cycle_start, cycle_period, dominant_state_frac_final AS dom,
       round((1 - dominant_state_frac_final) * width * height) AS nondom,
       tail_mean(activity, {TAIL}) AS act,
       list_stddev_samp(series_tail(activity, {TAIL})) AS act_sd,
       list_max(list_transform(series_tail(spatial_corr_d1, {TAIL}), lambda v: abs(v))) AS corr,
       list_max(series_tail(temporal_mi_lag1, {TAIL})) AS mi,
       list_min(series_tail(state_entropy, {TAIL})) AS h_min,
       list_max(list_transform(list_zip(series_tail(temporal_mi_lag1, {TAIL}),
                                        series_tail(state_entropy, {TAIL})),
                               lambda z: CASE WHEN z[2] > 0 THEN z[1] / z[2] ELSE 1 END)) AS keep,
       damage_final, state_entropy_final AS h_final
FROM runs WHERE scan LIKE 'corpus1-%' OR scan = 'example-rules'
) TO '{HERE / "features.parquet"}' (FORMAT parquet)
"""

con = Catalog().connect()
con.execute(QUERY)
print(con.execute(f"SELECT scan, count(*) FROM '{HERE / 'features.parquet'}' GROUP BY 1 ORDER BY 1").fetchall())
