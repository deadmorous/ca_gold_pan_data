# A two-stage scan of corpus1-5s: rules that settle late at 64x64, run at 256x256 (2026-12-28)

Question (vibe 000011, milestone 4c, in graph_computation): are there rules whose 64 × 64
runs settle late, after a long transient, and that do something non-trivial on a bigger
field? It is the first scan with run stages, and a narrow, aggressive sieve on purpose.

## Scans

Both descriptions are in graph_computation, `ca_gold_pan/scans/examples/`.

- **`stages-5s`**: all 30 000 rules of corpus1-5s (random 5-state rules with `count_self`).
  - **Stage 1** is corpus1-5s: recipes fill-uniform, fill-sparse, pixel-1, patch-5, disk-16
    and their flips (9 runs per rule), 64 × 64, seed 1, 1000 steps, the drop tests and dull
    stops of corpus1-5s.
  - **Stage 2** is made only for rules that *enter* it: at least one stage-1 run passes
    `moving_quiet` or `late_settle`. Stage 2 is fill-uniform, fill-sparse and
    fill-sparse~flip at 256 × 256, seeds 1 and 2, 4000 steps (6 runs per rule), with the
    same drop tests and dull stops.
  - The run tests: `moving_quiet` passes a kept run with no global cycle, at least 85 % of
    the last frame in one state, and the best shifted match of the last two frames at least
    0.3 above the unshifted one (something moves rigidly over a quiet background).
    `late_settle` passes a run whose field first repeats at step 500 or later
    (`cycle_start` ≥ 500; for a run ended by the vanished stop, its stop step).
  - Time: 3 min 45 s on 32 threads.
- **`stages-5s-all`**: the comparison. The stage-2 runs for each of the first 3000 rules of
  corpus1-5s, with no entry test: 18 000 runs, 11 min.

Terms used below:

- **kept / dropped**: a run is dropped (to `dull/`) when a drop test, `vanished` or
  `chaotic`, judges it dull; otherwise it is kept.
- **global cycle**: the whole field repeats an earlier frame. The cycle metric finds periods
  up to 64 only (`cycle_period` 0: none found within the run).
- **aperiodic share**: the fraction of cells that, at the end, do not repeat in place with any
  period 1..8 (`period_hist_final[1]`). Moving objects count as aperiodic.
- **activity**: the fraction of cells that changed in the last step (`activity_last`).

**Classes** of a rule, from its six 256 × 256 runs:

| class | the rule's runs |
|---|---|
| 1 active | a kept run with no global cycle after 4000 steps and an aperiodic share of at least 5 % |
| 2 cells periodic | not class 1, and a kept run with no global cycle: under 5 % of cells aperiodic, but the field does not repeat with a period ≤ 64 (oscillators of mixed periods whose common period exceeds 64, or a few moving objects; the metrics do not tell these apart) |
| 3 late cycle | every kept run reaches a global cycle, at least one starting at step 1000 or later |
| 4 early cycle | every kept run reaches a global cycle, all starting before step 1000 |
| 5 all dropped | no kept run |

The 5 % threshold is a choice for this note, not calibrated.

## Files

- `classes.sql`: the views `big` (the 256 × 256 runs of both scans) and `cls` (a rule's class
  per scan).
- `results.sql`: the queries, each after a `.print` title line.
- `check.py` → `results.txt`: runs them on the catalog.

```bash
PYTHONPATH=ca_gold_pan/python:build/release/ca_gold_pan/python/module \
    .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-28_stages-5s/check.py \
    > ../ca_gold_pan_data/experiments/2026-12-28_stages-5s/results.txt
```

(from the graph_computation checkout, with the data repository next to it).

- Preset `queries/stages-5s-stage2.yaml`: the 504 stage-2 runs of `stages-5s` with a
  `rule_class` column, rows of a rule together, by class and then by the rule's median
  activity.

## Results

**Entry.** 84 of 30 000 rules entered stage 2: 82 by `late_settle`, 3 by `moving_quiet`
(one by both). The stage-1 runs passing `late_settle` are mostly from seeded recipes:
disk-16 (39 rules), patch-5 (30), pixel-1 (31), against fill-sparse (32) and fill-uniform
(20); a rule can pass with several. So "settles late at 64 × 64" is often slow growth from a
seed that fills the torus and then settles, while stage 2 runs only fill recipes.

**What the 84 rules do at 256 × 256** (504 runs: 472 kept, 24 dropped as chaotic, 8 as
vanished):

| class | rules | median activity of kept runs |
|---|---|---|
| 1 active | 20 | 0.116 |
| 2 cells periodic | 33 | 0.007 |
| 3 late cycle | 13 | 0.002 |
| 4 early cycle | 18 | 0.001 |

- Class 4: the long transient does not grow with the field.
- Class 3: it grows with the field, but every run still ends in a cycle.
- Class 2: practically settled (activity below 1 %); whether a few objects still move needs
  looking.
- Class 1 are the candidates: their 64 × 64 runs settled after 500–960 steps (or vanished
  late), and at 256 × 256 they are still active after 4000 steps. Thirteen have a median
  activity of 0.03–0.19 with 50–95 % of the field in one state; seven have 0.20–0.48 and
  mostly larger aperiodic shares (four of these also have chaotic-dropped runs). The table
  "stages-5s class-1 rules" in `results.txt` gives an example run of each.
- Of the 3 `moving_quiet` rules, one (5s:14340111…, 25 objects on a 99.8 % uniform field, no
  cycle) looks like objects moving on an empty field; it is class 2 because moving cells
  are not periodic in place. Of the other two, one is class 1 and one class 4.

**What the entry test misses** (the comparison, rules 0..2999):

| class without an entry test | rules | of them entered stage 2 of `stages-5s` |
|---|---|---|
| 1 active | 64 | 2 |
| 2 cells periodic | 21 | 3 |
| 3 late cycle | 3 | 3 |
| 4 early cycle | 37 | 1 |
| 5 all dropped | 2875 | 0 |

- 2875 of 3000 rules have all six 256 × 256 runs dropped, nearly all as chaotic.
- The 62 class-1 rules that did not enter are a different kind from the 20 that did. Their
  256 × 256 runs have a median activity of 0.36 and an aperiodic share of 0.94 (the 20
  entered rules: 0.12 and 0.35). At 64 × 64 their fill runs were already kept and never
  cycled within 1000 steps (179 of 186 fill runs kept, none with a cycle), so `late_settle`
  cannot pass: there is no cycle start. They are rules that stay active at any size without
  being dropped as chaotic, and the bigger field shows nothing that 64 × 64 did not.
- All 3 class-3 rules of the sample entered; 3 of 21 class-2 rules entered.

## Viewing (user, 2026-12-29)

The user watched one run per rule, all 84 (the stage-2 runs with fill-uniform, seed 1, in
the preset `stages-5s-stage2`).

- All 84 look non-trivial, and a couple of the most interesting rules tagged before are
  among them.
- The most interesting are in class 1, and each later class is less interesting on the
  whole. Best: 5s:123413111--011141-2-0130441231-124220; promising:
  5s:3230433312-02-3-04---232-3-1400432401.
- Exceptions, both movers:
  - "Ants", 5s:131-4-011-1-2-02---23232-1----414-013, is class 2. A few movers on a quiet
    field (its runs: activity about 1 %, 93 % of the field in one state) stay under the 5 %
    aperiodic threshold.
  - Gliders were seen in 5s:1-230214-332-2-322-2113243214--410032, class 4. The rule entered
    by `moving_quiet`; its 256 × 256 fill runs all cycle before step about 380, so the
    gliders are gone by the end, and the classes only read the end of a run.
- So on these 84 rules (selected by the entry test, a small sample) the classes are a usable
  order for viewing, not a measure of interest. Movers escape the end-of-run summary when
  they are few or short-lived; a sign of "something moves for a while" (e.g. the shifted
  match over time, not only at the last frame) would catch both cases. That is a question of
  metrics, apart from staged scans.

## Conclusion

- The entry test is narrow as intended (84 of 30 000) and finds what it aims at: rules whose
  settling at 64 × 64 is a finite-size effect. 20 of the 84 stay active at 256 × 256 after
  4000 steps, 13 more settle only after step 1000.
- Whether any class-1 rule shows non-trivial dynamics is for viewing, not counting; the
  metrics only say "active, not chaotic by the test, not periodic".
- Rules active at every size (the 62 missed ones and their like over all 30 000 rules) are
  outside this test by design; they are visible in corpus1-5s already as kept runs without a
  cycle.
- Seeded recipes brought most rules in, but stage 2 uses only fill recipes; a stage 2 with
  the recipe that passed (e.g. pixel-1 at 256 × 256) would ask the question the entry asked.
