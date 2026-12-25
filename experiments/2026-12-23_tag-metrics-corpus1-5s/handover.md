# Handover: tag-metrics on corpus1-5s, the user's review, next steps

Written 2026-12-23 at the end of a session on another host. Repository
`graph_computation`, branch `find-fancy-ca`. Files referenced as `~/ca_gold_pan_local/...`
are in the shared data folder.

## Before starting

- **Commits**: this work added two commits on `find-fancy-ca` (`4b0e0a2` backlog 000011,
  `f3a0ad4` vibes 000007 and 000008). Check they are on this host (`git log`); if not, they
  have to be pushed from the other host first.
- **Author**: the existing marks are by author `stepan`. Set `export CA_GOLD_PAN_AUTHOR=stepan`
  before running `ca_gold_pan ui` or `mark`, or new marks go under the login name (backlog
  000011 is about the Run view showing only the current author's tags).
- Build and venv as in `CLAUDE.md` (Python module needed). The launcher is
  `build/release/ca_gold_pan/python/ca_gold_pan`.

## Read first

- `vibes/000006_metrics-vs-tags-findings.md` and `vibes/000003_scanner-plan.md` ("M7.1 in
  detail", Progress 2026-12-20): how metrics are compared with tags (features, AUC within a
  start, chance level by shuffles).
- `vibes/000007_finding-interesting-rules-concepts.md`: the agreed concepts (feature space,
  question, evidence, search, selection, metric engineering; quality vs novelty; rules vs
  runs; transfer from example-rules to the corpus).
- `vibes/000008_metric-ingredients-and-orthogonalization.md`: a raw, unplanned idea
  (tag-free growth of the metric set). Not for now.

## Where the discussion went

The user felt stuck between directions (vibes 6–8) and chose a practical step back: within
the existing workflow (scan, run ids, sort by a value in the UI), build **tag-metrics** that
order a corpus scan so that needles come up, plus **meta-metrics** for "interesting".
The user's views to respect:

- Automatic tagging / neural networks are not the goal; finding interesting rules is.
- The user rates their own tags as crude (limited time, possible bias, deliberate
  omissions); useful as lighthouses.
- Tags such as `blank`, `still`, `fast-drain`, `underpopulated`, even `noise` and
  `stable-chaos`, are **not unwanted**: they describe phases or end states of runs that can
  be interesting (a bubble ends blank; noise inside a phase of a partition). Only the verdict
  `dull` is negative.
- Starts: keep pixel starts (fractal fillers), `patch-5`, `fill-sparse`; the user said
  `disk-16` may be dropped, but 2 of the 15 previously marked corpus1-5s runs are on
  `disk-16` (one `interesting`, with gliders): worth raising again.
- 64²: early extinction loses interesting rules (e.g. fat worms), yet interesting things
  may happen before the last frame.
- The user wants **plain math** behind the statistics, not names (they asked what AUC/ROC
  really is).

## The prototype

`~/ca_gold_pan_local/tmp/tag-metrics-prototype/tag_metrics.py`, output
`~/ca_gold_pan_local/tmp/tag-metrics-corpus1-5s.html` (links need `ca_gold_pan ui` on
`http://127.0.0.1:8765`). Run from the repository root:

```bash
PYTHONPATH=$PWD/ca_gold_pan/python:$PWD/build/release/ca_gold_pan/python/module \
  .venv/bin/python ~/ca_gold_pan_local/tmp/tag-metrics-prototype/tag_metrics.py \
  corpus1-5s OUT.html          # ~40 s
```

Method:

- Features (`features.py`) of example-rules and of the target scan; each feature as a
  percentile rank r ∈ (0, 1) within the runs of the same scan, start, state count and size.
- Per tag: the 3 distinct best features on example-rules (`tagstats.pair_auc`,
  `distinct_best`), each with a sign (+ if AUC > 0.5). Score of a run
  S = mean over the 3 terms of r (term +) or 1 − r (term −); equal weights. At least 2 of 3
  terms defined.
- A tag-metric applies only to the start families where the tag had ≥ 2 positives in
  example-rules: dense (`fill-uniform`, `fill-sparse`, flips), localized (`pixel-1`,
  `patch-5`, flips); `disk-16` left out.
- 16 wanted tags (crystallization, fast-crystallization, partition, porous-media, coarse,
  zebra, size-diversity, surface-tension, phase-diversity, sponge, proliferator, glider,
  oscillator, fractal, fractal-fill, fireworks), the meta-metric `interesting` (the verdict
  tag's recipe), and "best of wanted" (max of the 16 scores).
- HTML: the recipes; the scan's marked runs with percentile and rank (`0.99 #1079` = above
  99 % of scored runs, 1079th highest; not a run index); per score the top 30 distinct rules.

## The user's review

`~/ca_gold_pan_local/tmp/tag-metrics-corpus1-5s_review.txt`: the user viewed every run of
the 18 lists. Format, per list (`## <tag-metric>`):

- `- <run_index> <start> <score> [(<tag>)] [+|-] comment[: tag tag ...]`
- **`+` = the run has the list's tag, `-` = it does not** (confirmed by the user: usable as
  a negative for that tag). For "best of wanted" the tag is the one in parentheses.
- Tags after `:` are tags the run has (some, not all). Bare numbers among them are periods
  (aspect `periods`), e.g. `oscillator 1 2`.
- `...` as a comment: the same verdict and comment as the run above.
- A list ending in `...` (no more runs listed): the user saw the remaining runs of that list
  in the HTML (top 30) and the closing remark applies to them (e.g. glider: "All die in 1-2
  steps, resulting in a blank"; porous-media: all die fast, underpopulated). Their run
  indices are in the HTML.
- Words: `dies` = blank or underpopulated, still or with oscillators, no texture;
  `freezes` = still or almost still.

Tally (verdict, with `...` inheriting): proliferator 16/30 (all hits on `patch-5`; misses
are `fill-uniform` drains); crystallization 13/30 (misses mostly drains); partition, zebra,
phase-diversity, sponge 10–12 of ~30 (confused with each other); size-diversity 8/30;
best of wanted 14/30; coarse 25/30 but worthless (dead fields with one 2×2 square);
oscillator all, but trivial; **interesting, glider, fractal, fractal-fill, fireworks,
porous-media, surface-tension, fast-crystallization about 0**.

Main lesson: **death mimics behaviours.** Example-rules hardly ever die, so recipes never
had to tell a behaviour from dying; in the corpus dying dominates. `interesting` rewards a
clean phase change (noise → nothing is clean), glider and fireworks reward low entropy
(blank is lowest), coarse rewards neighbour correlation (a lone 2×2 square). The user's
"dies in N steps" equals `cycle_start` (checked: 96, 81, 14, 14, 1, 5, 7), but a cut at
`cycle_start` ≥ 64 removes only 32 % of misses and 19 % of hits (drains of a few hundred
steps are the harder part).

User's other remarks worth keeping:

- Crystallization and drain lie on a continuum: crystallization means the frozen part no
  longer changes; the less the frozen part near the boundary still changes, the closer to
  crystallization. → a candidate metric (how much of the already frozen area re-melts).
- Size diversity can't be judged from symmetric pixel starts at 64² (effectively 32²; size
  differences along symmetry lines are artefacts).
- Phase diversity does not count when one phase is blank / underpopulated, nor for
  crystallization (one still, one moving phase).
- Proliferators show best from patch starts; uniform starts hide them by interference.
- Texture tags (sponge, scatter, islands, maze) lack clear definitions.

Needles found (corpus1-5s run indices): balloons 30909, 242499, 39768; worms 15727, 43029,
136886; lateral branching 138425, 38687; proliferator from a random patch freezing midway
149640; fixed-shape islands appearing in chaos 10561 (no tag for it yet); slow proliferation
with a clean boundary 121549; new textures 24165, 29745, 21953; 92630 interesting (tried at
500²); growing cones at 500² ("fir"?) from the runs that die to a 2×2 square at 64².

## Next steps (proposed, user agreed they are good; order not chosen yet)

1. **Import the review as data.** ~350 corpus1-5s runs with verdicts, whose negatives are
   typical corpus runs. Then rerun the evidence on corpus1-5s (`ca_gold_pan report tags
   --scan corpus1-5s`) and refit the recipes in the population actually searched. Open
   points, settle with the user first:
   - **Vocabulary**: `fractal-filler` vs existing `fractal-fill` (and `fractal`),
     `dumb-filler` vs `dumb-fill`, `baloon` (spelling: `balloon`?); new tags `broken-maze`,
     `worm`, `lateral-branching`, `fir` (seen only at 500², so not a tag of the 64² run).
     Check the glossary (`labels/glossary.yaml`) and `ca_gold_pan tags` for owners.
   - **Negatives have no place in marks today**: a mark is the set of tags of an aspect;
     M7.1 negatives are "another tag of the same aspect" (decision (b) in vibe 3). A
     reviewed `-` ("does not have tag T") needs a representation (a verdict log next to
     the marks, or a convention) — a design decision.
   - **Marks replace the aspect's tags** (`ca_gold_pan mark SCAN:INDEX aspect=t1,t2`, latest
     line wins, per author and step): an import must merge with the user's existing
     marks of a run, not overwrite them. Aspects of tags from the tag owners.
   - Partial tags: tags after `:` are not exhaustive (an absent tag is unknown, not
     negative).
2. **A gate against early death** for tag-metrics (transient length `cycle_start`,
   population, blank), learned from the review's negatives rather than set by hand.
3. **A crystallization–drain metric** (re-melting of frozen area): a candidate aimed at a
   real gap; prototype in Python on replayed fields (`core.step_field`), C++ only if it
   helps (registry, golden records, `doc/metrics.md`, CPU and GPU).
4. **A LaTeX note** `ca_gold_pan/doc/tag-statistics.tex` (pdflatex is available): percentile
   ranks, AUC as the share of (positive, negative) pairs ordered right with ties half, its
   equality with the area under the ROC curve (short proof), Mann–Whitney U, the shuffle
   chance level with the max over features, the bootstrap over rules, the tag-metric score.

Explanation already given to the user (for consistency): r_f(i) = (#{j in g: f_j < f_i} +
½#{j ≠ i in g: f_j = f_i} + ½) / n_g; S(i) = ⅓ Σ_k (r or 1 − r); AUC = (1/|pairs|)
Σ_{(p,n) same start} ([x_p > x_n] + ½[x_p = x_n]); 1 / 0 perfect (0 reversed, hence the −
sign), 0.5 no information.
