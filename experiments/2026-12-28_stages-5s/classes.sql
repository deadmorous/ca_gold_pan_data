-- Classes of rules by their 256x256, 4000-step runs, in the two scans: stage 2 of
-- stages-5s (steps = 4000 tells stage 2 from stage 1) and all of stages-5s-all. Per rule:
--   1 active: a kept run with no global cycle (cycle_period 0) and >= 5 % aperiodic cells
--     at the end (period_hist_final[1]);
--   2 cells periodic: else a kept run with no global cycle;
--   3 late cycle: every kept run cycles, one starting at step >= 1000;
--   4 early cycle: every kept run cycles, all before step 1000;
--   5 all dropped: no kept run.
CREATE OR REPLACE TEMP VIEW big AS
  SELECT * FROM runs_all
  WHERE (scan = 'stages-5s' AND steps = 4000) OR scan = 'stages-5s-all';
CREATE OR REPLACE TEMP VIEW cls AS
  SELECT scan, rule, rule_index,
    count(*) FILTER (WHERE dull_reason IS NULL) AS kept,
    count(*) FILTER (WHERE dull_reason = 'chaotic') AS chaotic,
    count(*) FILTER (WHERE dull_reason = 'vanished') AS vanished,
    CASE WHEN count(*) FILTER (WHERE dull_reason IS NULL AND cycle_period = 0
                                 AND period_hist_final[1] >= 0.05) > 0 THEN 1
         WHEN count(*) FILTER (WHERE dull_reason IS NULL AND cycle_period = 0) > 0 THEN 2
         WHEN count(*) FILTER (WHERE dull_reason IS NULL) = 0 THEN 5
         WHEN max(cycle_start) FILTER (WHERE dull_reason IS NULL) >= 1000 THEN 3
         ELSE 4 END AS class,
    median(activity_last) FILTER (WHERE dull_reason IS NULL) AS kept_activity
  FROM big GROUP BY scan, rule, rule_index;
