# Islands as initial states in scans: the example rules and the rules of stages-5s (2026-12-31)

Question (vibe 000014, milestones A2, A3 and A4, in graph_computation): with islands in place
of random fills, which rules keep runs, and do the behaviours seen before show up? Compared
with the example rules' tags and with the stages-5s experiment (`2026-12-28_stages-5s`). The
scans were run four times: as A2 left them; after A3, with similar runs reduced to
representatives and a stricter `movers` profile; with the revised reduction; and after A4,
with spaceships that leave debris detected. All versions are reported, the latest first.

## Terms

- **Island**: a small pattern on a uniform background (definitions in graph_computation,
  `ca_gold_pan/doc/init-islands.md`). Islands are enumerated simplest first; an island's
  **ordinal** is its position in that order, its **code** reads e.g. `B1:3x2:002/121`
  (background 1, a 3 × 2 box, rows of offsets from the background).
- **Pre-run**: an exact run of an island for 64 steps on a field large enough for nothing to
  wrap around, ending in one **outcome**: vanished, periodic, spaceship, bounded aperiodic
  (`bounded`), growth in at most two directions (`line`), growth in all directions with a
  still interior (`still`, fractal fills) or an active one (`active`), or merged (it reached
  a frame of an earlier island). Chaotic growth is stopped at step 24 (the early stop).
- **Spaceship with debris** (A4; outcome `spaceship_debris`; definitions in
  `init-islands.md`, "Spaceships with debris"): an island whose last pre-run frame (at step
  64, else at step 256) splits into parts that stay apart forever on the infinite plane, each
  part periodic alone and at least one a spaceship; the other parts are the **debris**
  (`island_debris`: its cells). Before A4 such islands ended as bounded or line growth.
- **Ship code**: a ship as an island code, in the phase of its cycle with the smallest box,
  in canonical form, so the same ship has the same code whichever island it came from
  (rotated and mirrored copies included). Runs list their island's ships in `island_ships`;
  the per-rule table lists the distinct ships of all of a rule's islands, kept or not, in
  `stage1_island_ships`.
- **Profiles** decide which islands get full runs: `movers` keeps spaceships, bounded,
  line growth and active growth slower than `max_speed` cells per side and step (1 is the
  light speed; 0.75 in the first version, 0.3 in the rerun); `fillers` keeps still-interior
  growth. Both scans use both profiles: an island is kept if either keeps it.
- **Run made**: the full run of a kept island. **Kept / dropped**: as in the other notes, a
  run made is dropped (to `dull/`) when a drop test (`vanished`, `chaotic`) calls it dull.
- **Similar runs** (rerun only; definitions in graph_computation, `ca_gold_pan/doc/metrics.md`,
  "Similar runs"): among a rule's runs that the drop tests keep, in island order (simplest
  first), a run whose metrics lie within distance δ = 0.04 of an earlier kept run (its
  **representative**) is dropped as `similar`; the representative counts it in
  `similar_runs`. At most 20 similar runs per representative are stored in `dull/`, the rest
  only counted. In the rerun, **kept** runs are the representatives. Runs of spaceship
  islands are similar only to runs of spaceship islands: of the same period and speed in the
  revised A3 reduction, with the same ship codes since A4.
- **Classes** 1–5 of a rule: from its six 256 × 256 runs in stages-5s (stage 2) or
  stages-5s-all (rules 0..2999), as defined in `2026-12-28_stages-5s/README.md` (1 active
  with ≥ 5 % aperiodic cells, 2 no global cycle but cells periodic, 3 late cycle, 4 early
  cycle, 5 every run dropped).

## Scans

Both descriptions are in graph_computation, `ca_gold_pan/scans/examples/`.

- **`islands-examples`**: the 57 example rules (`examples/cell_aut/rules`), islands with
  budget 1000 (the complete boxes within it: 860 islands at 2 states, 825 at 3, 624 at 4,
  845 at 5), 128 × 128, 1000 steps, no drop tests.
- **`islands-5s`**: the 30 000 rules of stages-5s (corpus1-5s), islands with budget 1000
  (845 islands: the boxes up to 2x2), 64 × 64, 1000 steps, the drop tests and dull stops of
  stages-5s.

| version | code | `max_speed` | `vanished` drop test | similar | time (32 threads) |
|---|---|---|---|---|---|
| first (A2) | `d3f48ea` | 0.75 | period 64, 64 cells | no | examples 35 s, 5s 14 min 15 s |
| rerun (A3) | `add115f` | 0.3 | period 63, 64 cells | δ 0.04 | examples 32 s, 5s 9 min 15 s |
| revised (A3) | `146b013` | 0.3 | period 63, 64 cells | δ 0.1, revised | examples 32 s, 5s 9 min 13 s |
| ships with debris (A4) | `659d0c0` | 0.3 | period 63, 64 cells | δ 0.1, ship codes | examples 33 s, 5s 8 min 56 s |

(stages-5s: 3 min 45 s for its 9 random and seeded runs per rule and its stage 2.) The
`vanished` period 63 keeps lone spaceships moving one cell per step on the 64 × 64 torus
(global period 64), which period 64 dropped.

## Files

- `results.sql`: the queries, each after a `.print` title line; they use the class view of
  `2026-12-28_stages-5s/classes.sql`.
- `check.py` → `results.txt`: runs them on the catalog (the A4 version).
- `results-a3.txt`: the same queries (without those on ships with debris) on the revised A3
  version; `results-a2.txt`: without those on similar runs, on the first version.

```bash
PYTHONPATH=ca_gold_pan/python:build/release/ca_gold_pan/python/module \
    .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-31_islands/check.py \
    > ../ca_gold_pan_data/experiments/2026-12-31_islands/results.txt
```

## Results with spaceships with debris (A4)

The pre-run now splits the last frame of islands ending as bounded or line growth into
parts (graph_computation, `ca_gold_pan/doc/init-islands.md`, "Spaceships with debris"), and
ships are recorded as codes. The runs made are the same islands as before (the profiles keep
`spaceship_debris` like spaceships).

| scan | runs made | kept (representatives) | similar | `spaceship_debris` runs made (kept) | distinct ships | found only with debris (with a kept run) |
|---|---|---|---|---|---|---|
| islands-examples | 6733 | 285 (280) | 6448 | 16 (13) | 17 in 12 rules | 5 in 4 rules (5) |
| islands-5s | 101 872 | 1962 (1956) | 42 583 | 101 (9) | 217 in 178 rules | 29 in 23 rules (4) |

(in parentheses in the kept column: the revised A3 version. Distinct ships: per rule, from
`stage1_island_ships`; "found only with debris": no plain spaceship island of the rule has
the ship.)

- **The runs viewed**: islands-examples:39823 (the fat worm with 2 still pixels) and 39915
  (the period-21 ship with 2 dominoes) are `spaceship_debris` representatives. 39823 is not
  similar to 39763, a fat worm alone of the same period and speed: they are different worms
  (28 × 10 and 37 × 10 in the smallest phase), so their ship codes differ. 40139 gives the
  same ship as 39915 with other debris (2 cells against 4) and is a representative of its
  own (their metrics differ by more than δ).
- **Kinds by ship codes**: no plain spaceship run is similar to another any more (188
  representatives in islands-5s, 12 in islands-examples; the revised A3 version had 184 and
  11). Two debris runs of islands-examples are similar to runs with the same glider (17013
  and 16895 to 16457 in morelife, 25319 to 25247 in life3). A glider of war3 and its copy
  with states 0 and 2 swapped are two ships: the rule is symmetric under that swap, but ship
  codes do not depend on the rule.
- **Correction of the A3 note below**: its 4 similar spaceship runs of islands-5s were not
  rotated or mirrored copies but different ships of period 2 and the same speed (boxes 3 × 3
  against 4 × 4, 2 × 2 against 3 × 2, 4 × 4 against 5 × 5).
- **Most debris runs of islands-5s are dropped**: of 101, 77 as `vanished` and 13 as
  `chaotic`; 9 are representatives, 2 similar. Claude's check on 5 dropped runs (53229,
  482299, 1086096, 1096844, 1280896): on the 64 × 64 torus the island settles to a uniform
  field (at steps 35 and 167) or turns chaotic, while its ship alone orbits forever (period 64
  or 128). So the ship crashes into its debris after wrapping around, as in 39915; the
  `chaotic` ones have a median of 0 debris cells (two ships, which meet on the torus). On
  128 × 128 with no drop tests (islands-examples) all debris runs are kept.
- **So 25 of the 29 ships found only with debris in islands-5s have no kept run**; they are
  in the per-rule lists and in the dull rows. The web UI preset `ships` lists every ship of
  the scans, one row per rule and ship, with its box, period, speed, the runs with it and how
  they ended; the ship's code opens it alone in the playground, where it does not crash.
- By the fastest ship (islands-5s, all 101 debris runs): period 2 moving 2 cells (c) 32
  runs, period 8 moving 8 cells 18, period 1 moving 1 cell 10; the largest periods 16, 24
  and 30.

## Results of the revised reduction (A3 revision)

After viewing the rerun below, the definition of similar runs was revised (graph_computation,
`ca_gold_pan/doc/metrics.md`, "Similar runs"; experiment `2026-12-31_similar-runs`, "Revision"):
global cycles are not compared, the `shift_match` series (movement) is a feature group, runs of
spaceship islands are similar only to spaceships of the same period and speed, and δ = 0.1.
The runs made are the same as in the rerun (same islands, drop tests and dull stops).

| scan | runs made | kept (representatives) | similar | rules with kept runs |
|---|---|---|---|---|
| islands-examples | 6733 | 280 (659) | 6453 | 45 |
| islands-5s | 101 872 | 1956 (5749) | 42 589 | 807 |

(in parentheses: the rerun with δ 0.04; the estimate before the scans was 278 and 1950.)

- By pre-run outcome (islands-5s, representatives for similar runs): fillers 818 for 30 540,
  active growth 490 for 9097, line growth 331 for 1687, spaceships 184 for 4, bounded 133 for
  1261. 716 representatives have no similar run; 117 have 100 or more (at most 532).
- **Spaceships**: every spaceship island with a different period or speed keeps its own
  representative: 184 in islands-5s (the 4 similar ones are of period 2 and the same speed as
  their representative; corrected in the A4 results above: different ships, not rotated or
  mirrored copies), and the same 11 as before in
  islands-examples, one per rule (Life, morelife, amoeba, frog, garden3, hv_gliders, life3,
  plesen2, war3, all_way_transfer, fat_worms).
- **Not protected: ships seen only in the full run.** The rule reads the pre-run's outcome.
  The period-21 fat_worms ship (islands-examples:39915, pre-run `grows_line` because of its
  debris) is now similar to islands-examples:39579 (`B3:2x1:22`, a fill in the pre-run): the
  ship is destroyed after one orbit, and both runs end in the same moving texture
  (`shift_match` 0.93, activity 0.019); the ship shows in the first 3 of 16 time bins only.
  The fat worm with debris (39823) stays a representative. Detecting ships with debris in the
  pre-run (an open point below) would protect such runs.
- Per example rule (islands kept → representatives): fractal_filler-1 429 → 1, fractal_filler-2
  530 → 18, weaver-1 732 → 6, serpinsky-1 429 → 4, serpinsky-2 143 → 12, labirnt2 246 → 1,
  garden3 160 → 13, fat_worms 113 → 24, all_way_transfer 138 → 21, life 7 → 6.
- Class-1 rules of stages-5s: the same 8 of 20 keep island runs, now with 37 representatives
  (102 in the rerun).

## Results of the rerun (A3, δ 0.04)

Numbers of this version were in `results.txt` before the revision; the table of the revised
version above gives them in parentheses.

### Runs and representatives

| scan | runs made | kept (representatives) | similar | vanished | chaotic | rules with kept runs |
|---|---|---|---|---|---|---|
| islands-examples | 6733 (7142) | 659 | 6074 | – | – | 45 (48) |
| islands-5s | 101 872 (508 656) | 5749 (67 179) | 38 796 | 9442 | 47 885 | 807 (971) |

(cells: runs, or rules; in parentheses the first version, where kept meant kept by the drop
tests.)

- **`max_speed` 0.3** cuts the runs made in islands-5s by 80 %, mostly active growth at
  0.3–0.75 that the drop test `chaotic` dropped (427 187 such runs in the first version).
  Rules with kept runs fall from 971 to 807; class-1 rules of stages-5s with kept island runs
  from 9 to 8 of 20. The class-1 rule lost is rule 23910
  (`5s:3230433312-02-3-04---232-3-1400432401`): its only kept island, `B4:2x2:33/34`, grows
  with an active interior at speed 0.713 (checked by pre-running its 845 islands with both
  `max_speed` values); it kept 1 run in the first version, and no island passes 0.3. In islands-examples, three rules lose all their runs: fractal_filler-4
  (47 runs), dynamic_partition (6) and crystallization-3 (5), whose kept islands all grew
  at 0.3–0.75.
- **Similar runs** remove 87 % of the runs the drop tests keep in islands-5s (38 796 of
  44 545) and 90 % in islands-examples (6074 of 6733). By pre-run outcome (islands-5s):
  fillers 2868 representatives for 28 506 similar runs; active growth 1515 for 7131; line
  growth 729 for 2074; bounded 451 for 1083; spaceships 186 for 2. Almost half the representatives
  (2744 of 5749) have no similar run; 62 have 100 or more (at most 319).
- Per example rule (islands kept → representatives): fractal_filler-1 429 → 3,
  fractal_filler-2 530 → 30, weaver-1 732 → 13, serpinsky-1 429 → 38, serpinsky-2 143 → 86,
  labirnt2 246 → 6, shuttles 252 → 6, flies 72 → 2, garden3 160 → 31, fat_worms 113 → 42,
  life 7 → 7.
- **Spaceships**: all 188 spaceship islands of islands-5s now have kept runs (186
  representatives, 2 similar to another ship of their rule), in 165 rules: the 116
  light-speed ships that `vanished` with period 64 dropped are kept with period 63.
  (The revised `results.txt` lists one per rule for viewing.)

### Viewing notes on islands-examples (the user's, with Claude's checks)

The user viewed all of islands-examples (not yet islands-5s):

- **Many long islands** (e.g. `B2:5x1:11111`, islands-examples:23501). The enumeration takes
  boxes in order of area, so a budget of 1000 includes every line up to the area of the last
  box: at 2 states 288 of the 860 islands lie in 5x1 to 9x1 boxes (3x3: 132), at 3 states 189
  of 825 in 5x1 (3x2: 486), at 4 states 312 of 624 in 4x1, at 5 states 250 of 845 in 3x1
  (box counts in `doc/init-islands.md`). A box limit (`box`) only cuts the order, so it
  can't skip lines while keeping squares.
- **Runs that look alike remain** (crystallization-1, garden3 and others). Claude's check
  found two causes:
  - Different global cycles are never similar: crystallization-1's 2 representatives differ
    only by `cycle_period` 1 vs 2, labirnt2's 6 by periods 1, 2, 3, 4, 6, 12. A still
    pattern with one more blinker stays apart.
  - Time series also measure how fast an island spreads: garden3's representatives have a
    median distance of 0.051 to their nearest one (just above δ = 0.04), and the group that
    decides is mostly a series (extent 12 of 31, state entropy 7, context entropy 6). Runs
    that end alike but get there at different speeds stay apart.
- **porous-media**: many still partitioning runs, balloons among them, and a few fractal
  fillers.
- **A spaceship not detected** (islands-examples:39823, fat_worms, `B3:2x2:11/22`): the island
  sends off the fat worm (190 cells, period 6, shift 6: light speed) and leaves two still
  pixels behind. The pre-run compares whole patterns, so the box grows in one direction:
  outcome `grows_line` (speed 0.34).
- **A new spaceship** (islands-examples:39915, fat_worms, `B3:4x1:1022`, also in other runs):
  period 21, shift 21 (light speed, along a row), unlike the known fat worm (period 6); it
  leaves two still dominoes behind (outcome `grows_line`). On the 128 × 128 torus it comes
  back after one orbit, hits its debris and is destroyed. Checked by stepping on a 512 × 512
  field (`step_field`): the part past the debris repeats with period 21, shifted by 21.

## Results of the first version (A2)

Numbers in `results-a2.txt`; kept means kept by the drop tests (no reduction of similar runs).

### islands-5s: what the pre-runs do

Of the 25.35 million islands (30 000 rules × 845), the pre-run ends 83 % as active growth
(at or above the speed 0.75, or stopped early), 14 % merged, 1.4 % vanished, 1.0 % periodic;
508 656 islands (2 %) are kept, in 5343 rules. 24 657 rules keep no island.

Runs made, by pre-run outcome (cells: runs; NULL: kept by the drop tests):

| pre-run outcome | kept | chaotic | vanished |
|---|---|---|---|
| active growth below 0.75 | 31 873 | 427 187 | 1 555 |
| still interior (fillers) | 31 429 | 507 | 6 090 |
| line growth | 1 994 | 1 735 | 906 |
| bounded aperiodic | 1 811 | 1 463 | 1 918 |
| spaceship | 72 | 0 | 116 |

- **Active growth below 0.75** is 91 % of the runs made, and 93 % of those end chaotic. The
  kept share falls with the pre-run's growth speed: 41 % below 0.1, 23 % at 0.1–0.2, 12 % at
  0.2–0.3, 10 % at 0.3–0.4, about 5 % from 0.4 on.
- **Fillers** (still interior) are mostly kept (83 %); 16 % end as `vanished` (the fill
  covers the torus and stops).
- **Spaceships**: 188 islands in 165 rules. Every spaceship moving one cell per step with a
  period dividing 64 (periods 1, 2, 4, 8: 116 islands) is dropped as `vanished`: alone on the
  64 × 64 torus it is back at its start, in the same phase, after 64 steps, and in these scans
  `vanished` drops cycles of period ≤ 64 with at most 64 cells off the dominant state. The 72
  others (slower ones, periods 2–74, and light-speed ones of periods 3, 6, 7, 12) have global
  periods above 64, which the cycle metric (periods up to 64) does not see, so they are kept.
  `results-a2.txt` lists one kept spaceship run per rule (66 rules) for viewing.

### islands-5s against stages-5s

Rules with kept runs: 1592 in stage 1 of stages-5s (random and seeded recipes), 971 in
islands-5s; 645 in both. So islands add 326 rules with kept runs and miss 947.

| stages-5s | rules | island runs made | island runs kept |
|---|---|---|---|
| entered stage 2 | 84 | 49 | 40 |
| class 1 (stages-5s) | 20 | 10 | 9 |
| class 2 | 33 | 19 | 17 |
| class 3 | 13 | 9 | 9 |
| class 4 | 18 | 11 | 5 |
| class 1 (stages-5s-all, rules 0..2999) | 64 | 25 | 25 |
| class 5, all 256 × 256 runs dropped (stages-5s-all) | 2875 | 458 | 45 |

(cells: rules; "island runs made / kept": rules with at least one.)

- Half of the class-1 rules (10 of 20) keep no island at all: every island grows faster
  than 0.75 or is stopped early as chaotic. The 9 with kept island runs have 1–112 of them,
  mostly from active growth.
- Of the 64 class-1 rules of the sample, 25 keep island runs; of the 2875 rules whose
  256 × 256 runs were all dropped, 45 do.

### islands-examples: the tagged behaviours

Per rule, `results-a2.txt` gives the islands kept and their outcomes; no drop tests, so every
kept island has a run (7142 runs, 48 of the 57 rules).

- **Gliders**: a spaceship among the kept islands in Life and morelife (the glider,
  `B0:3x3:001/100/111`), amoeba, frog, garden3, life3, plesen2, war3 (period 4, diagonal),
  hv_gliders (period 6, orthogonal), all_way_transfer (period 1, diagonal) and fat_worms
  (period 6, shift 6: light speed); `results-a2.txt` names an example run of each.
- **No island kept** in chaotic_squares, fractal_filler-5, fractal_fireworks-2,
  partition_and_shooting, war2 (every island grows chaotically), cavities, lifelife, noop_4,
  smooth_4 (every island vanishes, repeats or merges).
- **Fillers**: the fractal fillers, weavers, Sierpinski rules, labyrinths 2 and 3, porous
  media, shuttles and the t*_4 rules keep tens to hundreds of still-interior islands each
  (up to 732 in weaver-1).
- Whether the runs look like the tags (worms, fractal fills, gliders in motion) is for
  viewing in the web UI.

## Conclusion (Claude's assessment)

- Islands find what they were designed for: exact spaceships (all 188 kept in 165 random
  5-state rules after the change of `vanished`, and the known gliders of 11 example rules) and
  fractal fills, with exact labels (period, shift, growth speed) that random fills do not give.
- They are not a replacement for random fills: they miss most rules with kept stage-1 runs
  (1118 of the 1592 rules with kept stage-1 runs keep no island run in the rerun), and over half of the class-1 rules. Both should stay, as stages.
- `max_speed` 0.3 and similar runs make the island stage cheaper (9 min against 14) and far
  easier to view: 1956 representatives with the revised reduction (5749 with δ 0.04) instead
  of 67 179 kept runs, with fractal fillers reduced most, and every distinct spaceship kept. The price: 164 rules with kept runs fewer, among them one class-1 rule
  (23910, whose only kept island grew at 0.713) and three example rules (fractal_filler-4, dynamic_partition, crystallization-3).
- Open points from viewing:
  - (Resolved by A4) **Spaceships with debris** were classified as line growth, so the
    spaceship rule of similar runs didn't protect them (islands-examples:39915 became similar
    to a fill). They are now `spaceship_debris`, and their ships are recorded as codes.
  - **Ships that crash on the torus** (A4): most debris runs of islands-5s are dropped
    because the ship hits its debris (or another ship) after wrapping around; 25 ships have
    no kept run. The `ships` preset shows them; runs of the clean ships, or an objects table
    (vibe 000014, A5), would make them first-class.
  - (Resolved by the revision) **Different cycles never similar** kept apart runs that
    differ by a blinker: cycles are no longer compared.
  - (Mostly resolved by δ 0.1) **Speed of spreading** kept apart fillers that end alike.
  - **Long islands** take a large share of every budget; an order by the longer side first,
    or a box limit by shape, would spend the budget on squarer islands.
