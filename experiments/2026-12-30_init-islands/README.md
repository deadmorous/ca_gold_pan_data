# Pre-runs of islands on example rules with gliders, fractal fillers and worms (2026-12-30)

Question (vibe 000014, milestone A1, in graph_computation): when the first islands of a
rule are pre-run (`ca_gold_pan islands`), do the behaviours tagged in the rule's runs show
up among the islands a profile keeps? And which defaults should the profiles have?

Terms (defined in graph_computation's `ca_gold_pan/doc/init-islands.md`):

- An **island** is a small pattern on a uniform background. Islands are enumerated simplest
  first: smaller boxes first, one per class of the 8 symmetries of the square.
- The **pre-run** runs an island exactly for T = 64 steps and gives it an **outcome**:
  - vanished;
  - periodic (still life or oscillator);
  - spaceship (a repeat shifted, with period p and shift (dx, dy));
  - bounded aperiodic;
  - line growth (the box grows in width or in height, not both);
  - growth in all directions with a **still interior** or an **active interior**;
  - merged (reached a frame of an earlier island, so it adds nothing).
- **growth_speed**: the box's growth per side and step from step 10 to 64, where 1 is the
  light speed. **interior_change**: the share of the interior's cells (at least 4 cells
  from the box edge) that changed over the last period of the background.
- The profile **movers** keeps spaceships, bounded aperiodic islands and line growth, plus
  growth with an active interior slower than `max_speed`. The profile **fillers** keeps
  growth with a still interior (at most `still_share` of the interior changed).

## Rules and runs

- **Rules:** 24 rules, from the runs tagged in `labels/tags.csv`. A rule is in the list if
  it has runs tagged with gliders, spaceships or worms (aspect `moving_structures`), or with
  fractal textures or fractal fill.
- **Rule files:** three rules come from graph_computation's `examples/cell_aut/rules`:
  hv_gliders, flies, and fat_worms. fat_worms has the same code as a tagged worm rule.
- **Islands:** the first 1000 islands of each rule's state count. This covers boxes up to
  2×2 at 5 states, 3×2 at 3 states, 4×1 at 4 states and 5×2 at 2 states. Both profiles were
  run.
- `check.py` → `results.txt`:

      PYTHONPATH=ca_gold_pan/python:build/release/ca_gold_pan/python/module \
          .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-30_init-islands/check.py \
          > ../ca_gold_pan_data/experiments/2026-12-30_init-islands/results.txt

  Run it from graph_computation, at the commit of milestone A1.
- **Time:** 0.01–1.06 s per rule for 1000 islands, on one thread. Most of it goes to islands
  that grow at the light speed.

## Results

**Gliders.** Spaceships appear among the kept islands of 7 of the 11 glider rules:
- the class-1 rule 5s:123413111…: p1 (1, 0) and p8 (8, 0);
- 5s:1-230214…: p2 (1, 0);
- 3n:00-100-20…: p4 (1, 1);
- 4n:…320332-: p1 (1, 1);
- 5s:23022…: p8 (1, 1);
- 5s:0310111…: p1 (1, 1) and p2 (2, 2);
- hv_gliders: p6 (1, 0).

Here pN (a, b) means period N, shift a and b cells per period. A p1 (1, 0) spaceship moves
at the light speed.

There are none in four rules:
- 5s:14340111…, 5s:04444…, 3n:111110-012-211111: almost every island that doesn't vanish
  or merge grows in all directions with an active interior, at speed 1. If these rules'
  gliders come from islands at all, they come out of chaotic growth or need bigger islands.
  The pre-run can't tell them apart from noise, and movers drops them.
- flies: 83 islands grow with a still interior, one is a line grower.

**Fractal fillers.** The first version required a completely still interior and found no
fillers, for example in the Sierpinski rules 2n:--11--00-. Fractal fills keep changing a few
interior cells as their holes fill. Measured interior_change on growth in all directions,
islands per interval:

| rules | [0, 0.02) | [0.02, 0.05) | [0.05, 0.1) | [0.1, 0.2) | [0.2, 1] |
|---|---|---|---|---|---|
| fractal fillers (10 rules) | 1566 | 756 | 441 | 100 | 2891 |
| glider rules (11) | 233 | 276 | 290 | 1583 | 2033 |
| worm rules (3) | 165 | 33 | 91 | 426 | 574 |

So the interior counts as still when at most `still_share` = 0.05 of it changed. With that:
- `fillers` keeps 16–518 islands in 7 of the 10 fractal rules, and 4 in 3n:02200000…
- It keeps none in 5s:13--312… (every non-vanished, non-merged island grows chaotically at
  speed 1).
- It keeps none in 3n:02220000… (tagged sponge as well, like 3n:02200000…).
- Several glider rules also have filler islands: 4n:…320332- 204, hv_gliders 92, flies 83.

**Speed of growth with an active interior,** islands per interval:

| rules | [0, 0.25) | [0.25, 0.5) | [0.5, 0.75) | [0.75, 0.9) | [0.9, 1] |
|---|---|---|---|---|---|
| glider rules | 23 | 77 | 229 | 139 | 3493 |
| fractal fillers | 0 | 0 | 7 | 106 | 3349 |
| worm rules | 35 | 17 | 28 | 25 | 1019 |

Most growth with an active interior is at nearly the light speed. Life's methuselahs grow at
0.19–0.27. So `max_speed` is 0.75, not "just below 1" as first planned: below 0.75, movers
keeps 0–295 such islands per rule.

**Worms.** The worm rules keep 19–203 islands with movers (line growth, bounded aperiodic,
slow growth). Whether worms are among them needs viewing, which milestone A2 makes possible
(kept islands as runs, open in the UI).

**Merging** ends 3.8–65 % of the pre-runs (38–650 of 1000 islands) before step 64.

## Conclusion (Claude's assessment)

- The pre-run finds spaceships and fractal fillers directly, from small islands, in most of
  the rules where runs were tagged with them, at under a second per rule.
- Its blind spot is behaviour that comes out of chaotic growth. In 3 glider rules and 1
  fractal rule almost every island grows chaotically at the light speed, and the profiles
  drop those. For such rules the random fills of today's scans stay needed. Islands can be
  combined with them in staged scans (A2).
- Profiles keep many similar islands in some rules (up to 518 fillers, 303 movers). Reducing
  them by metrics is milestone A3.
