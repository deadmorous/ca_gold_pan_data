.print '== Both scans: rules, runs made (kept islands), runs kept (representatives), dropped as similar and by the drop tests'
SELECT scan, count(*) AS rules, count(*) FILTER (WHERE runs > 0) AS rules_with_runs,
  sum(runs) AS runs, count(*) FILTER (WHERE runs_kept > 0) AS rules_with_kept,
  sum(runs_kept) AS kept, sum(dull_similar) AS "similar", sum(dull_vanished) AS vanished,
  sum(dull_chaotic) AS chaotic, sum(runs_stopped) AS stopped
FROM rules WHERE scan IN ('islands-examples', 'islands-5s') GROUP BY scan ORDER BY scan
.print '== Both scans: representatives by pre-run outcome, and the runs similar to them'
SELECT scan, island_outcome, count(*) AS representatives, sum(similar_runs) AS similar_runs,
  count(DISTINCT rule) AS rules, max(similar_runs) AS most_similar
FROM runs WHERE scan IN ('islands-examples', 'islands-5s') GROUP BY ALL ORDER BY scan, 3 DESC
.print '== islands-5s: representatives by the number of runs similar to them'
SELECT CASE WHEN similar_runs = 0 THEN '0' WHEN similar_runs < 5 THEN '1-4'
  WHEN similar_runs < 20 THEN '5-19' WHEN similar_runs < 100 THEN '20-99' ELSE '100+' END AS similar_runs,
  count(*) AS representatives
FROM runs WHERE scan = 'islands-5s' GROUP BY 1 ORDER BY min(similar_runs)
.print '== islands-5s: islands per pre-run outcome (30 000 rules x 845 islands)'
SELECT sum(stage1_island_vanished) AS vanished, sum(stage1_island_periodic) AS periodic,
  sum(stage1_island_spaceship) AS spaceship, sum(stage1_island_bounded_aperiodic) AS bounded,
  sum(stage1_island_grows_line) AS line, sum(stage1_island_grows_still_interior) AS still,
  sum(stage1_island_grows_active_interior) AS active, sum(stage1_island_merged) AS merged,
  sum(stage1_island_kept) AS kept
FROM rules WHERE scan = 'islands-5s'
.print '== islands-5s: runs by pre-run outcome and drop test (NULL: kept; similar: only those stored, at most 20 per representative)'
SELECT island_outcome, dull_reason, count(*) AS runs, count(DISTINCT rule) AS rules,
  round(median(island_speed), 3) AS median_speed
FROM runs_all WHERE scan = 'islands-5s' GROUP BY ALL ORDER BY island_outcome, dull_reason
.print '== islands-5s: runs of active growth (kept by movers below max_speed 0.3) by speed (kept: representatives)'
SELECT floor(island_speed * 10) / 10 AS speed_from, count(*) AS runs,
  count(*) FILTER (WHERE dull_reason IS NULL) AS kept,
  round(100.0 * count(*) FILTER (WHERE dull_reason IS NULL) / count(*), 1) AS kept_pct
FROM runs_all WHERE scan = 'islands-5s' AND island_outcome = 'grows_active_interior'
GROUP BY 1 ORDER BY 1
.print '== stages-5s stage 1 against islands-5s: rules by whether they have kept runs'
SELECT s.stage1_kept > 0 AS stage1_kept, i.runs > 0 AS island_runs, i.runs_kept > 0 AS island_kept,
  count(*) AS rules
FROM rules i JOIN rules s USING (rule_index)
WHERE i.scan = 'islands-5s' AND s.scan = 'stages-5s' GROUP BY ALL ORDER BY ALL
.print '== stages-5s: rules by the stage reached, with island runs made / kept'
SELECT s.stage_reached, count(*) AS rules, count(*) FILTER (WHERE i.runs > 0) AS island_runs,
  count(*) FILTER (WHERE i.runs_kept > 0) AS island_kept
FROM rules i JOIN rules s USING (rule_index)
WHERE i.scan = 'islands-5s' AND s.scan = 'stages-5s' GROUP BY 1 ORDER BY 1
.print '== Classes at 256x256 (stages-5s stage 2; stages-5s-all, rules 0..2999), with island runs made / kept'
SELECT c.scan, c.class, count(*) AS rules, count(*) FILTER (WHERE i.runs > 0) AS island_runs,
  count(*) FILTER (WHERE i.runs_kept > 0) AS island_kept, sum(i.runs_kept) AS island_runs_kept
FROM cls c JOIN rules i USING (rule_index) WHERE i.scan = 'islands-5s'
GROUP BY ALL ORDER BY c.scan, c.class
.print '== The 20 class-1 rules of stages-5s: island runs made, kept, kept per pre-run outcome'
SELECT c.rule_index, c.rule, i.runs, i.runs_kept AS kept,
  (SELECT string_agg(o || ' ' || n, ', ') FROM (
     SELECT island_outcome AS o, count(*) AS n FROM runs WHERE scan = 'islands-5s'
       AND rule_index = c.rule_index GROUP BY 1 ORDER BY 2 DESC)) AS kept_by_outcome
FROM cls c JOIN rules i USING (rule_index)
WHERE c.scan = 'stages-5s' AND c.class = 1 AND i.scan = 'islands-5s' ORDER BY c.rule_index
.print '== islands-examples: islands per rule (kept: by the profiles; no drop tests; reps: representatives)'
SELECT regexp_replace(rule_origin, '.*/rules/', '') AS source, rule,
  stage1_island_kept AS kept, runs_kept AS reps, stage1_island_spaceship AS ship,
  stage1_island_bounded_aperiodic AS bounded, stage1_island_grows_line AS line,
  stage1_island_grows_still_interior AS still, stage1_island_grows_active_interior AS active
FROM rules WHERE scan = 'islands-examples' ORDER BY source
.print '== islands-examples: spaceships (period, shift) and an example run'
SELECT regexp_replace(rule_origin, '.*/rules/', '') AS source, island_period AS period,
  island_dx AS dx, island_dy AS dy, count(*) AS islands, arg_min(island, run_index) AS island,
  'islands-examples:' || min(run_index) AS example
FROM runs WHERE scan = 'islands-examples' AND island_outcome = 'spaceship'
GROUP BY ALL ORDER BY source, period
.print '== islands-5s: spaceship islands by period and speed (runs of all drop outcomes; NULL: kept)'
SELECT island_period AS period, greatest(abs(island_dx), abs(island_dy)) AS cells_per_period,
  dull_reason, count(*) AS islands, count(DISTINCT rule) AS rules
FROM runs_all WHERE scan = 'islands-5s' AND island_outcome = 'spaceship'
GROUP BY ALL ORDER BY period, cells_per_period, dull_reason
.print '== islands-5s: the kept spaceship runs, one per rule (for viewing)'
SELECT rule_index, arg_min(island, run_index) AS island, arg_min(island_period, run_index) AS period,
  arg_min(island_dx, run_index) AS dx, arg_min(island_dy, run_index) AS dy,
  'islands-5s:' || min(run_index) AS example, count(*) AS spaceships
FROM runs WHERE scan = 'islands-5s' AND island_outcome = 'spaceship' GROUP BY rule_index
ORDER BY rule_index
.print '== islands-examples: the runs viewed (pre-run outcome; similar_to of dropped runs)'
SELECT run_index, regexp_replace(rule_origin, '.*/rules/', '') AS source, island, island_outcome,
  round(island_speed, 3) AS speed, cycle_period, similar_runs, similar_to
FROM runs_all WHERE scan = 'islands-examples' AND run_index IN (23501, 39763, 39823, 39915, 40139)
ORDER BY run_index
.print '== Spaceships with debris (A4): runs by drop test (NULL: kept), islands, rules'
SELECT scan, dull_reason, count(*) AS runs, count(DISTINCT rule) AS rules,
  round(median(island_debris), 1) AS median_debris_cells
FROM runs_all WHERE scan IN ('islands-examples', 'islands-5s') AND island_outcome = 'spaceship_debris'
GROUP BY ALL ORDER BY scan, dull_reason
.print '== Ships (A4): distinct ships per rule (stage1_island_ships), those found only with debris, and whether a run with them is kept'
WITH cat AS (SELECT scan, rule, unnest(stage1_island_ships) AS code FROM rules
             WHERE scan IN ('islands-examples', 'islands-5s')),
plain AS (SELECT DISTINCT scan, rule, unnest(island_ships) AS code FROM runs_all
          WHERE scan IN ('islands-examples', 'islands-5s') AND island_outcome = 'spaceship'),
kept AS (SELECT DISTINCT scan, rule, unnest(island_ships) AS code FROM runs
         WHERE scan IN ('islands-examples', 'islands-5s'))
SELECT c.scan, count(*) AS ships, count(DISTINCT c.rule) AS rules,
  count(*) FILTER (WHERE p.code IS NULL) AS only_with_debris,
  count(DISTINCT c.rule) FILTER (WHERE p.code IS NULL) AS rules_only_with_debris,
  count(*) FILTER (WHERE p.code IS NULL AND k.code IS NOT NULL) AS only_with_debris_kept,
  count(*) FILTER (WHERE k.code IS NULL) AS no_kept_run
FROM cat c LEFT JOIN plain p USING (scan, rule, code) LEFT JOIN kept k USING (scan, rule, code)
GROUP BY c.scan ORDER BY c.scan
.print '== islands-examples: the spaceship_debris runs (debris cells; similar_to of dropped runs)'
SELECT run_index, regexp_replace(rule_origin, '.*/rules/', '') AS source, island, island_period AS period,
  island_dx AS dx, island_dy AS dy, island_debris AS debris, split_part(island_ships[1], ':', 2) AS ship_box,
  len(island_ships) AS ships, similar_runs, similar_to
FROM runs_all WHERE scan = 'islands-examples' AND island_outcome = 'spaceship_debris' ORDER BY run_index
.print '== islands-5s: spaceship_debris runs by the fastest ship (period, cells per period) and drop test (NULL: kept)'
SELECT island_period AS period, greatest(abs(island_dx), abs(island_dy)) AS cells_per_period,
  dull_reason, count(*) AS runs, count(DISTINCT rule) AS rules
FROM runs_all WHERE scan = 'islands-5s' AND island_outcome = 'spaceship_debris'
GROUP BY ALL ORDER BY period, cells_per_period, dull_reason
