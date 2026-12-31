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
