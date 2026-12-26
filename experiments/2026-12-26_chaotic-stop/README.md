# Calibration of a chaotic stop (2026-12-26)

Vibe 000011 (staged scans), milestone 3c-2.

Question: can a run be stopped early as chaotic, before step 1000, without stopping runs the
full `chaotic` test (ca::dull, after 1000 steps) keeps? And how much time does that save on top
of the lookahead (3c-1)?

## Data

- `probes.py`: 16 384 random runs per corpus1 scan plus every tagged corpus1 run (131 574
  runs; 253 tagged, 211 of them kept), measured again with the chaotic test's metrics on
  100 time bins of 10 steps: what a probe every 10 steps sees (`spatial_corr` and
  `temporal_mi` measure the last frame of each bin, `activity` and `state_entropy` pool over
  it). Writes `probes.parquet` (155 MB, not in git; about 2.5 min on 32 threads).
- `stop16.py`: every run of the corpus1 rescan at 3f42ef1 (2.85 M), from its 16-bin record in
  `runs_all`: a probe at the bin boundaries, reading the metrics the judging pass measures
  anyway.
- Verdicts: `dull_reason` of the rescan. Times: the per-verdict costs of the lookahead
  (vibe 000011, "Lookahead"), the judging pass taken as proportional to the steps made; a
  value is the scan's time with the stop over its time with the lookahead alone.

## The stop test

At probe step t, over the bins of a window ending at t: no cycle detected by t
(`cycle_start + cycle_period > t`); activity / (1 − Σp²) > act (means over the window);
|neighbour correlation| < corr and MI/H < mem in every bin; standard deviation of the
activity of sub-windows (bins of about 60 steps) < 0.03 · activity · √(4096 / area). With
act, corr, mem = 0.55, 0.2, 0.1 these are the full test's thresholds.

## Results

**With the full test's thresholds, a stop is a bad forecast.** Every variant stops 1–11 % of
the runs the full test keeps, among them 3–6 tagged runs (crystallization, slow drain,
drain, population dance); the more probes, the more false stops. Almost all of these runs
look like noise at step 300 and acquire memory later: in the last third, MI/H exceeds 0.1 in
some bin (1039 of 1506 for the variant below), or the correlation exceeds 0.2 (250).

**With margins** (corr < 0.15, mem < 0.05) the false stops nearly vanish, and the stop still
catches about two thirds of the chaotic runs:

10-step probes (`stop.py`, sample):

| first | window | last | thresholds | kept stopped | tagged | chaotic missed | 2n | 2s | 3n | 3s | 4n | 4s | 5n | 5s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 300 | 120 | 400 | full test | 1506 (3.3 %) | 4 | 1.9 % | 0.89 | 0.85 | 0.83 | 0.82 | 0.70 | 0.70 | 0.59 | 0.61 |
| 300 | 120 | 400 | margins | 23 (0.05 %) | 0 | 37 % | 0.93 | 0.92 | 0.90 | 0.91 | 0.82 | 0.84 | 0.73 | 0.77 |
| 200 | 120 | 300 | margins | 26 (0.06 %) | 1 | 37 % | 0.92 | 0.91 | 0.89 | 0.90 | 0.79 | 0.82 | 0.69 | 0.73 |

Bin-boundary probes (`stop16.py`, all 2.85 M runs; bins 0..15 end at steps 62, 125, ...):

| probe at bins | window (bins) | thresholds | kept stopped | tagged | chaotic missed | 2n | 2s | 3n | 3s | 4n | 4s | 5n | 5s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 (step 312) | 3 | full test | 51 954 (4.8 %) | 3 | 2.1 % | 0.88 | 0.85 | 0.82 | 0.81 | 0.69 | 0.69 | 0.58 | 0.59 |
| 4 (step 312) | 3 | margins | 1 081 (0.10 %) | 0 | 35 % | 0.93 | 0.91 | 0.90 | 0.91 | 0.81 | 0.83 | 0.72 | 0.75 |
| 4–5 (to 375) | 2 | margins | 2 880 (0.27 %) | 0 | 30 % | 0.92 | 0.90 | 0.89 | 0.90 | 0.80 | 0.82 | 0.71 | 0.74 |
| 5 (step 375) | 4 | margins | 663 (0.06 %) | 0 | 36 % | 0.94 | 0.92 | 0.91 | 0.92 | 0.83 | 0.85 | 0.75 | 0.78 |

The tables don't include what the probe itself costs. A 10-step probe needs its own pooled
activity and entropy and five times as many correlation and MI samples. The judging pass on
100 bins took about 9 ms more per run than on 16, so probing from step 180 to 400 costs
about 2–3 ms per run, roughly 6 % of a corpus1-5s run under lookahead: 0.77 becomes about
0.83. A bin-boundary probe costs nothing: the judging metrics are there, and their completed
bins can be read mid-run.

Of the 23 false stops of the margin variant, most stay below the margin in the last third
and fail the full test on steadiness or the activity ratio; a few change for real (memory up
to 0.69, correlation up to 0.5 later).

## Conclusion

- A chaotic stop pays only with margins: about −25 % on 5 states, −17 % on 4, −8 to −10 %
  on 2 and 3 states (on top of the lookahead's 0.58 on 5s: about 0.44 of the time before
  3c), at 0.05–0.1 % of kept runs stopped, none of them tagged.
- The bin-boundary probe (bin 4, window 3, margins) is as good as the 10-step one once the
  probe cost is counted, needs no probe code, and was checked on every run rather than a
  sample.
