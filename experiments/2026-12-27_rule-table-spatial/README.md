# Spatial features of rule tables on tagged runs (2026-12-27)

Question (vibe 000013, rule pre-analysis, in graph_computation): can the rule table alone,
without running, tell that a rule grows a nice still or periodic pattern from a pixel
(fractal fillers), or that it crystallizes?

## Files

- `features.py`: features of a table for a uniform background state v: whether the
  background is fixed, whether a single defect gives birth next to it (`grow1`), the mod-2
  front ("born next to one defect, not next to two", `xor`), agreement with an affine map
  mod N over k defects (`affine`), the still share per state (`still`, `still_hi` over the
  upper half of the sums), the NoChange share.
- `check.py` → `results.txt`: the features of tagged runs (fractal, fractal-fill,
  sierpinski; crystallization; balloon; fills) on the background of each run's recipe, with
  percentiles among all corpus1 rules of the same space, and the population's rates.

```bash
PYTHONPATH=ca_gold_pan/python:build/release/ca_gold_pan/python/module \
    .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-27_rule-table-spatial/check.py
```

(from the graph_computation checkout, with the data repository next to it).

## Results

- Growth from a pixel on a stable background holds for every tagged fractal, but also for
  33 % of stable 2n backgrounds and 99 % at five states: a gate, not a discriminator.
- Front signatures do not discriminate: the mod-2 front holds for 9 of 13 tagged 2n
  fractals and about two thirds of random rules that grow; affine over 2+ defects for 8 of
  13 (random 2n: 67 %; at five states 2 of 9 against 37 %).
- The still share separates freezing fills from non-freezing patterns: 2n
  `fractal-fill`/`still` at percentiles 91–100, `fireworks`/`blow-up`/`dot-grid` at 0–52;
  3 of 4 tagged 5s `fractal-fill` rules at 87–100 over the upper sums. Mostly the NoChange
  share.
- Blind spot: monotone tables without NoChange (fast crystallizers among the example rules,
  e.g. `3n:00000001112222222`) are at percentile 0 of the still share, though every cell of
  their coarsened fields is still: the share should be weighted by the sums that occur.

Conclusion (in vibe 000013): the table gives gates and tendencies (freezing, coarsening),
not geometry. Small and biased sample: most 2n and 3n tags come from the hand-picked
example rules.
