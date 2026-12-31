"""Pre-runs of the first 1000 islands of example rules with tagged gliders, fractal fillers
and worms (vibe 000014, milestone A1, in graph_computation); prints the numbers of README.md
(`results.txt`).

    PYTHONPATH=ca_gold_pan/python:build/release/ca_gold_pan/python/module \
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-30_init-islands/check.py \
        > ../ca_gold_pan_data/experiments/2026-12-30_init-islands/results.txt
"""
import math

from ca_gold_pan import init_islands as ii

BUDGET = 1000

# Rules with runs tagged in labels/tags.csv (the tags in the comment), and three rule files
# of graph_computation's examples/cell_aut/rules (hv_gliders, flies, fat_worms).
GROUPS = {
    "gliders (moving_structures: glider, hv-glider, spaceship, ...)": [
        ("5s:123413111--011141-2-0130441231-124220", "hv-glider, train-runner, bubble"),
        ("5s:1-230214-332-2-322-2113243214--410032", "hv-glider"),
        ("3n:00-100-20-0000000", "frog, glider"),
        ("5s:14340111020003--212324443333331414201", "hv-glider, bubble"),
        ("4n:000000001033300300320332-", "glider, hv-glider, rake, worm"),
        ("5s:23022-2224-44-42324341-2-33-24-44-10-", "diagonal-spaceship, bubble"),
        ("5s:04444-111-0111-4300110030240043414033", "hv-glider, bubble"),
        ("5s:0310111-11004-0034-0004434230402141-3", "glider-diversity"),
        ("3n:111110-012-211111", "spaceship"),
        ("3n:00012121112220222", "hv_gliders.rul"),
        ("3n:00111112111100000", "flies.rul"),
    ],
    "fractal fillers (texture: fractal; dynamics: fractal-fill)": [
        ("2n:---1--00-", "fractal, sierpinski, fractal-fill"),
        ("2n:--11--00-", "fractal, sierpinski, fractal-fill"),
        ("2n:----10001", "fractal, sierpinski, fractal-fill"),
        ("2n:-----1-0-", "fractal, sierpinski, fractal-fill"),
        ("5n:1-11-22221-0-004-1-4-13033014-41-", "fractal, fractal-fill"),
        ("4n:032-------0000332-------3", "fractal, fractal-fill"),
        ("5s:01---00404123430014-2242344011032-213", "fractal, fractal-fill"),
        ("5s:13--312-2-134-2---030-014323202410232", "fractal, fractal-fill"),
        ("3n:02220000---222200", "fractal, sponge"),
        ("3n:02200000---222220", "fractal, sponge"),
    ],
    "worms (moving_structures: worm)": [
        ("4n:000000001033300300310----", "worm; also fat_worms.rul"),
        ("5s:13142001024244013---23-12-0-2204-10-3", "worm"),
        ("5s:1021-42-02-4-43243-2--220223-321-2412", "worm"),
    ],
}

SHORT = {"vanished": "van", "periodic": "per", "spaceship": "ship", "bounded_aperiodic": "bnd",
         "grows_line": "line", "grows_still_interior": "still",
         "grows_active_interior": "act", "merged": "mrg"}


def ship_kinds(rows):
    kinds = set()
    for r in rows:
        if r["outcome"] == "spaceship":
            a, b = sorted((abs(r["dx"]), abs(r["dy"])), reverse=True)
            kinds.add(f"p{r['period']}({a},{b})")
    return sorted(kinds)


def main():
    print(f"First {BUDGET} islands per rule; T=64 t0=10 G=8 d=4 still_share=0.05 "
          f"merge_cells=1024; movers max_speed 0.75.")
    print("Outcome counts: van vanished, per periodic, ship spaceship, bnd bounded aperiodic, "
          "line grows in <= 2 directions,\nstill / act grows in all directions with a still / "
          "active interior, mrg merged.\n")
    speeds = {g: [] for g in GROUPS}
    changes = {g: [] for g in GROUPS}
    for group, rules in GROUPS.items():
        print(f"== {group}")
        for rule, tags in rules:
            # early_step=0: the pre-run as in A1 (the early stop came with A2).
            movers = ii.pre_run(rule, BUDGET, params=ii.PreRunParams(early_step=0))
            fillers = ii.pre_run(rule, BUDGET,
                                 params=ii.PreRunParams(profiles=("fillers",), early_step=0))
            rows = movers.rows()
            counts = " ".join(f"{SHORT[o]}={n}" for o, n in movers.counts.items() if n)
            print(f"{rule}  [{tags}]")
            print(f"    {movers.seconds:.2f} s, boxes complete up to "
                  f"{movers.last_complete_box[0]}x{movers.last_complete_box[1]}: {counts}")
            print(f"    kept: movers {sum(movers.columns['kept'])}, "
                  f"fillers {sum(fillers.columns['kept'])}; spaceships {ship_kinds(rows)}")
            for r in rows:
                if r["outcome"] == "grows_active_interior":
                    speeds[group].append(r["growth_speed"])
                if not math.isnan(r["interior_change"]):
                    changes[group].append(r["interior_change"])
        print()

    edges = [0, 0.25, 0.5, 0.75, 0.9, 1.0001]
    print("== growth_speed of grows_active_interior islands (count per interval)")
    print("    " + " ".join(f"[{a:.2f},{min(b, 1):.2f}{')' if b < 1 else ']'}" for a, b in
                            zip(edges, edges[1:])))
    for group, s in speeds.items():
        print(f"    {[sum(a <= x < b for x in s) for a, b in zip(edges, edges[1:])]}  "
              f"{group.split(' (')[0]}")
    edges = [0, 0.02, 0.05, 0.1, 0.2, 1.0001]
    print("\n== interior_change of islands growing in all directions (count per interval)")
    print("    " + " ".join(f"[{a:.2f},{min(b, 1):.2f}{')' if b < 1 else ']'}" for a, b in
                            zip(edges, edges[1:])))
    for group, c in changes.items():
        print(f"    {[sum(a <= x < b for x in c) for a, b in zip(edges, edges[1:])]}  "
              f"{group.split(' (')[0]}")


if __name__ == "__main__":
    main()
