# Trivial runs of corpus1-5s (2026-12-25)

Do the tag-metrics of experiment `2026-12-23_tag-metrics-corpus1-5s` find more when trivial
runs (vanished, featureless chaos) are left out? The definitions are rules on existing
metrics, checked against the runs the user has tagged; the measure is a light review of the
top 10 of 10 lists, compared with the same lists last time.

Ad hoc, like every experiment here: nothing in the scans, marks or `ca_gold_pan` changes.

## Files

| File | What |
|------|------|
| `flags.py` | Computes the flags of every corpus1-5s run, writes `flags.csv`, prints shares per start and the check against tagged runs |
| `flags.csv` | Per run: `vanished`, `chaotic` (0/1) and the numbers they are based on |
| `tag_metrics.py` | The prototype of the earlier experiment, leaving flagged runs out; writes `report.html` and `review.txt` |
| `report.html` | Recipes and top 30 per tag-metric, as last time (links need `ca_gold_pan ui`) |
| `review.txt` | The review: top 10 of 10 lists, earlier verdicts filled in, the user's verdicts and remarks |
| `import_review.py` | Copied from the earlier experiment: `review.txt` to `review_lines.csv` (per line) and `verdicts.csv` (per run); same columns as there |
| `record_tags.py` | Copied unchanged: records the positive verdicts as marks (dry run; `--apply`) |

```bash
source path/to/graph_computation/ca_gold_pan/python/env.sh
python3 flags.py
cd path/to/graph_computation && PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module \
  .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-25_trivial-runs/tag_metrics.py \
  corpus1-5s ../ca_gold_pan_data/experiments/2026-12-25_trivial-runs/report.html
```

## Flags

A flag is a yes/no property of a run computed by a fixed rule from its metrics. Flagged runs
are left out of the lists; they stay in the catalog.

**`vanished`**: the run reaches a cycle, and the field is uniform at the end (one state on
≥ 99.99 % of the cells, cycling with any period: all cells switch state together, period 3
or 4, as in 205390; added after the review), or the cycle is still or blinking (period ≤ 2)
and either
- within 20 steps, with one state on ≥ 99 % of the cells at the end (a single pixel that
  dies, a noise that collapses), or
- at any time, with one state on ≥ 99.9 % of the cells (blank, or one tiny remnant such
  as a 2×2 square).

The period condition keeps fireworks: they cycle at once with few dots (≥ 99.6 % one state)
but keep replicating with period 32 or 62. Balloons are kept by their remains (87–96 % one
state); worms in 43029 end almost empty (99.6 %) but after 184 steps. Accepted losses:
bubbles that end blank (14473, 57618).

**`chaotic`**: no cycle in 1000 steps, and over the last third of the time bins:
mean activity > 0.3, |neighbour correlation| < 0.2 (0.1 before the review: chaos with
one dominant state, 238330, has 0.12–0.18) and temporal mutual information (lag 1)
< 0.1 in every bin, and activity steady (standard deviation over the bins < 0.01). Judged
on the end only: a long transient (9092: two phases, one slowly wins, then chaos) does not
save a run. Accepted losses: proliferators whose growing area is chaos (47102, 156344,
260798).

### Results

The lists below were made and reviewed with the rules before the review (vanished 5.0 %,
chaotic 73.8 %, kept 21.3 %); the tightened rules give:

| Start | vanished | chaotic | kept |
|-------|---------:|--------:|-----:|
| fill-uniform, fill-sparse, patch-5, disk-16 (and flips) | 0.1–0.3 % | 87 % | 13 % |
| pixel-1 (and flip) | 24 % | 60 % | 16 % |
| all 270,000 runs | 5.4 % | 81.1 % | 13.6 % |

- Tagged corpus1-5s runs hidden (234 tagged): `vanished` 34 (the same with both versions),
  tagged `fast-drain`, `still`, `coarse`, `islands`, `underpopulated`, `blank`, and two
  `bubble`; `chaotic` 3 (`chaos noise proliferator`, the accepted losses).
- `chaotic` (before the review) on example-rules (rules chosen as interesting): 3 % of runs
  (74 % in corpus1-5s); of 172 tagged runs it hides 7, tagged `noise`, `stable-chaos`, `seen`
  (one also `partition`, ending in chaos).
- Featureless chaos is the typical random 5-state rule; a quick death is rare except from a
  single pixel.

## The lists without trivial runs

The recipes are the same as last time (learned on example-rules); ranks are recomputed among
the runs kept. Of the 100 runs in the top 10 of the 10 lists, 63 were reviewed last time;
37 are new.

Finding before the review: leaving out 79 % of the corpus hardly changes the lists. Their
misses last time were not trivial by these rules: most freeze or drain within 20–130 steps
into a still, textured or nearly empty field. Real positives end the same way (proliferators
from patches freeze after 50–72 steps with 89–99.5 % one state; balloons freeze after 22–60
steps; 92630 after 55), so the end of a run cannot separate them. Only the glider list
(all blank within 1–2 steps last time) and the fireworks and fractal-fill lists (blank after
22–55 steps, caught by the blank-end rule) changed much.

## Review

`review.txt`: per run `+` or `-` after the score; earlier verdicts are filled in. A bare `...`
takes the verdict of the line above (glider, fireworks: the closing remarks say none has it).

Hits in the top 10 (last time → now):

| List | Last time | Now | Note |
|------|----------:|----:|------|
| interesting | 0 | 0 | unchanged list |
| glider | 0 | 0 | 9 of 10 trivial (blank with period 3, or chaos with a dominant state): the rule gaps fixed after the review; all 9 now flagged |
| fireworks | 0 | 0 | all patch-5 runs that die fast; one keeps a glider (564) |
| fractal-fill | 0 | 3 | pixel-1 runs (73768, 207544, 251220) replace patch-5 runs that went blank |
| porous-media | 0 | 0 | |
| surface-tension | 0 | 0 | |
| fast-crystallization | 2 | 2 | 256636 new (long curved stable islands) |
| coarse | 7 | 5 | 4 earlier hits are `vanished` (coarse remnants of a fast drain: 14473, 130032, 48871, 43245); 2 new |
| crystallization | 5 | 5 | unchanged |
| proliferator | 7 | 7 | unchanged |
| all | 21 | 22 | |

Conclusion: leaving out trivial runs does not make the tag-metrics better. It removes noise
from the lists (the glider list was all trivial), but what remains on top is still not the
tag. The user's remarks point to why:

- **Local structures** (glider, fireworks): whole-field metrics are unlikely to find them.
  In every run tagged with a moving structure, more happens besides; no run starts from a
  bare moving object. A firework is a structured proliferator: it reproduces its seed at a
  distance in all directions, the seed living on or dying, and comes from a single pixel; it
  could be described by a few parameters. The fireworks list holds patch-5 runs only,
  because the recipes pool pixel and patch starts.
- **Surface tension**: boundaries between partitions get smoother over time. With a still
  end it shows only briefly, while the boundary settles (example-rules:3171); in a dynamic
  equilibrium it lasts while more than one phase is left (example-rules:3501), likely with
  `population-dance`. It usually comes with `partition` and `porous-media`; none of the runs
  in the list has them. Some runs tagged `population-dance` may be missing
  `surface-tension`.
- **Coarse** loses hits to `vanished`: a fast drain leaving coarse islands is trivial by the
  rule, though tagged `coarse`.

New tags from the review (recorded with `record_tags.py`): 85285 (bubble, period-18
oscillator), 256636 (long curved stable islands, "might be novelty"), 564 (`hv-glider`),
73768 and 207544 (`fractal-fill`), and `chaos`/`noise`/`crowded` on the chaotic glider-list
runs.
