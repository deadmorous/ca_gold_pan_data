# Dull tests independent of state count and field size (2026-12-26)

Vibe 000011 (staged scans), milestone 3a. The tests `vanished` and `chaotic` of experiment
`2026-12-25_trivial-runs` were tuned on corpus1-5s (5 states, 64×64). Before they move
into `ca` as named tests that drop runs from scans, their thresholds should mean the same
thing for any number of states and any field size. Here they are rewritten in normalized
form and compared with the old ones on all eight corpus1 scans (2–5 states, 64×64) and on
example-rules, which runs every rule, recipe and seed at both 64×64 and 128×128.

Ad hoc: nothing in the scans, marks or `ca_gold_pan` changes.

## Files

| File | What |
|------|------|
| `features.py` | Per-run quantities from the catalog into `features.parquet` (190 MB, not in git: rerun it, about 1 s) |
| `tests.py` | Old and new tests side by side; prints shares, size pairs, tagged runs |
| `results.txt` | Output of `tests.py` |

```bash
cd path/to/graph_computation
export PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module
.venv/bin/python ../ca_gold_pan_data/experiments/2026-12-26_normalized-dull-tests/features.py
.venv/bin/python ../ca_gold_pan_data/experiments/2026-12-26_normalized-dull-tests/tests.py
```

## What depends on what

Already independent of the state count N: entropies (divided by log₂ N), neighbour
correlation (rescaled by the chance 1 − Σp² that two independent cells differ: 0 for noise
at any N). Not independent:

- **Activity.** Noise changes 1 − Σp² of the cells: 0.5 for two even states, 0.8 for five.
  The old `activity > 0.3` asks less of five-state runs than of two-state ones.
- **Temporal mutual information.** Normalized by log₂ N, so a field with low entropy (one
  dominant state) has low MI even if every cell keeps its state: MI ≤ H.
- **Shares of cells.** `dominant ≥ 0.999` allows 4 stray cells at 64×64 and 16 at 128×128,
  but a remnant (a 2×2 square) has a size of its own.
- **Steadiness.** Bin-to-bin fluctuations of activity shrink as 1/√area, and are
  proportional to the activity's level.

Times that are local (a noise collapsing, a pixel dying) do not depend on the field size, so
the 20 steps of `vanished` stay in steps.

## The new tests

**`vanished`**: a cycle, and either the final field is uniform (0 cells off the dominant
state, at any period), or the cycle is still or blinking (period ≤ 2) and either it starts
within 20 steps with ≥ 99 % of the cells in one state, or ≤ 4 cells are off the dominant
state at the end. On 64×64 this is exactly the old test.

**`chaotic`**: no cycle, and over the last third of the time bins:
- normalized activity, activity / (1 − Σp²), > 0.55 (mean over the bins);
- |neighbour correlation| < 0.2 in every bin (unchanged);
- memory, MI / H, the share of a cell's entropy its previous state predicts, < 0.1 in every
  bin (instead of MI < 0.1);
- steady: standard deviation of activity over the bins < 0.03 · activity · √(4096 / area).

Σp² is not stored, so here it is estimated from the final dominant share with the rest
spread evenly over the other states (a lower bound of the normalized activity; exact for two
states). The C++ version will compute it exactly.

## Results (`results.txt`)

- **Normalized activity** of runs the old test calls chaotic: median 0.82–0.86, 5th
  percentile 0.65–0.68, for every N. Raw activity: medians 0.40 (N = 2) to 0.63 (N = 5).
- **vanished**: identical on 64×64. On 128×128 of example-rules, 48.3 → 48.0 % (runs with 5–16 stray cells are kept).
- **chaotic** drops slightly more at N = 2 (corpus1-2n 18.6 → 18.8 %) and about 4 % of the
  runs fewer at N ≥ 3 (corpus1-5s 81.1 → 77.0 %). Nearly all of that is memory: runs with
  0.10 ≤ MI/H < 0.12 and MI < 0.1, low-entropy chaos.
- **Tagged runs** (corpus1-5s 246, example-rules 175, a few elsewhere): no tagged run
  changes verdict. Memory < 0.12 would have kept the share near the old one, but hides
  8230 (fir, proliferator, stable chaos; MI/H 0.118). So 0.1.
- **Size pairs** (example-rules, the same rule, recipe and seed at 64² and 128²):
  - chaotic differs on 10 of 1947 pairs, as before. With steadiness relative but not
    scaled by area it was 17–19: 64×64 runs of 3n:110110-111-211211 fluctuate by 2–3 %.
  - vanished differs on 86 → 85 pairs (71 of them at N = 3). Nearly all are
    real: the 128×128 run ends with hundreds or thousands of cells, or does not cycle.

## Open

- The thresholds of the C++ tests are checked again after the rescan (milestone 3b), with
  exact Σp².
- Sparse chaos (one dominant state, low entropy) that keeps some memory is no longer
  dropped. Whether it is worth a look is a question for a review.
