# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Looser parameters of the dull tests on corpus1 (features.parquet; run features.py first):
which kept runs each candidate would drop, per scan, and the tagged ones among them.

    cd path/to/graph_computation && PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module \\
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-26_threshold-review/review.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import chaotic_sql, connect, vanished_sql  # noqa: E402

SCANS = [f"corpus1-{n}{k}" for n in (2, 3, 4, 5) for k in "ns"]


def show(con, title, sql):
    print(f"\n## {title}\n")
    con.sql(sql).show(max_rows=200, max_width=250)


def grid(con, title, candidates):
    """candidates: (label, SQL condition); counts among kept runs, per scan."""
    cols = ",\n".join(f"count(*) FILTER (scan = '{s}' AND {{c}}) AS \"{s[8:]}\"" for s in SCANS)
    rows = []
    for label, cond in candidates:
        rows.append(f"""SELECT '{label}' AS candidate, count(*) FILTER ({cond}) AS dropped,
            round(100.0 * count(*) FILTER ({cond}) / count(*), 2) AS pct_kept,
            count(*) FILTER ({cond} AND tags IS NOT NULL) AS tagged, {cols.format(c=cond)}
            FROM f WHERE verdict = 'kept'""")
    show(con, title, " UNION ALL ".join(rows))


def tagged(con, title, cond, base):
    show(con, title, f"""
        SELECT scan, run_index, cs, cp, off, round(act_n, 2) act_n, round(corr_max, 3) corr,
               round(mem_max, 3) mem, round(steady, 3) steady, tags
        FROM f WHERE verdict = 'kept' AND {cond} AND NOT {base} AND tags IS NOT NULL
        ORDER BY scan, run_index""")


def main():
    con = connect()
    kept = "verdict = 'kept'"
    show(con, "Kept runs by state count", f"""
        SELECT n, count(*) kept, count(*) FILTER (tags IS NOT NULL) tagged FROM f WHERE {kept}
        GROUP BY ALL ORDER BY ALL""")

    # ---- vanished
    show(con, "Kept runs ending nearly blank (>= 99 % one state, cycle): period by cells off", f"""
        SELECT CASE WHEN cp <= 2 THEN '1-2' WHEN cp <= 4 THEN '3-4' WHEN cp <= 8 THEN '5-8'
                    ELSE '9-64' END AS period,
               count(*) FILTER (off <= 8) "5-8", count(*) FILTER (off > 8 AND off <= 16) "9-16",
               count(*) FILTER (off > 16 AND off <= 32) "17-32",
               count(*) FILTER (off > 32 AND off <= 64) "33-64", count(*) FILTER (off > 64) ">64",
               count(*) FILTER (tags IS NOT NULL) tagged
        FROM f WHERE {kept} AND cs >= 0 AND dom >= 0.99 GROUP BY ALL ORDER BY ALL""")
    show(con, "Kept nearly blank runs without a cycle (moving debris, gliders)", f"""
        SELECT n, count(*) runs, count(*) FILTER (off <= 16) "off<=16",
               count(*) FILTER (tags IS NOT NULL) tagged
        FROM f WHERE {kept} AND cs < 0 AND dom >= 0.99 GROUP BY ALL ORDER BY ALL""")
    vbase = vanished_sql()
    vcands = [(f"period {p}, cells {c}", vanished_sql(period=p, cells=c))
              for p in (2, 4, 8, 64) for c in (4, 8, 16, 32, 64) if (p, c) != (2, 4)]
    grid(con, "vanished: kept runs a looser test would drop", vcands)
    tagged(con, "Tagged runs vanished with period 8, cells 64 would drop",
           vanished_sql(period=8, cells=64), vbase)

    # ---- chaotic
    show(con, "Kept noise-like runs (no cycle, act_n > 0.55): which condition fails", f"""
        SELECT n, count(*) runs,
               count(*) FILTER (mem_max >= 0.1) "mem>=0.1",
               count(*) FILTER (mem_max >= 0.1 AND mem_max < 0.2) "mem 0.1-0.2",
               count(*) FILTER (corr_max >= 0.2) "corr>=0.2",
               count(*) FILTER (NOT steady < 0.03) "unsteady",
               count(*) FILTER (tags IS NOT NULL) tagged
        FROM f WHERE {kept} AND cs < 0 AND act_n > 0.55 GROUP BY ALL ORDER BY ALL""")
    cbase = chaotic_sql()
    ccands = [(f"memory {m}, corr {c}", chaotic_sql(memory=m, corr=c))
              for c in (0.2, 0.25, 0.3) for m in (0.1, 0.12, 0.15, 0.2, 0.25, 0.3)
              if (m, c) != (0.1, 0.2)]
    grid(con, "chaotic: kept runs a looser test would drop", ccands)
    tagged(con, "Tagged runs chaotic with memory 0.3, corr 0.3 would drop",
           chaotic_sql(memory=0.3, corr=0.3), cbase)


if __name__ == "__main__":
    main()
