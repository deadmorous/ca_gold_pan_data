# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Record the positive verdicts of this experiment as marks (tags.csv), merged with your marks.

    python3 record_tags.py              # dry run: prints what it would add
    python3 record_tags.py --apply      # adds the tags with `ca_gold_pan mark`

Takes every `+tag` and period of verdicts.csv (review_lines.csv only says which lists they
came from). Marks replace an aspect's tags, so for each run and aspect the new tags are added
to your current mark of that aspect (the one without a step); runs and aspects with nothing
new are left alone. Negative verdicts are not recorded: marks have no place for them.

The command: $CA_GOLD_PAN_CMD (split like a shell would, e.g.
"/path/to/build/release/ca_gold_pan/python/ca_gold_pan"); otherwise `ca_gold_pan`, run
through bash so that an exported shell function of that name works as well as a program
on PATH. Author: --author, else $CA_GOLD_PAN_AUTHOR, else the login name.

Experiment-specific: copy it into another experiment and adjust the constants.
"""
import argparse
import collections
import csv
import getpass
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAN = "corpus1-5s"
# Aspects of tags not (yet) in the glossary, e.g. {"balloon": "moving_structures"}.
NEW_TAG_ASPECTS: dict[str, str] = {}


def command() -> list[str]:
    cmd = os.environ.get("CA_GOLD_PAN_CMD")
    if cmd:
        return shlex.split(cmd)
    return ["bash", "-c", 'ca_gold_pan "$@"', "ca_gold_pan"]


def run_cmd(args: list[str]) -> str:
    r = subprocess.run(command() + args, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"ca_gold_pan {shlex.join(args)} failed:\n{r.stderr.strip()}")
    return r.stdout


def sql(query: str) -> list[list]:
    return json.loads(run_cmd(["sql", "--json", "--page-size", "0", query]))["rows"]


def wanted() -> dict[int, list[str]]:
    """Positive tags per run index; periods as their numbers."""
    out = {}
    with open(HERE / "verdicts.csv", newline="") as f:
        for row in csv.DictReader(f):
            idx = int(row["run"].split(":")[1])
            tags = [v[1:] for v in row["verdicts"].split() if v.startswith("+")]
            tags += row["periods"].split()
            if tags:
                out[idx] = tags
    return out


def sources() -> dict[tuple[int, str], list[str]]:
    """The lists each (run, tag) came from."""
    out = collections.defaultdict(list)
    with open(HERE / "review_lines.csv", newline="") as f:
        for row in csv.DictReader(f):
            idx = int(row["run"].split(":")[1])
            tags = row["tags"].split() + row["periods"].split()
            if row["verdict"] == "+":
                tags.append(row["list_tag"])
            for t in tags:
                if row["list"] not in out[idx, t]:
                    out[idx, t].append(row["list"])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--apply", action="store_true", help="add the tags (default: dry run)")
    ap.add_argument("--author", default=os.environ.get("CA_GOLD_PAN_AUTHOR") or getpass.getuser())
    args = ap.parse_args()
    author = args.author.replace("'", "''")

    want = wanted()
    src = sources()
    aspect_of = {tag: aspect for tag, aspect in sql("SELECT tag, aspect FROM glossary")}
    aspect_of.update(NEW_TAG_ASPECTS)
    missing = sorted({t for ts in want.values() for t in ts
                      if t not in aspect_of and not t.isdigit()})
    if missing:
        sys.exit(f"tags with no aspect (add them to the glossary or NEW_TAG_ASPECTS): {missing}")

    indices = ", ".join(str(i) for i in sorted(want))
    current: dict[tuple[int, str], list[str]] = {}
    for idx, aspect, tags in sql(
            f"SELECT DISTINCT r.run_index, m.aspect, m.tags FROM runs r "
            f"JOIN marks m ON m.target = r.trajectory "
            f"WHERE r.scan = '{SCAN}' AND r.run_index IN ({indices}) "
            f"AND m.author = '{author}' AND m.step IS NULL"):
        current[idx, aspect] = list(tags)

    plan = []  # (run index, {aspect: (current tags, new tags)})
    for idx in sorted(want):
        by_aspect = collections.defaultdict(list)
        for t in want[idx]:
            by_aspect["periods" if t.isdigit() else aspect_of[t]].append(t)
        changes = {}
        for aspect, tags in sorted(by_aspect.items()):
            have = current.get((idx, aspect), [])
            new = [t for t in dict.fromkeys(tags) if t not in have]
            if new:
                changes[aspect] = (have, new)
        if changes:
            plan.append((idx, changes))

    n_tags = sum(len(new) for _, ch in plan for _, new in ch.values())
    for idx, changes in plan:
        print(f"{SCAN}:{idx}")
        for aspect, (have, new) in changes.items():
            kept = f"{','.join(have)} " if have else ""
            added = ", ".join(f"+{t} ({'; '.join(src.get((idx, t), ['free text']))})"
                              for t in new)
            print(f"  {aspect}: {kept}{added}")
    print(f"{n_tags} tags to add to {len(plan)} runs as author {args.author!r}"
          f"{'' if args.apply else ' (dry run; --apply to add them)'}", file=sys.stderr)
    if not args.apply:
        return

    for k, (idx, changes) in enumerate(plan, 1):
        marks = [f"{aspect}={','.join(have + new)}" for aspect, (have, new) in changes.items()]
        run_cmd(["mark", f"{SCAN}:{idx}", *marks, "--author", args.author])
        print(f"\r{k}/{len(plan)}", end="", file=sys.stderr)
    print(f"\nadded {n_tags} tags to {len(plan)} runs", file=sys.stderr)


if __name__ == "__main__":
    main()
