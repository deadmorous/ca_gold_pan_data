# Calibration of the rule features on corpus1 (2026-12-27)

Vibe 000013 (rule pre-analysis), milestone 2b, in graph_computation. Question: what do the
features of a rule table (`ca::analysis`, `ca_gold_pan rule`) predict about its runs, and is
any rule-level skip safe enough for stage 0 of a scan's protocol (vibe 000011, milestone 4)?

## Data

- `features.py`: the features of all 237 528 corpus1 rules (`rules.parquet`, not in git;
  60 s).
- `rerun.py`: the rescan keeps no metrics for runs ended by a dull stop (1.8 M of 2.85 M), so
  a sample is rerun with full metrics: per scan 2000 rules in a stable random order, all 9
  recipes at seed 1, plus all 263 tagged corpus1 runs (144 239 runs, 3 min). Verdicts from
  corpus1's drop tests at the end (no stops); for the fill recipes, the mean-field prediction
  from the recipe's own start (`runs.parquet`, not in git).
- `calibrate.py` → `results.txt`: the four questions of the plan.
- `../../queries/blinking-background-kept.yaml`: kept seeded runs whose background blinks with
  period 2, to look at.

## Results

**1. The mean field predicts noise.** Chaotic runs of `fill-uniform` sit at the mean-field
prediction from the centre: median departure about 0, 90 % within 0.03–0.11 in normalized
activity and 0.02–0.04 in memory. Kept runs depart (median memory +0.06 to +0.6). So the
departure from the mean field is a chaotic test calibrated by construction, but only per
run. From the rule alone the prediction is weak: 37 of 75 tagged kept fill runs have a
predicted memory below 0.2 and a measured one above 0.5 (drains, crystallization, zebras
freeze where the mean field stays noise).

**2. Rule-level skips.** Scored against all corpus1 runs:

| candidate | 5n / 5s rules | work | kept lost | tagged lost |
|---|---|---|---|---|
| memory < 0.1 at every non-vertex start | 82 % | 70 % | 13 % | 49 of 246 |
| memory < 0.1, activity > 0.6 | 52–54 % | 39–40 % | 1.7–2.2 % | 7 |
| memory < 0.1, activity > 0.7 | 15–16 % | 11–12 % | 0.5–0.6 % | 0 |

Columns: the rule-level skip (a rule is skipped if its mean-field series from every start
other than the N uniform fields end with the stated memory and activity); the share of the
scan's rules it skips; "work", the steps the skipped rules' runs ran (the step a dull stop
ended a run, else 1000) over the steps of all runs; "kept lost", of the scan's kept runs
(runs the drop tests did not drop as dull) the share that belongs to skipped rules; "tagged
lost", tagged runs among the skipped rules' runs, of all tagged runs. Kept is not the same as
interesting, and tagged runs are few and unevenly chosen: both only show how far the skip
disagrees with what the runs showed.

The last is the only near-safe one, and it acts at four states (3–4 % of rules) and five,
hardly at two and three. Vanished skips do not work: "every start collapses to a vertex"
skips rules of which only about 30 % have only vanished runs, and adding "no seed gives birth"
leaves nothing at three states and more (some seed always gives birth).

Among rules whose mean field is noise, the features that best tell those with kept runs are
the mean field's own memory (AUC 0.74–0.82) and activity (0.13–0.26, i.e. low activity goes
with kept runs); `still_share_mf` 0.66–0.79; NoChange, still and tile shares 0.6–0.7 (the same
signal); seed gates 0.5 (none).

**3. Blinking backgrounds** are common: a cycling uniform field in 11 % of 2-state rules, 38 %
at five states; background 0 blinks in 11–21 %. The feared distortion of `memory` does not
occur: of 7 403 seeded runs on a period-2 background dropped as chaotic, one has a low lag-2
activity (median 0.63). Only about 6 % of the kept runs on such backgrounds still blink at
the end (mostly at two states); the seeded structure usually replaces the background.

**4. The additions.** Nearly every rule has a still tiling (two states 98–100 %, more states
100 %); the still share mostly repeats the NoChange share, with modest tendencies by tag in 5s
(zebra, partition, drain near the 70th percentile; chaos, noise, self-sustained 30th–40th).
`frame_monotone` differs from `rule_monotone` only for 11 % of 2-state and 3 % of 3-state
rules. Edge midpoints as extra starts would keep under 1 % of the rules the near-safe
candidate skips (70 of 11 983): not added.

## Review of the losses (2026-12-27)

`../../queries/calibration-tagged-lost.yaml` lists the 49 tagged 5s runs lost by "memory <
0.1 at every non-vertex start" (flag `skip_06`: the 7 also lost with activity > 0.6). Reviewed
by the user: only corpus1-5s:57003 (glider diversity after proliferation) is not dull. Fine to
sacrifice but nice: 55343 (slow crystallization into coarse islands), 242499 (balloon),
`5s:1100----003-21-143120-144-33441042012` fill-uniform seed 1 (slow crystallization and drain
from chaos).

Real time saved by the skips (corpus1 protocol, 1500 rules × 9 recipes × 3 seeds): 5s 8.4 %
(activity > 0.7) and 32.8 % (> 0.6); 4n 1.2 % and 9.6 %. The "work" column above counts steps
and overstates it, since kept runs cost more than stopped ones. Computing all features of
those rules took 0.8 s against 6.0 s of runs; the mean field alone about 0.14 ms per rule.
