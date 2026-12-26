# Threshold review of the dull tests (2026-12-26)

Vibe 000011 (staged scans), after milestone 3c-3. Question: many kept corpus1 runs look
vanished or chaotic; which looser parameters of `vanished` and `chaotic` would drop them, and
which tagged runs would go with them?

## Data

- `features.py`: the tests' features for every corpus1 run of the rescan at 3f42ef1 (2.85 M;
  `features.parquet`, not in git) and the tests as SQL with parameters. With the default
  parameters the SQL verdicts equal the rescan's `dull_reason` for every run.
- `review.py` → `results.txt`: kept runs near each test, and a grid of candidates: runs each
  would drop (all kept runs: 1.09 M; tagged: 211), per scan, and the tagged ones.

## Results

**vanished.** 34 000 kept runs end in a cycle with ≥ 99 % of the cells in one state; 24 000 of
them still or blinking with more than 4 cells left, 9 000 with longer periods (3–4: 5 700;
9–64: 2 400, gliders and fireworks). The remnants are mostly 9–64 cells.

| candidate (period, cells) | dropped | % of kept | tagged |
|---|---|---|---|
| 2, 4 (today) | — | — | — |
| 4, 4 | 2 893 | 0.27 | 0 |
| 2, 8 | 4 033 | 0.37 | 4 |
| 4, 8 | 7 240 | 0.67 | 5 |
| 4, 16 | 14 698 | 1.35 | 9 |
| 2, 64 | 45 804 | 4.21 | 20 |
| 64, 64 | 56 727 | 5.21 | 34 |

Tagged at (4, 8): corpus1-5s 35501 (fast-drain, still), 57620 (fast-drain, bubble,
oscillator, underpopulated), 85284 (coarse), 160304 (proliferator), 222723 (fast-drain,
coarse). Larger remnants take drains and proliferators with them (`results.txt`).

**chaotic.** 387 000 kept runs have no cycle and normalized activity > 0.55. Memory fails for
309 000 of them, and 294 000 of those lie between 0.1 and 0.2: one large group just above the
threshold (90 % of such runs at 4 and 5 states). Correlation fails mostly at 2 states (62 000).

| candidate (memory, corr) | dropped | % of kept | tagged |
|---|---|---|---|
| 0.1, 0.2 (today) | — | — | — |
| 0.12, 0.2 | 96 282 | 8.9 | 1 |
| 0.15, 0.2 | 196 098 | 18.0 | 2 |
| 0.2, 0.2 | 275 873 | 25.4 | 3 |
| 0.3, 0.2 | 286 972 | 26.4 | 3 |
| 0.1, 0.25 | 37 482 | 3.4 | 0 |
| 0.2, 0.3 | 338 696 | 31.1 | 5 |

Tagged at memory 0.2: corpus1-5s 8230 (fir, proliferator, stable-chaos, noise; memory 0.118),
38687 (chaos, lateral-branching, proliferator, worm, noise; 0.147), 136886 (chaos,
proliferator, worm, noise; 0.171). All three are tagged noise.

Per scan, a memory of 0.15 drops about 5 % of the kept runs at 2 states, 19–21 % at 3,
36–40 % at 4 and 54–57 % at 5 (corpus1-5s: 47 693 → 20 300 kept).

## Browsing in the web UI

Presets in `queries/` list the kept runs the most aggressive candidates would drop, in a
stable random order, computing the tests' features from the catalog (counts equal the grid's):

- `review-vanished-loose`: vanished {period: 64, cells: 64}; 56 727 runs over corpus1.
- `review-chaotic-loose`: chaotic {memory: 0.3}; 286 972 runs over corpus1.

Change the thresholds in the presets' WHERE clauses to browse other candidates.

## Decision and the chaotic stop

The tagged runs these candidates drop are fine to drop (the user, 2026-12-26), so corpus1 is
described with `drop_runs: [{vanished: {period: 64, cells: 64}}, {chaotic: {memory: 0.3}}]`
and dull stops. `recalibrate.py` → `recalibrate.txt`: the chaotic
stop of experiment 2026-12-26_chaotic-stop against the new verdicts. With the stop's defaults
(bin 4, 3 bins, corr 0.15, memory 0.05): 842 kept runs stopped (0.11 %), none tagged, 46 % of
chaotic runs missed; time with the stop over lookahead alone 0.93 (2n) … 0.67 (5s). A memory of
0.1 would halve the misses and the time at 5 states (0.49) but stop three tagged runs the new
tests keep (corpus1-5s 9092, 24165, 153059: population dance, crystallization). The user accepted
that (they stay viewable and taggable: a dropped tagged run shows up in `runs_marked` as an
unscanned trajectory), so corpus1 uses `dull_stops: [vanished, {chaotic: {memory: 0.1}}]`:
2040 kept runs stopped (0.27 %), 21 % of chaotic runs missed, time 0.90 (2n) … 0.49 (5s).
New verdict shares (kept / chaotic / vanished): 2s 0.44 / 0.28 / 0.28, 5s 0.03 / 0.91 / 0.06.
