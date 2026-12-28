.print '== stages-5s: rules reaching each stage (stage_reached)'
SELECT stage_reached, count(*) AS rules FROM rules WHERE scan = 'stages-5s' GROUP BY 1 ORDER BY 1;

.print '== stages-5s: rules entering through each run test (a rule can pass both)'
WITH s1 AS (
  SELECT rule,
    count(*) FILTER (WHERE dull_reason IS NULL AND cycle_period = 0
                       AND dominant_state_frac_final >= 0.85
                       AND shift_match_final - shift_match_zero_final >= 0.3) AS moving_quiet,
    count(*) FILTER (WHERE coalesce(cycle_start, CASE WHEN dull_reason = 'vanished'
                                                    THEN dull_step END) >= 500) AS late_settle
  FROM runs_all WHERE scan = 'stages-5s' AND steps = 1000 GROUP BY rule)
SELECT count(*) FILTER (WHERE moving_quiet > 0) AS by_moving_quiet,
       count(*) FILTER (WHERE late_settle > 0) AS by_late_settle,
       count(*) FILTER (WHERE moving_quiet > 0 AND late_settle > 0) AS by_both
FROM s1 WHERE moving_quiet > 0 OR late_settle > 0;

.print '== stages-5s: stage-1 runs passing late_settle, by recipe (flips merged)'
SELECT regexp_replace(init_name, '~flip', '') AS recipe, count(*) AS runs,
       count(DISTINCT rule) AS rules
FROM runs_all WHERE scan = 'stages-5s' AND steps = 1000
  AND coalesce(cycle_start, CASE WHEN dull_reason = 'vanished' THEN dull_step END) >= 500
GROUP BY 1 ORDER BY 2 DESC;

.print '== Both scans: 256x256 runs by drop reason (NULL: kept)'
SELECT scan, dull_reason, count(*) AS runs, count(DISTINCT rule) AS rules
FROM big GROUP BY ALL ORDER BY ALL;

.print '== Both scans: rules per class'
SELECT scan, class, count(*) AS rules, round(median(kept_activity), 3) AS median_activity
FROM cls GROUP BY ALL ORDER BY ALL;

.print '== Rules 0..2999: class without entry test (stages-5s-all) against stage reached in stages-5s'
SELECT a.class AS class_all, count(*) AS rules,
       count(*) FILTER (WHERE r.stage_reached = 2) AS entered_stage2,
       count(*) FILTER (WHERE s.class = a.class) AS same_class_in_stage2
FROM cls a
JOIN rules r ON r.scan = 'stages-5s' AND r.rule = a.rule
LEFT JOIN cls s ON s.scan = 'stages-5s' AND s.rule = a.rule
WHERE a.scan = 'stages-5s-all' GROUP BY 1 ORDER BY 1;

.print '== stages-5s class-1 rules (stage 2): stage-1 late runs, stage-2 values, an example run'
WITH s1 AS (
  SELECT rule, count(*) FILTER (WHERE dull_reason IS NULL) AS kept1,
    string_agg(init_name || ':' || cycle_start, ' ' ORDER BY init_name)
      FILTER (WHERE cycle_start >= 500) AS late_runs_64
  FROM runs_all WHERE scan = 'stages-5s' AND steps = 1000 GROUP BY rule),
a AS (
  SELECT rule, count(*) AS active_runs, round(median(activity_last), 3) AS activity,
    round(median(period_hist_final[1]), 2) AS aperiodic,
    round(median(dominant_state_frac_final), 2) AS dominant, min(run_index) AS example
  FROM big WHERE scan = 'stages-5s' AND dull_reason IS NULL AND cycle_period = 0
    AND period_hist_final[1] >= 0.05 GROUP BY rule)
SELECT rule, kept1, late_runs_64, active_runs, c.chaotic, c.vanished, activity, aperiodic,
       dominant, example
FROM a JOIN s1 USING (rule) JOIN cls c ON c.scan = 'stages-5s' AND c.rule = a.rule
ORDER BY activity;

.print '== stages-5s-all class-1 rules that did not enter stage 2 of stages-5s'
WITH a AS (
  SELECT rule, count(*) AS active_runs, round(median(activity_last), 3) AS activity,
    round(median(period_hist_final[1]), 2) AS aperiodic,
    round(median(dominant_state_frac_final), 2) AS dominant, min(run_index) AS example
  FROM big WHERE scan = 'stages-5s-all' AND dull_reason IS NULL AND cycle_period = 0
    AND period_hist_final[1] >= 0.05 GROUP BY rule)
SELECT a.*, c.chaotic, c.vanished FROM a
JOIN cls c ON c.scan = 'stages-5s-all' AND c.rule = a.rule
JOIN rules r ON r.scan = 'stages-5s' AND r.rule = a.rule
WHERE r.stage_reached < 2 ORDER BY activity;

.print '== Missed class-1 rules (stages-5s-all class 1, stage 1 only in stages-5s): their 64x64 runs by drop reason'
SELECT r.dull_reason, count(*) AS runs, count(DISTINCT r.rule) AS rules,
       count(*) FILTER (WHERE r.cycle_start >= 0) AS with_cycle,
       round(median(r.cycle_start) FILTER (WHERE r.cycle_start >= 0)) AS median_cycle_start
FROM runs_all r
JOIN cls a ON a.scan = 'stages-5s-all' AND a.class = 1 AND a.rule = r.rule
JOIN rules t ON t.scan = 'stages-5s' AND t.rule = r.rule AND t.stage_reached < 2
WHERE r.scan = 'stages-5s' AND r.steps = 1000 GROUP BY ALL ORDER BY ALL;

.print '== The same, only fill recipes (the recipes of the 256x256 runs)'
SELECT regexp_replace(r.init_name, '~flip', '') AS recipe, r.dull_reason, count(*) AS runs,
       round(median(r.cycle_start) FILTER (WHERE r.cycle_start >= 0)) AS median_cycle_start
FROM runs_all r
JOIN cls a ON a.scan = 'stages-5s-all' AND a.class = 1 AND a.rule = r.rule
JOIN rules t ON t.scan = 'stages-5s' AND t.rule = r.rule AND t.stage_reached < 2
WHERE r.scan = 'stages-5s' AND r.steps = 1000 AND r.init_name LIKE 'fill-%'
GROUP BY ALL ORDER BY ALL;

.print '== Kept 256x256 runs of all 3000 rules: chaotic-test inputs of class-1 runs (median)'
SELECT scan, count(*) AS runs, round(median(activity_last), 3) AS activity_last,
       round(median(state_entropy_final), 2) AS state_entropy_final,
       round(median(period_hist_final[1]), 2) AS aperiodic
FROM big WHERE dull_reason IS NULL AND cycle_period = 0 AND period_hist_final[1] >= 0.05
GROUP BY scan ORDER BY scan;
