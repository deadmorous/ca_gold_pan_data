# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""The dull tests of experiment 2026-12-25_trivial-runs (old) next to normalized ones (new),
on features.parquet (run features.py first). Prints shares per scan and size, where the old
and new tests disagree, whether the verdict of a run at 64x64 holds at 128x128
(example-rules), and the tagged runs each new test hides that the old one kept.

    cd path/to/graph_computation && PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module \
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-26_normalized-dull-tests/tests.py
"""
from pathlib import Path

import duckdb

from ca_gold_pan.catalog import Catalog

HERE = Path(__file__).resolve().parent

# Old: experiment 2026-12-25_trivial-runs, flags.py, as reviewed on corpus1-5s.
OLD_VANISHED = """cycle_start >= 0 AND (dom >= 0.9999 OR (cycle_period <= 2
    AND ((cycle_start <= 20 AND dom >= 0.99) OR dom >= 0.999)))"""
OLD_CHAOTIC = "cycle_start < 0 AND act > 0.3 AND corr < 0.2 AND mi < 0.1 AND act_sd < 0.01"

# New. Cell counts instead of shares where a remnant has a size of its own (a 2x2 square
# is 4 cells on any field); local times (a collapse) stay in steps. Equal to the old test
# on 64x64.
NEW_VANISHED = """cycle_start >= 0 AND (nondom = 0 OR (cycle_period <= 2
    AND ((cycle_start <= 20 AND dom >= 0.99) OR nondom <= 4)))"""
# Activity over the activity of noise of the same state shares (1 - sum p^2; estimated here
# from the final dominant share with the rest spread evenly, which gives a lower bound);
# memory as the share of a cell's entropy its previous state predicts (MI / H); steadiness
# relative to the activity.
NEW_CHAOTIC = "cycle_start < 0 AND act_n > 0.55 AND corr < 0.2 AND keep < 0.1 AND act_sd < 0.03 * act * sqrt(4096 / area)"

FEATURES = f"""
CREATE VIEW t AS SELECT *,
  act / (1 - dom * dom - (1 - dom) * (1 - dom) / (n - 1)) AS act_n
FROM '{HERE / "features.parquet"}';
CREATE VIEW v AS SELECT *,
  coalesce({OLD_VANISHED}, false) AS van_old, coalesce({OLD_CHAOTIC}, false) AS cha_old,
  coalesce({NEW_VANISHED}, false) AS van_new, coalesce({NEW_CHAOTIC}, false) AS cha_new
FROM t;
"""


def show(con, title, sql):
    print(f"\n## {title}\n")
    con.sql(sql).show(max_rows=400, max_width=250)


def main():
    con = duckdb.connect()
    con.execute(FEATURES)
    show(con, "Shares per scan and size", """
        SELECT scan, width w, count(*) runs,
          round(avg(van_old::int), 4) van_old, round(avg(van_new::int), 4) van_new,
          round(avg(cha_old::int), 4) cha_old, round(avg(cha_new::int), 4) cha_new,
          count(*) FILTER (cha_old AND NOT cha_new) cha_lost, count(*) FILTER (cha_new AND NOT cha_old) cha_added,
          round(1 - avg((van_new OR cha_new)::int), 4) kept_new
        FROM v GROUP BY ALL ORDER BY ALL""")
    show(con, "Same rule, recipe and seed at 64x64 and 128x128 (example-rules)", """
        WITH p AS (SELECT a.n, a.van_old v64o, b.van_old v128o, a.van_new v64, b.van_new v128,
                          a.cha_old c64o, b.cha_old c128o, a.cha_new c64, b.cha_new c128
                   FROM v a JOIN v b USING (scan, rule, init_name, seed)
                   WHERE scan = 'example-rules' AND a.width = 64 AND b.width = 128)
        SELECT n, count(*) pairs,
          count(*) FILTER (v64o <> v128o) van_differ_old, count(*) FILTER (v64 <> v128) van_differ_new,
          count(*) FILTER (c64o <> c128o) cha_differ_old, count(*) FILTER (c64 <> c128) cha_differ_new
        FROM p GROUP BY ALL ORDER BY ALL""")

    cat = Catalog().connect()
    tagged = cat.execute("""
        SELECT target, string_agg(DISTINCT tag, ' ' ORDER BY tag) FROM tags_long
        WHERE aspect <> 'periods' GROUP BY target""").fetchall()
    con.execute("CREATE TABLE tags (trajectory VARCHAR, tags VARCHAR)")
    con.executemany("INSERT INTO tags VALUES (?, ?)", tagged)
    show(con, "Tagged runs per test", """
        SELECT scan, count(*) tagged,
          count(*) FILTER (van_old) van_old, count(*) FILTER (van_new) van_new,
          count(*) FILTER (cha_old) cha_old, count(*) FILTER (cha_new) cha_new
        FROM v JOIN tags USING (trajectory) GROUP BY ALL ORDER BY ALL""")
    show(con, "Tagged runs where the old and new tests disagree", """
        SELECT scan || ':' || run_index run, width w, n, van_old, van_new, cha_old, cha_new,
          round(act_n, 3) act_n, round(keep, 3) keep, round(mi, 3) mi, round(corr, 3) corr, tags
        FROM v JOIN tags USING (trajectory)
        WHERE van_old <> van_new OR cha_old <> cha_new ORDER BY scan, run_index""")


if __name__ == "__main__":
    main()
