# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prototype: tag-metrics learned on example-rules, scored on a corpus scan without trivial runs.

Copied from experiment 2026-12-23_tag-metrics-corpus1-5s; the change: runs flagged in
flags.csv (vanished or chaotic) are left out, and features are ranked again among the runs
kept. Also writes review.txt, a template for reviewing the top REVIEW_TOP runs of the lists in
REVIEW_LISTS, with the verdicts of the earlier review filled in.

    python tag_metrics.py corpus1-5s report.html

A tag-metric is the mean of 3 signed within-scan ranks (the distinct best features of the tag on
example-rules). It applies to the start families where the tag had >= 2 positives:
dense (fill-uniform, fill-sparse) and localized (pixel-*, patch-5); disk-16 is dropped.
"""
import csv, html, sys, time, urllib.parse, warnings
from pathlib import Path
warnings.simplefilter("ignore", RuntimeWarning)
import numpy as np
from ca_gold_pan import catalog, features, tagstats

TARGET = sys.argv[1] if len(sys.argv) > 1 else "corpus1-5s"
OUT = sys.argv[2]
UI = "http://127.0.0.1:8765"
TOP = 30
WANTED = ["crystallization", "fast-crystallization", "partition", "porous-media", "coarse",
          "zebra", "size-diversity", "surface-tension", "phase-diversity", "sponge",
          "proliferator", "glider", "oscillator", "fractal", "fractal-fill", "fireworks"]
META = "interesting"
HERE = Path(__file__).resolve().parent
EARLIER = HERE.parent / "2026-12-23_tag-metrics-corpus1-5s"
REVIEW_TOP = 10
REVIEW_LISTS = ["interesting", "glider", "fireworks", "fractal-fill", "porous-media",
                "surface-tension", "fast-crystallization", "coarse", "crystallization",
                "proliferator"]


def without_flagged(table: features.FeatureTable) -> features.FeatureTable:
    """The table without the runs flagged in flags.csv, ranked again among the rest."""
    flagged = set()
    with open(HERE / "flags.csv", newline="") as f:
        for row in csv.DictReader(f):
            if row["vanished"] == "1" or row["chaotic"] == "1":
                flagged.add(int(row["run"].split(":")[1]))
    keep = np.array([int(i) not in flagged for i in table.ids["run_index"]])
    values = table.values[keep]
    groups = table.groups[keep]
    index = features.group_indices(groups)
    ranks = np.column_stack([features.percentile_ranks(values[:, j], index)
                             for j in range(values.shape[1])])
    return features.FeatureTable(table.names, values, ranks,
                                 {k: v[keep] for k, v in table.ids.items()}, groups, index,
                                 {k: v[keep] for k, v in table.bins.items()})


def family(start: str) -> str | None:
    s = start.split("~")[0]
    if s.startswith("disk"):
        return None
    return "dense" if s.startswith("fill") else "localized"


t0 = time.time()
con = catalog.Catalog().connect()
ex = features.load(con, "example-rules")
tags = tagstats.tag_sets(con, ex)
comps = {c.tag: c for c in tagstats.comparisons(ex, tags)}
corpus_all = features.load(con, TARGET)
corpus = without_flagged(corpus_all)
print(f"loaded {len(ex)} + {len(corpus_all)} runs, {len(corpus)} kept, "
      f"{time.time() - t0:.0f} s", file=sys.stderr)
common = [n for n in ex.names if n in corpus.names]
ex_x = ex.ranks[:, [ex.names.index(n) for n in common]].T

recipes = {}
for name in WANTED + [META]:
    c = comps[name]
    x = ex_x[:, c.rows]
    auc, _ = tagstats.pair_auc(x, c.pos, c.strata)
    best = tagstats.distinct_best(auc, x, 3)
    fams = {}
    for s, p in zip(ex.ids["init_name"][c.rows], c.pos):
        if p and family(s):
            fams[family(s)] = fams.get(family(s), 0) + 1
    recipes[name] = dict(terms=[(common[i], 1 if auc[i] > 0.5 else -1, auc[i]) for i in best],
                         families=sorted(f for f, n in fams.items() if n >= 2),
                         n=c.n_pos, aspect=c.aspect)

fam = np.array([family(s) for s in corpus.ids["init_name"]], dtype=object)
scores = {}
for name, r in recipes.items():
    cols = []
    for f, sign, _ in r["terms"]:
        v = corpus.column(f)
        cols.append(v if sign > 0 else 1 - v)
    m = np.column_stack(cols)
    ok = np.isfinite(m).sum(1) >= 2
    with np.errstate(all="ignore"):
        s = np.where(ok, np.nanmean(m, 1), np.nan)
    s[~np.isin(fam, r["families"])] = np.nan
    scores[name] = s
with np.errstate(all='ignore'):
    any_wanted = np.nanmax(np.column_stack([scores[n] for n in WANTED]), 1)
scores["best of wanted"] = any_wanted

# marks of the target scan: the percentile of each score among applicable runs
traj_row = {t: i for i, t in enumerate(corpus.trajectories)}
marked = con.sql("SELECT target, aspect, list(tag ORDER BY tag) FROM tags_long "
                 "WHERE run LIKE ? GROUP BY ALL", params=[TARGET + ":%"]).fetchall()
marks = {}
for target, aspect, ts in marked:
    if target in traj_row:
        marks.setdefault(target, {})[aspect] = ts


def pct(name, i):
    s = scores[name]
    if not np.isfinite(s[i]):
        return None
    v = s[np.isfinite(s)]
    return (v < s[i]).mean(), int((v > s[i]).sum()) + 1


def link(i, text):
    url = f"{UI}/#/run/{urllib.parse.quote(TARGET)}/{int(corpus.ids['run_index'][i])}"
    return f'<a href="{html.escape(url)}" target="_blank">{html.escape(text)}</a>'


def top_rows(s):
    order = np.argsort(-np.nan_to_num(s, nan=-1))
    seen, out = set(), []
    for i in order:
        if not np.isfinite(s[i]) or len(out) == TOP:
            break
        rule = corpus.ids["rule"][i]
        if rule in seen:
            continue
        seen.add(rule)
        out.append(i)
    return out


parts = [f"<h1>Tag-metrics on {TARGET} without trivial runs</h1><p>{len(corpus)} runs kept of "
         f"{len(corpus_all)} (vanished and chaotic runs left out, see flags.csv; disk-16 left out); "
         f"top {TOP} distinct rules per score; scores are mean ranks within start, state "
         "count and size, so 1.0 means the top of every term. Run the UI on "
         f"{UI} for the links.</p>"]
parts.append("<h2>Recipes (from example-rules)</h2><table><tr><th>tag-metric</th><th>runs</th>"
             "<th>families</th><th>terms (AUC on example-rules)</th></tr>")
for name, r in recipes.items():
    terms = ", ".join(f"{'+' if s > 0 else '−'}{f} ({a:.2f})" for f, s, a in r["terms"])
    parts.append(f"<tr><td>{name}</td><td>{r['n']}</td><td>{', '.join(r['families'])}</td>"
                 f"<td>{terms}</td></tr>")
parts.append("</table>")

parts.append("<h2>Marked runs of this scan: percentile of each score</h2><table><tr><th>run</th>"
             "<th>tags</th>" + "".join(f"<th>{n}</th>" for n in [META, "best of wanted"] + WANTED)
             + "</tr>")
for target, asp in marks.items():
    i = traj_row[target]
    alltags = sorted({t for a, ts in asp.items() if a != "periods" for t in ts})
    cells = []
    for n in [META, "best of wanted"] + WANTED:
        p = pct(n, i)
        hit = n in alltags
        cells.append(f"<td class='{'hit' if hit else ''}'>{'–' if p is None else f'{p[0]:.2f} #{p[1]}'}</td>")
    parts.append(f"<tr><td>{link(i, str(corpus.ids['run_index'][i]))} "
                 f"{html.escape(corpus.ids['init_name'][i])}</td><td>{', '.join(alltags)}</td>"
                 + "".join(cells) + "</tr>")
parts.append("</table><p>Highlighted: the run carries that tag.</p>")

for name in [META, "best of wanted"] + WANTED:
    rows = top_rows(scores[name])
    parts.append(f"<h2>{name}</h2><ol>")
    for i in rows:
        extra = ""
        if name == "best of wanted":
            extra = " (" + max(WANTED, key=lambda n: np.nan_to_num(scores[n][i], nan=-1)) + ")"
        mk = " ★" if corpus.trajectories[i] in marks else ""
        parts.append(f"<li>{link(i, str(corpus.ids['run_index'][i]))} "
                     f"{html.escape(corpus.ids['init_name'][i])} {scores[name][i]:.3f}{extra}{mk}</li>")
    parts.append("</ol>")

style = ("body{font:14px system-ui;margin:16px;max-width:1100px} table{border-collapse:collapse;"
         "font-size:12px} td,th{border:1px solid #ccc;padding:2px 5px} .hit{background:#fd8;"
         "font-weight:bold} ol{columns:3;font-size:13px}")
open(OUT, "w").write(f"<!doctype html><meta charset=utf-8><title>Tag-metrics {TARGET}</title>"
                     f"<style>{style}</style>" + "".join(parts))
print(f"wrote {OUT}, {time.time() - t0:.0f} s", file=sys.stderr)
for name, r in recipes.items():
    print(name, r["families"], [(f, s) for f, s, _ in r["terms"]])


# ---- the review template: top REVIEW_TOP of some lists, earlier verdicts filled in
earlier = {}
with open(EARLIER / "verdicts.csv", newline="") as f:
    for row in csv.DictReader(f):
        earlier[int(row["run"].split(":")[1])] = set(row["verdicts"].split())
old_hits = {}
with open(EARLIER / "review_lines.csv", newline="") as f:
    seen = {}
    for row in csv.DictReader(f):
        k = seen.get(row["list"], 0)
        if k < REVIEW_TOP:
            old_hits.setdefault(row["list"], 0)
            old_hits[row["list"]] += row["verdict"] == "+"
        seen[row["list"]] = k + 1

lines = [f"# Review of the top {REVIEW_TOP} runs of {len(REVIEW_LISTS)} lists ({TARGET}, trivial runs left out)",
         "",
         "Per run, add + (the run has the list's tag) or - (it does not) after the score; a comment",
         "is optional. Runs reviewed before already carry that verdict, marked (earlier): change it",
         "if you disagree. In the heading: hits among the top 10 of the same list last time.",
         ""]
filled = 0
for name in REVIEW_LISTS:
    lines.append(f"## {name} (last time {old_hits.get(name, 0)}/{REVIEW_TOP})")
    lines.append("")
    for i in top_rows(scores[name])[:REVIEW_TOP]:
        idx = int(corpus.ids["run_index"][i])
        v = earlier.get(idx, set())
        mark = "+ (earlier)" if f"+{name}" in v else "- (earlier)" if f"-{name}" in v else ""
        filled += bool(mark)
        lines.append(f"- {idx} {corpus.ids['init_name'][i]} {scores[name][i]:.3f} {mark}".rstrip())
    lines.append("")
(HERE / "review.txt").write_text("\n".join(lines))
print(f"wrote review.txt: {len(REVIEW_LISTS) * REVIEW_TOP} runs, {filled} with earlier verdicts",
      file=sys.stderr)
