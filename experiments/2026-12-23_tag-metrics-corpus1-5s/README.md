# Tag-metrics on corpus1-5s (2026-12-23)

Tag-metrics learned on the tagged example-rules scan, used to order corpus1-5s (random
5-state rules, 64², 1000 steps) so that runs with wanted tags come first; the user reviewed
the top 30 runs (distinct rules) of each of 18 orders.

Experiments live in `experiments/YYYY-MM-DD_slug/` of the data directory (`ca_gold_pan_data`, by default next to the graph_computation checkout), each with its own
files and this kind of README. They are deliberately ad hoc: nothing here is part of the
repository's database, UI or CLI design; copy and change files from one experiment to the
next freely. Once a way of working proves itself, it may move into `ca_gold_pan`.

## Files

| File | What |
|------|------|
| `handover.md` | The session notes that led here: method, the review's lessons, next steps |
| `tag_metrics.py` | The prototype that wrote `report.html` (see below) |
| `report.html` | Recipes, the scan's marked runs, top 30 runs of each tag-metric |
| `review.txt` | The user's review of every run in the 18 lists of `report.html` |
| `import_review.py` | Turns `review.txt` (+ `report.html`) into the two CSV files |
| `review_lines.csv` | One row per run of each list, as reviewed |
| `verdicts.csv` | One row per reviewed run: all its verdicts together |
| `record_tags.py` | Records the positive verdicts as marks (`tags.csv`); dry run by default |

## The tag-metrics

Method in `handover.md` ("The prototype") and in `ca_gold_pan/doc/tag-statistics.tex`
(section "Tag-metrics"). Run from the repository root (~40 s):

```bash
PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module \
  .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-23_tag-metrics-corpus1-5s/tag_metrics.py \
  corpus1-5s OUT.html
```

## Verdicts

A **verdict** says whether a run has a tag: `+partition` (it has), `-fractal` (it does not).
Verdicts complement marks without changing them: marks stay as they are (the tags noticed
in an aspect; an absent tag means "not noticed", not "absent"), and verdicts are kept here
only, as the answers of this review.

`python3 import_review.py` rewrites both CSV files from `review.txt` and `report.html`;
it fails on a tag that is neither in the glossary nor in its list of new tags.

### `review_lines.csv`

| Column | Meaning |
|--------|---------|
| `run` | `corpus1-5s:<run_index>`, as in the UI and `ca_gold_pan mark` |
| `list` | The order (tag-metric) the run was shown in |
| `list_tag` | The tag the verdict is about: the list's name, or for "best of wanted" the tag in parentheses (the best-scoring of the 16) |
| `verdict` | `+` the run has `list_tag`, `-` it does not |
| `tags` | Tags the review names after `:`: tags the run has, some, not all |
| `periods` | Numbers among them: tags of the aspect `periods` |
| `comment` | The rest of the line |
| `source` | `listed`: the line names the run with a verdict; `same as above`: the line says `...`, taking the verdict, tags and comment of the line above; `gap`: the report showed the run but the review skipped it (a bare `...` line); it gets the verdict of the line above on the list's tag, and no tags; `corrected`: a verdict given after the review (`CORRECTIONS` in the script: 222723 is fast-drain, not fast-crystallization) |
| `start`, `score` | As printed in the report (empty for `gap`) |

The review's words, used in comments: `dies` = blank or underpopulated, still or with
oscillators, no texture; `freezes` = still or almost still (with oscillators). "Dies in N
steps" matches the column `cycle_start`.

### `verdicts.csv`

One row per run (401 runs; a run can be in several lists):

| Column | Meaning |
|--------|---------|
| `run` | `corpus1-5s:<run_index>` |
| `verdicts` | Space-separated, sorted by tag: `+t` from a `+` on list tag t and from every tag after `:`; `-t` from a `-` on list tag t; plus verdicts found only in free text (`FREE_TEXT` in the script: `+balloon` for 30909, 242499, 39768, 74619; `+worm` for 15727; `+metastable-islands` for 10561). No run has both `+t` and `-t` |
| `periods` | The periods named |
| `lists` | The lists the run was in |
| `comments` | The comments of its `listed` lines, joined with ` \| ` |
| `start` | The start (recipe name) |

Name changes from the review: `fractal-filler` → `fractal-fill`, `dumb-filler` →
`dumb-fill`, `baloon` → `balloon`. New tags (in the glossary since 2026-12-24): `balloon` (a
structure inflates and freezes), `fir` (growing cones of directed proliferators; seen only at
500², so no 64² run carries it), `metastable-islands` (10561: islands of a fixed shape appear
in chaos, live long, then vanish).

Caveats:

- Absent verdicts are unknown, as with marks: `-t` exists only for the list's tag.
- Verdicts are of one pass by one person through runs chosen by flawed scores, mostly dying
  runs; for `coarse` the `+` are real but worthless (a dead field with one 2×2 square).
- `same as above` copies tags too; the review used `...` for runs that looked the same.

### Recording positive verdicts as marks

```bash
source path/to/graph_computation/ca_gold_pan/python/env.sh   # sets CA_GOLD_PAN_CMD
export CA_GOLD_PAN_AUTHOR=stepan
python3 record_tags.py            # dry run: per run and aspect, the tags it would add
python3 record_tags.py --apply    # adds them with `ca_gold_pan mark`
```

- Every `+tag` and period of `verdicts.csv` becomes a tag of the aspect the glossary gives
  (`NEW_TAG_ASPECTS` in the script for new tags); the dry run shows the lists each came from
  (`review_lines.csv`).
- Marks replace an aspect's tags, so the new tags are added to your current mark of that
  aspect (the one without a step); a run or aspect with nothing new gets no line.
- Negative verdicts stay in the CSV only.
- The command: `$CA_GOLD_PAN_CMD`, else `ca_gold_pan` run through bash, which finds a program
  on `PATH` or an exported shell function (`export -f ca_gold_pan`).
- Running it again after `--apply` finds nothing to add.

Applied on 2026-12-24 by the user.

On 2026-12-24 (dry run): 571 tags for 221 runs; none of the reviewed runs had marks yet.

## Results

Per list: `+` / `-` of the 30 (from `review_lines.csv`).

| List | + | - | | List | + | - |
|------|---|---|-|------|---|---|
| interesting | 0 | 30 | | size-diversity | 8 | 22 |
| best of wanted | 16 | 14 | | surface-tension | 1 | 29 |
| crystallization | 15 | 15 | | phase-diversity | 13 | 17 |
| fast-crystallization | 2 | 28 | | sponge | 10 | 20 |
| partition | 12 | 18 | | proliferator | 16 | 14 |
| porous-media | 0 | 30 | | glider | 0 | 30 |
| coarse | 25 | 5 | | oscillator | 30 | 0 |
| zebra | 12 | 18 | | fractal | 0 | 30 |
| | | | | fractal-fill | 0 | 30 |
| | | | | fireworks | 0 | 30 |

Main lesson: **death mimics behaviours** (details in `handover.md`). Example-rules hardly
ever die, so the recipes never had to tell a behaviour from dying; in the corpus dying
dominates.

Needles (runs worth keeping): balloons 30909, 242499, 39768 (and small ones in 74619);
worms 15727, 43029, 136886; lateral branching 138425, 38687; a proliferator from a random
patch freezing midway 149640; fixed-shape islands in chaos 10561; slow proliferation with a
clean boundary 121549; new textures 24165, 29745, 21953; 92630 interesting (also at 500²);
fir at 500² from the 15 runs of the fast-crystallization list that die to one 2×2 square at
64² (126803, 251921, 107966, 21728, 146963, 144244, 143497, 12286, 227647, 268840, 157807,
44389, 113563, 114571, 216199).

## Next

Verdicts as data for: rerunning the evidence on corpus1-5s and refitting recipes in the
population searched; a gate against early death learned from the negatives; a
crystallization–drain metric (handover, next steps 1–3). Each as a new experiment folder.
