# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""The calibration of the rule features against corpus1 (vibe 000013, milestone 2): reads
rules.parquet (features.py), runs.parquet (rerun.py) and the catalog; writes results.txt.

    cd path/to/graph_computation && PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module \\
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-27_rule-calibration/calibrate.py
"""
import itertools
import sys
from pathlib import Path

import _ca_gold_pan as core
from ca_gold_pan.catalog import Catalog

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent

N = "CAST(substr(rule, 1, 1) AS INT)"


def noise_starts(memory: float, activity: float) -> str:
    """Every start but the vertices ends with mean-field memory < `memory` and (raw) activity
    > `activity`."""
    return (f"list_bool_and(list_transform(list_zip(mf_memory[{N} + 1:], mf_activity[{N} + 1:]),"
            f" lambda z: z[1] < {memory} AND z[2] > {activity}))")


CANDIDATES = {
    "chaotic: memory < 0.1 at every non-vertex start": noise_starts(0.1, -1),
    "chaotic: memory < 0.2 at every non-vertex start": noise_starts(0.2, -1),
    "chaotic: memory < 0.1, activity > 0.5": noise_starts(0.1, 0.5),
    "chaotic: memory < 0.1, activity > 0.6": noise_starts(0.1, 0.6),
    "chaotic: memory < 0.1, activity > 0.7": noise_starts(0.1, 0.7),
    "chaotic: memory < 0.2, no fixed uniform state": f"{noise_starts(0.2, -1)} AND uniform_fixed = 0",
    "vanished: every start ends with entropy < 1e-6": "list_max(mf_entropy) < 1e-6",
    "vanished: and no seed gives birth on any cycling background":
        "list_max(mf_entropy) < 1e-6 AND birth_max = 0",
}

AUC_FEATURES = ["rule_nochange", "still_avg", "still_mf_avg", "tiles_still_share",
                "tiles_periodic_share", "frame_monotone", "nv_act", "nv_mem", "birth_min"]


class Out:
    def __init__(self):
        self.lines = []

    def __call__(self, *items):
        line = " ".join(str(x) for x in items)
        print(line)
        self.lines.append(line)


def table(out, con, sql, header):
    out(header)
    for row in con.execute(sql).fetchall():
        out("  " + "  ".join(f"{x}" for x in row))
    out()


def setup(con):
    con.execute(f"CREATE TABLE f AS SELECT * FROM '{HERE / 'rules.parquet'}'")
    con.execute(f"CREATE TABLE r AS SELECT * FROM '{HERE / 'runs.parquet'}'")
    con.execute("""CREATE TABLE o AS
        WITH tagged AS (SELECT DISTINCT target FROM tags_long WHERE aspect <> 'periods')
        SELECT scan, rule, count(*) runs, count(*) FILTER (dull_reason IS NULL) kept,
          count(*) FILTER (dull_reason = 'chaotic') chaotic,
          count(*) FILTER (dull_reason = 'vanished') vanished,
          sum(coalesce(dull_step, 1000)) work, count(t.target) tagged
        FROM runs_all r LEFT JOIN tagged t ON t.target = r.trajectory
        WHERE scan LIKE 'corpus1-%' GROUP BY ALL""")
    con.execute(f"""CREATE TABLE j AS SELECT o.runs, o.kept, o.chaotic, o.vanished, o.work, o.tagged, f.*,
        list_max(mf_memory[{N} + 1:]) nv_mem,
        list_avg(mf_activity[{N} + 1:]) nv_act,
        list_avg(still_share) still_avg,
        list_avg(list_filter(still_share_mf, lambda x: NOT isnan(x))) still_mf_avg,
        coalesce(list_max(list_filter(seed_birth_min, lambda x: NOT isnan(x))), 0) birth_max,
        coalesce(list_min(list_filter(seed_birth_min, lambda x: NOT isnan(x) AND x > 0)), 9) birth_min
        FROM o JOIN f USING (scan, rule)""")


def item1(out, con):
    out("== 1. Mean field predicted against measured (fill recipes, sample rerun) ==")
    out("Normalized activity act_n = activity / (1 - state_sumsq) and memory (MI / H), means")
    out("over the tail (bins 11..16); prediction from the recipe's own start, steps 625..1000.")
    out()
    table(out, con, """SELECT substr(scan, 9) scan, count(*) runs,
          round(corr(act_n, act_pred), 3) corr_activity, round(corr(mem_mean, mem_pred), 3) corr_memory
        FROM r WHERE act_pred IS NOT NULL AND isfinite(act_n) AND isfinite(act_pred)
          AND isfinite(mem_mean) AND isfinite(mem_pred) GROUP BY 1 ORDER BY 1""",
          "scan  runs  corr(activity)  corr(memory)")
    table(out, con, """SELECT substr(scan, 9) scan, verdict_full, count(*) runs,
          round(median(act_n - act_pred), 3), round(quantile_cont(abs(act_n - act_pred), 0.9), 3),
          round(median(mem_mean - mem_pred), 3), round(quantile_cont(abs(mem_mean - mem_pred), 0.9), 3)
        FROM r WHERE init_name = 'fill-uniform' AND isfinite(act_n) AND isfinite(act_pred)
          AND isfinite(mem_mean) AND isfinite(mem_pred) GROUP BY ALL ORDER BY ALL""",
          "fill-uniform: scan  verdict  runs  median(Δact)  q90|Δact|  median(Δmem)  q90|Δmem|")
    table(out, con, """SELECT substr(scan, 9) scan, verdict_full, count(*) runs,
          list_transform(quantile_cont(mem_pred, [0.1, 0.5, 0.9]), lambda x: round(x, 3)),
          list_transform(quantile_cont(act_pred, [0.1, 0.5, 0.9]), lambda x: round(x, 2))
        FROM r WHERE init_name = 'fill-uniform' AND isfinite(act_pred) AND isfinite(mem_pred)
        GROUP BY ALL ORDER BY ALL""",
          "fill-uniform: scan  verdict  runs  predicted memory q10/50/90  predicted activity q10/50/90")
    table(out, con, """SELECT verdict_full, count(*) runs,
          count(*) FILTER (mem_pred < 0.2 AND mem_mean > 0.5) noise_predicted_but_frozen
        FROM r WHERE tags IS NOT NULL AND act_pred IS NOT NULL GROUP BY 1 ORDER BY 1""",
          "tagged fill runs: verdict  runs  predicted memory < 0.2 but measured > 0.5")


def item2(out, con):
    out("== 2. Rule-level skip candidates, against all corpus1 runs ==")
    out("Per scan: % of rules skipped, % of work (steps run) saved, kept runs lost (% of kept),")
    out("tagged runs lost (of all tagged), rules where the recipe decides lost (kept and chaotic")
    out("runs), and among skipped rules the % whose runs are all chaotic / all vanished.")
    out()
    for name, cond in CANDIDATES.items():
        table(out, con, f"""SELECT substr(scan, 9),
              round(100 * avg(CASE WHEN {cond} THEN 1 ELSE 0 END), 1) rules,
              round(100 * coalesce(sum(CASE WHEN {cond} THEN work END), 0) / sum(work), 1) work,
              round(100 * coalesce(sum(CASE WHEN {cond} THEN kept END), 0) / sum(kept), 2) kept,
              coalesce(sum(CASE WHEN {cond} THEN tagged END), 0) || '/' || sum(tagged) tagged,
              count(*) FILTER ({cond} AND kept > 0 AND chaotic > 0) mixed,
              round(100 * count(*) FILTER ({cond} AND kept = 0 AND vanished = 0)
                    / greatest(count(*) FILTER ({cond}), 1), 1) all_chaotic,
              round(100 * count(*) FILTER ({cond} AND kept = 0 AND chaotic = 0)
                    / greatest(count(*) FILTER ({cond}), 1), 1) all_vanished
            FROM j GROUP BY 1 ORDER BY 1""",
              f"{name}\n  scan  rules%  work%  kept%  tagged  mixed  all_chaotic%  all_vanished%")

    out("AUC of features for 'some kept run' among rules whose mean field is noise (memory < 0.2")
    out("at every non-vertex start; > 0.5: higher values go with kept runs)")
    for scan in ["2n", "3s", "4n", "5s"]:
        out(f"  {scan}")
        for ft in AUC_FEATURES:
            auc, pos, neg = con.execute(f"""
                WITH s AS (SELECT {ft} x, kept > 0 y FROM j
                           WHERE scan = 'corpus1-{scan}' AND {noise_starts(0.2, -1)} AND isfinite({ft})),
                rk AS (SELECT y, rank() OVER (ORDER BY x) + (count(*) OVER (PARTITION BY x) - 1) / 2.0 r FROM s)
                SELECT (sum(r) FILTER (y) - count(*) FILTER (y) * (count(*) FILTER (y) + 1) / 2.0)
                       / (count(*) FILTER (y) * count(*) FILTER (NOT y)),
                       count(*) FILTER (y), count(*) FILTER (NOT y) FROM rk""").fetchone()
            out(f"    {ft:22} {auc:.3f}   ({pos} rules with kept runs, {neg} without)")
    out()


def item3(out, con):
    out("== 3. Blinking backgrounds ==")
    table(out, con, """SELECT substr(scan, 9), count(*) rules,
          round(100 * avg((uniform_period_lcm >= 2)::INT), 1) some_cycle,
          round(100 * avg((uniform_period[1] >= 2 AND uniform_transient[1] = 0)::INT), 1) bg0_blinks,
          round(100 * avg((uniform_period[-1] >= 2 AND uniform_transient[-1] = 0)::INT), 1) bgLast_blinks,
          round(100 * avg((uniform_next[1] <> 0)::INT), 1) bg0_moves
        FROM f GROUP BY 1 ORDER BY 1""",
          "scan  rules  % with a uniform cycle (lcm >= 2)  % background 0 blinks  % N-1 blinks  % 0 moves")
    con.execute("""CREATE TABLE s AS SELECT r.*, f.uniform_period, f.uniform_transient,
          CASE WHEN init_name LIKE '%~flip' THEN len(f.uniform_period) ELSE 1 END AS bi
        FROM r JOIN f USING (scan, rule) WHERE init_name NOT LIKE 'fill-%' AND sampled""")
    table(out, con, """SELECT CASE WHEN uniform_transient[bi] > 0 THEN 'transient'
                WHEN uniform_period[bi] = 1 THEN 'fixed' ELSE 'period ' || uniform_period[bi]::INT END bg,
              verdict_full, count(*) FROM s GROUP BY ALL ORDER BY ALL""",
          "seeded runs of the sample by their background (0, or N-1 for ~flip): background  verdict  runs")
    table(out, con, """SELECT verdict_full, count(*) runs, count(*) FILTER (lag_activity[2] < 0.05) lag2_below_005,
              round(median(lag_activity[1]), 3) lag1, round(median(lag_activity[2]), 3) lag2,
              round(median(mem_max), 3) memory_max
        FROM s WHERE uniform_transient[bi] = 0 AND uniform_period[bi] = 2 GROUP BY 1 ORDER BY 1""",
          "seeded runs on a period-2 background: verdict  runs  lag-2 activity < 0.05  median lag-1  lag-2  memory")


def item4(out, con):
    out("== 4. Additions ==")
    out("Edge midpoints (1/2 on two states) as extra starts, for the rules the candidate")
    out("'memory < 0.1, activity > 0.7' skips: rules where some midpoint ends with memory >= 0.1")
    out("or activity <= 0.7 (the midpoint would keep the rule).")
    rows = con.execute(f"SELECT scan, rule FROM f WHERE {noise_starts(0.1, 0.7)}").fetchall()
    counts: dict[str, list[int]] = {}
    for scan, rule in rows:
        n = int(rule[0])
        escape = False
        for a, b in itertools.combinations(range(n), 2):
            p0 = [0.0] * n
            p0[a] = p0[b] = 0.5
            s = core.mean_field_series(rule, p0, 100)
            if s["memory"][-16:].mean() >= 0.1 or s["activity"][-16:].mean() <= 0.7:
                escape = True
                break
        c = counts.setdefault(scan, [0, 0])
        c[0] += 1
        c[1] += escape
    for scan in sorted(counts):
        out(f"  {scan}: {counts[scan][1]} of {counts[scan][0]} skipped rules")
    out()
    feats = ["rule_nochange", "tiles_still_share", "tiles_periodic_share", "rule_monotone"]
    pct = ", ".join(f"percent_rank() OVER (ORDER BY {x}) AS p_{x}" for x in feats)
    con.execute(f"""CREATE TABLE p AS SELECT rule, {pct} FROM f
        WHERE scan = 'corpus1-5s' AND rule IN (SELECT rule FROM runs WHERE scan = 'corpus1-5s')""")
    con.execute("""CREATE TABLE t AS SELECT DISTINCT r.rule, l.tag FROM tags_long l
        JOIN runs_all r ON r.trajectory = l.target WHERE r.scan = 'corpus1-5s' AND l.aspect <> 'periods'""")
    sel = ", ".join(f"round(100 * median(p_{x}))" for x in feats)
    table(out, con, f"""SELECT tag, count(*) rules, {sel} FROM t JOIN p USING (rule)
        GROUP BY tag HAVING count(*) >= 5 ORDER BY 2 DESC""",
          "5s, tagged rules: median percentile among 5s rules with kept runs\n"
          "  tag  rules  " + "  ".join(feats))
    table(out, con, """SELECT substr(scan, 9), round(100 * avg((tiles_still > 0)::INT), 1) any_still,
          round(median(tiles_still_share), 3) still_share, round(median(tiles_periodic_share), 4) periodic_share,
          round(100 * avg((frame_monotone <> rule_monotone)::INT), 2) frame_differs
        FROM f GROUP BY 1 ORDER BY 1""",
          "scan  % with a still tiling  median still share  median periodic share  % frame != rule monotone")


def main():
    con = Catalog(DATA).connect()
    setup(con)
    out = Out()
    item1(out, con)
    item2(out, con)
    item3(out, con)
    item4(out, con)
    (HERE / "results.txt").write_text("\n".join(out.lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
