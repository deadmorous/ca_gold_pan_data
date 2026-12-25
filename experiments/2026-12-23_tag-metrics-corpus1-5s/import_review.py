# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Turn review.txt (the user's review of report.html) into CSV files of verdicts.

    python3 import_review.py          # writes review_lines.csv and verdicts.csv here

Reads the glossary from $CA_GOLD_PAN_DATA/labels/glossary.yaml (default: the data
directory holding this experiment) only to tell tag lists from free text. See README.md for the format and
for what each output column means.
"""
import collections
import csv
import html
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAN = "corpus1-5s"
DATA = Path(os.environ.get("CA_GOLD_PAN_DATA", HERE.parents[1]))

# Tag names in the review that differ from the glossary.
ALIASES = {"fractal-filler": "fractal-fill", "dumb-filler": "dumb-fill"}
# Tags agreed as new on 2026-12-24, not in the glossary yet.
NEW_TAGS = {"balloon", "fir", "metastable-islands"}
# Runs a list showed but the review did not name (a bare "..." line) get only the verdict of
# the line above on the list's tag: tags from a closing remark ("all die fast, underpopulated")
# don't hold for every run (92630 is in the porous-media list).
# Verdicts only in free text of a comment.
FREE_TEXT = {
    30909: ["+balloon"], 242499: ["+balloon"], 39768: ["+balloon"], 74619: ["+balloon"],
    15727: ["+worm"], 10561: ["+metastable-islands"],
}
# Verdicts the review left out, given later: (list, run index) -> (verdict, note).
CORRECTIONS = {
    ("fast-crystallization", 222723): ("-", "2026-12-24: fast-drain, not fast-crystallization"),
}


def glossary_tags() -> set[str]:
    text = (DATA / "labels" / "glossary.yaml").read_text()
    return {m.strip("'\"") for m in re.findall(r"^- tag: (\S+)", text, re.M)}


def html_lists() -> dict[str, list[int]]:
    """The run indices of each list of report.html, in order."""
    text = (HERE / "report.html").read_text()
    out = {}
    for m in re.finditer(r"<h2>([^<]*)</h2><ol>(.*?)</ol>", text, re.S):
        out[html.unescape(m.group(1))] = [int(r) for r in re.findall(r">(\d+)</a>", m.group(2))]
    return out


LINE = re.compile(r"^- (\d+) (\S+) ([\d.]+)(?: \(([^)]+)\))?\s*(.*)$")


def split_tags(text: str, known: set[str]) -> tuple[str, list[str], list[str]]:
    """(comment, tags, periods) from 'comment: tag tag 1 2'; the part after the last ':' is
    a tag list only if every word is a tag or a number."""
    if ":" not in text:
        return text.strip(), [], []
    head, tail = text.rsplit(":", 1)
    words = tail.split()
    words = [ALIASES.get(w, w) for w in words]
    if words and all(w in known or w.isdigit() for w in words):
        return head.strip(), [w for w in words if not w.isdigit()], \
            [w for w in words if w.isdigit()]
    return text.strip(), [], []


def parse(known: set[str]) -> list[dict]:
    lists = html_lists()
    rows: list[dict] = []
    section = None
    started = False
    pending: list[tuple[int, dict | None]] = []  # (position in section, row or None = gap)

    def close_section():
        if section is None:
            return
        shown = lists[section]
        listed = [r for r in pending if r[1] is not None]
        positions = [shown.index(r[1]["run_index"]) for r in listed]
        if positions != sorted(positions):
            sys.exit(f"{section}: listed runs out of the report's order")
        out = []
        last_pos = -1
        for k, (_, row) in enumerate(pending):
            if row is not None:
                last_pos = shown.index(row["run_index"])
                out.append(row)
                continue
            nxt = next((shown.index(r["run_index"]) for _, r in pending[k + 1:] if r), len(shown))
            prev = out[-1]
            for idx in shown[last_pos + 1:nxt]:
                out.append(dict(prev, run_index=idx, start="", score="", comment="",
                                tags=[], periods=[],
                                source="gap"))
            last_pos = nxt - 1
        rows.extend(out)

    for raw in (HERE / "review.txt").read_text().splitlines():
        line = raw.rstrip()
        if line.startswith("# Review of runs sieved"):
            started = True
            continue
        if not started:
            continue
        if line.startswith("## "):
            close_section()
            section = line[3:].strip()
            if section not in lists:
                sys.exit(f"unknown list {section!r}")
            pending = []
            continue
        if section is None:
            continue
        if line.strip() == "...":
            pending.append((len(pending), None))
            continue
        m = LINE.match(line)
        if not m:
            continue
        idx, start, score, paren, rest = m.groups()
        list_tag = paren if section == "best of wanted" else section
        verdict = ""
        if rest[:1] in "+-" and rest:
            verdict, rest = rest[0], rest[1:].strip()
        if rest == "..." and not verdict:
            prev = pending[-1][1]
            row = dict(prev, run_index=int(idx), start=start, score=score, list_tag=list_tag,
                       source="same as above")
        else:
            comment, tags, periods = split_tags(rest, known)
            row = dict(list=section, run_index=int(idx), start=start, score=score,
                       list_tag=list_tag, verdict=verdict, tags=tags, periods=periods,
                       comment=comment, source="listed")
            if (section, int(idx)) in CORRECTIONS:
                v, note = CORRECTIONS[section, int(idx)]
                row.update(verdict=v, comment="; ".join(filter(None, [comment, note])),
                           source="corrected")
        pending.append((len(pending), row))
    close_section()
    return rows


def main():
    known = glossary_tags() | NEW_TAGS
    rows = parse(known)
    unknown = sorted({t for r in rows for t in r["tags"] if t not in known})
    if unknown:
        sys.exit(f"unknown tags: {unknown}")

    with open(HERE / "review_lines.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["run", "list", "list_tag", "verdict", "tags", "periods", "comment",
                    "source", "start", "score"])
        for r in rows:
            w.writerow([f"{SCAN}:{r['run_index']}", r["list"], r["list_tag"], r["verdict"],
                        " ".join(r["tags"]), " ".join(r["periods"]), r["comment"],
                        r["source"], r["start"], r["score"]])

    by_run: dict[int, dict] = collections.defaultdict(
        lambda: dict(verdicts=[], periods=[], lists=[], comments=[], start=""))
    for r in rows:
        d = by_run[r["run_index"]]
        d["start"] = d["start"] or r["start"]
        if r["verdict"]:
            d["verdicts"].append(r["verdict"] + r["list_tag"])
        d["verdicts"] += ["+" + t for t in r["tags"]]
        d["periods"] += r["periods"]
        d["lists"].append(r["list"])
        if r["comment"] and r["source"] in ("listed", "corrected"):
            d["comments"].append(r["comment"])
    for idx, extra in FREE_TEXT.items():
        by_run[idx]["verdicts"] += extra

    conflicts = []
    with open(HERE / "verdicts.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["run", "verdicts", "periods", "lists", "comments", "start"])
        for idx in sorted(by_run):
            d = by_run[idx]
            v = sorted(set(d["verdicts"]), key=lambda s: (s[1:], s[0]))
            both = sorted({s[1:] for s in v if s[0] == "+"} & {s[1:] for s in v if s[0] == "-"})
            if both:
                conflicts.append((idx, both))
            w.writerow([f"{SCAN}:{idx}", " ".join(v),
                        " ".join(sorted(set(d["periods"]), key=int)),
                        "; ".join(dict.fromkeys(d["lists"])),
                        " | ".join(dict.fromkeys(d["comments"])), d["start"]])

    print(f"{len(rows)} review lines, {len(by_run)} runs", file=sys.stderr)
    for idx, tags in conflicts:
        print(f"conflict: {SCAN}:{idx} has + and - for {', '.join(tags)}", file=sys.stderr)


if __name__ == "__main__":
    main()
