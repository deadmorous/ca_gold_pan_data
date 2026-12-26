# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Probe series for the calibration of a chaotic stop (vibe 000011, 3c-2): runs of corpus1
measured again with the metrics of the chaotic test on 100 time bins of 10 steps, i.e. what a
probe every 10 steps sees. 16 384 random runs per scan plus every tagged run; writes
probes.parquet with the rescan's verdict (dull_reason) and the tags.

    cd path/to/graph_computation && PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module \\
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-26_chaotic-stop/probes.py
"""
import dataclasses
import json
import time
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from ca_gold_pan import run as run_mod
from ca_gold_pan.catalog import Catalog
from ca_gold_pan.labels import Labels
from ca_gold_pan.scan_spec import ScanSpec

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent
SAMPLE = 16384
BINS = 100
METRICS = ("activity", "state_entropy", "global_cycle", "spatial_corr", "temporal_mi")
SERIES = ("activity", "state_sumsq", "state_entropy", "spatial_corr_d1", "temporal_mi_lag1")
SCALARS = ("cycle_start", "cycle_period")


def main():
    con = Catalog(DATA).connect()
    store = Labels(DATA / "labels").store
    tagged = dict(con.execute("""
        SELECT target, string_agg(DISTINCT aspect || ':' || tag, ' ' ORDER BY aspect || ':' || tag)
        FROM tags_long WHERE aspect <> 'periods' GROUP BY target""").fetchall())
    con.execute("CREATE TABLE tagged (trajectory VARCHAR, tags VARCHAR)")
    con.executemany("INSERT INTO tagged VALUES (?, ?)", list(tagged.items()))
    tables = []
    for n in (2, 3, 4, 5):
        for k in "ns":
            scan = f"corpus1-{n}{k}"
            spec = ScanSpec.from_json(json.loads((DATA / "scans" / scan / "spec.json").read_text()))
            rows = con.execute(f"""
                SELECT run_index, dull_reason, t.tags FROM runs_all r
                LEFT JOIN tagged t USING (trajectory)
                WHERE scan = '{scan}' AND (hash(run_index, 'probe') % 1000000 <
                      1000000.0 * {SAMPLE} / (SELECT count(*) FROM runs_all WHERE scan = '{scan}')
                      OR t.tags IS NOT NULL)
                ORDER BY run_index""").fetchall()
            runs = [spec.run_at(i) for i, _, _ in rows]
            protocol = dataclasses.replace(spec.protocol, time_bins=BINS, metrics=METRICS)
            t0 = time.perf_counter()
            cols = {name: [None] * len(runs) for name in SERIES + SCALARS}
            for batch in run_mod.run_batches(runs, protocol, store, threads=0):
                for name in cols:
                    values = batch.columns[name]
                    for k_, pos in enumerate(batch.positions):
                        cols[name][pos] = values[k_]
            print(f"{scan}: {len(runs)} runs, {time.perf_counter() - t0:.0f} s", flush=True)
            arrays = {
                "scan": pa.array([scan] * len(rows)),
                "run_index": pa.array([r[0] for r in rows], pa.int64()),
                "n": pa.array([n] * len(rows), pa.int8()),
                "area": pa.array([r.width * r.height for r in runs], pa.int32()),
                "dull_reason": pa.array([r[1] for r in rows], pa.string()),
                "tags": pa.array([r[2] for r in rows], pa.string()),
            }
            for name in SCALARS:
                arrays[name] = pa.array(np.array(cols[name], dtype=np.int64))
            for name in SERIES:
                m = np.stack(cols[name]).astype(np.float32)
                arrays[name] = pa.FixedSizeListArray.from_arrays(
                    pa.array(m.reshape(-1), mask=~np.isfinite(m.reshape(-1))), BINS)
            tables.append(pa.table(arrays))
    pq.write_table(pa.concat_tables(tables), HERE / "probes.parquet", compression="zstd")


if __name__ == "__main__":
    main()
