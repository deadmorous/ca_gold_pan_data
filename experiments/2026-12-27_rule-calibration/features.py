# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rule features (ca::analysis, vibe 000013) of every corpus1 rule: rules.parquet, one row
per rule, per-state and per-start features as lists.

    cd path/to/graph_computation && PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module \\
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-27_rule-calibration/features.py
"""
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

import _ca_gold_pan as core
from ca_gold_pan.catalog import Catalog

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent


def main():
    con = Catalog(DATA).connect()
    rows = con.execute("""SELECT DISTINCT scan, rule FROM runs_all
                          WHERE scan LIKE 'corpus1-%' ORDER BY scan, rule""").fetchall()
    scans = [r[0] for r in rows]
    codes = [r[1] for r in rows]
    t = time.time()
    columns = core.rule_features(codes)
    print(f"{len(codes)} rules in {time.time() - t:.1f} s")
    table = pa.table({"scan": scans, "rule": codes, **columns})
    pq.write_table(table, HERE / "rules.parquet")


if __name__ == "__main__":
    main()
