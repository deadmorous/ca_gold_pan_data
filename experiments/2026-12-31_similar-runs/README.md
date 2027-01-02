# Calibrating the distance of similar runs (vibe 000014, A3)

**Question.** Which distance between runs, and which threshold δ (`delta`), lets a scan keep
one representative of runs that look alike, without merging runs that look different?

**Method** (`calibrate.py`, output in `results.txt`):

- Runs: those with marks (tags) in `runs_marked`, one per trajectory (identical runs from
  several scans counted once): 274 runs.
- Pairs: two tagged runs of the same rule, size and protocol: 57 pairs.
- A pair is **compatible** if, in every behaviour aspect (moving_structures, texture,
  dynamics, periods) that both runs are tagged in, one tag set contains the other; it is
  **conflicting** if in some such aspect neither contains the other: 20 compatible and 37
  conflicting pairs.
- Distances: the one of `ca_gold_pan.similar` (each of 6 time series a group, the final-frame
  values one group; the largest over groups of the mean absolute difference; different
  global cycles give infinity), and variants (every column a group, series only, finals only).
- Effect: representatives per δ for the island runs of each rule of the scan
  `islands-examples` (A2 version: `max_speed` 0.75, no reduction; its description, spec and log are committed with this experiment, the scan itself is replaced by the A3 rerun).

**Results.**

- The closest conflicting pairs are at 0.053, 0.054, 0.058, 0.059 (crystallization runs tagged
  islands vs fractal texture; night-sky runs tagged fast-drain vs fractal-fill). So no
  conflicting pair lies within δ ≤ 0.05; at δ = 0.075, 4 of 37 do (10.8 %).
- Few compatible pairs are close (10 % within 0.05): tags are rarely given to runs that look
  alike, so they bound δ from above only.
- The first version made every final-frame column its own group; then one final value
  (often `ctx_entropy_s2_final`, a single number) decided most representatives of fractal
  fillers. With the final-frame values as one group, the decisions come from the series
  (`ctx_entropy`, `state_entropy`, `occupied`), and the representatives fall, e.g. at
  δ = 0.05, fractal_filler-1 13 → 3, serpinsky-1 96 → 28.
- Representatives at δ = 0.04 (runs → representatives): fractal_filler-1 429 → 3,
  fractal_filler-2 530 → 30, weaver-1 732 → 13, serpinsky-1 429 → 38, fat_worms 123 → 48,
  hv_gliders 88 → 6, life 7 → 7.

**Choice** (Claude's proposal): δ = 0.04, a margin below the closest conflicting pair. It is the
`similar` setting of the rerun descriptions `islands-examples` and `islands-5s`.

## Revision (2027-01-02): the pairs viewed, a new definition

The user viewed the 9 pairs of tagged runs with conflicting tags that lie within 0.1 under
some variant of the distance (cycles compared, only cycle found or not, cycles ignored), and
judged them (the user's words, shortened):

| pair | runs | judgement |
|---|---|---|
| 1, 2 | corpus1-5s:80380, 80381, 80384 | similar; the tags can be united |
| 3, 5, 6 | example-rules:1455/1485, 1521/1551, 1587/1617 | same behaviour; different start (transient, symmetry) from different initial states; `fractal` and `islands` misleading; all six alike, across three rules |
| 4 | example-rules:201/231 | same final still state, different transients |
| 7 | corpus1-5s:236476/236479 | same behaviour, different start; tags can be united |
| 8 | example-rules:3039/3069 | **different**: 3039 shows nontrivial dynamics (a worm) before it dies, 3069 is a plain fill; the rule is very interesting and such runs should not be missed |
| 9 | stages-5s:323837/323841 | similar; tags can be united |

Pairs 1, 2, 7 and 9 were apart only by their global cycles (e.g. 6 against none, 6 against 42):
a few oscillators of different periods. Pair 8 was at 0.077: its series differ in 3 of 16 time
bins only, and the mean over bins dilutes them; the series `shift_match` (movement), not in the
signature then, differs by about 0.2 (0.9 against 0 while the worm moves).

Islands-5s at δ = 0.1, cycles ignored, joined 11 runs of spaceship islands to runs of other
ships or of non-spaceship islands (a small ship on 64 × 64 changes the metrics little). The
user: spaceships are privileged for now; rotated or mirrored copies of one ship may collapse.

**New definition** (`ca_gold_pan/doc/metrics.md`, "Similar runs", in graph_computation):
global cycles not compared; the `shift_match` series added as a seventh series group; runs of
spaceship islands similar only to runs of spaceship islands of the same period and speed (shift
up to rotation and mirroring); δ = 0.1. Estimated by reducing again the runs the A3 scans
stored (kept runs and up to 20 similar runs per representative; the true counts are somewhat
higher):

| variant | islands-5s representatives | spaceship representatives | ships joined to another kind | islands-examples representatives | pair 8 joined |
|---|---|---|---|---|---|
| A3 (δ 0.04, cycles apart) | 5749 | 186 | 2 | 658 | no |
| δ 0.1, cycles ignored | 1683 | 173 | 11 | 219 | yes |
| + `shift_match` | 1948 | 183 | 2 | 277 | no |
| + spaceship kinds (chosen) | 1950 | 184 | 0 | 278 | no |
| the same at δ 0.15 | 1560 | 182 | 0 | 197 | no |

At δ 0.15 one more conflicting pair joins (example-rules:795/825, broken maze against fractal
carpet), so δ stays 0.1. Left open: short transients without movement are still diluted by the
mean over time bins.
