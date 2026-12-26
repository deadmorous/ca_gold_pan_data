# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Features of the dull tests (ca::dull) for every corpus1 run of the rescan (runs_all), so
that the tests can be evaluated with other parameters: features.parquet. Checked: with the
default parameters, the verdicts equal the rescan's dull_reason for every run.

    cd path/to/graph_computation && PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module \\
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-26_threshold-review/features.py
"""
from pathlib import Path

from ca_gold_pan.catalog import Catalog

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent

# The tail: the last third of the 16 bins, ceil(16 / 3) = 6 bins (1-based 11..16).
FEATURES = """
CREATE TABLE f AS
WITH tagged AS (
    SELECT target, string_agg(DISTINCT aspect || ':' || tag, ' ' ORDER BY aspect || ':' || tag) AS tags
    FROM tags_long WHERE aspect <> 'periods' GROUP BY target)
SELECT scan, run_index, trajectory, rule, init_name, state_count AS n, width * height AS area,
       coalesce(dull_reason, 'kept') AS verdict, t.tags,
       cycle_start AS cs, cycle_period AS cp, dominant_state_frac_final AS dom,
       CAST(width * height - round(dominant_state_frac_final * width * height) AS BIGINT) AS off,
       list_avg(activity[11:16]) / (1 - list_avg(state_sumsq[11:16])) AS act_n,
       list_max(list_transform(spatial_corr_d1[11:16], lambda x: abs(x))) AS corr_max,
       list_count(spatial_corr_d1[11:16]) AS corr_n,
       list_max(list_transform(list_zip(temporal_mi_lag1[11:16], state_entropy[11:16]),
           lambda z: CASE WHEN z[2] > 0 THEN z[1] / z[2] ELSE 1 END)) AS mem_max,
       list_count(temporal_mi_lag1[11:16]) AS mem_n,
       list_stddev_samp(activity[11:16])
           / (list_avg(activity[11:16]) * sqrt(4096 / (width * height))) AS steady
FROM runs_all r LEFT JOIN tagged t ON t.target = r.trajectory
WHERE scan LIKE 'corpus1-%'
"""

# The tests as SQL expressions over f (ca/src/dull.cpp), with parameters. Nulls fail.
def vanished_sql(steps=20, dominant=0.99, period=2, cells=4) -> str:
    return (f"(cs >= 0 AND (off = 0 OR (cp <= {period} AND ((cs <= {steps} AND dom >= {dominant})"
            f" OR off <= {cells}))))")


def chaotic_sql(activity=0.55, corr=0.2, memory=0.1, steady=0.03) -> str:
    return (f"(cs < 0 AND coalesce(act_n > {activity}, false) AND corr_n = 6 "
            f"AND coalesce(corr_max < {corr}, false) AND mem_n = 6 "
            f"AND coalesce(mem_max < {memory}, false) AND coalesce(steady < {steady}, false))")


def connect():
    con = Catalog(DATA).connect()
    con.execute(f"CREATE TABLE f AS SELECT * FROM '{HERE / 'features.parquet'}'")
    return con


def main():
    con = Catalog(DATA).connect()
    con.execute(FEATURES)
    bad = con.execute(f"""
        SELECT count(*) FROM f WHERE verdict <>
            CASE WHEN coalesce({vanished_sql()}, false) THEN 'vanished'
                 WHEN {chaotic_sql()} THEN 'chaotic' ELSE 'kept' END""").fetchone()[0]
    total = con.execute("SELECT count(*) FROM f").fetchone()[0]
    print(f"{total} runs; verdicts differing from the rescan's: {bad}")
    con.execute(f"COPY f TO '{HERE / 'features.parquet'}' (FORMAT parquet, COMPRESSION zstd)")


if __name__ == "__main__":
    main()
