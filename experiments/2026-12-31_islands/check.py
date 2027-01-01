"""Runs the classes of experiment 2026-12-28_stages-5s (its classes.sql), then the queries of
results.sql (each after a `.print` title line) on the catalog of this data directory and
prints them as tables: the numbers of README.md (`results.txt`).

    PYTHONPATH=ca_gold_pan/python:build/release/ca_gold_pan/python/module \
        .venv/bin/python ../ca_gold_pan_data/experiments/2026-12-31_islands/check.py \
        > ../ca_gold_pan_data/experiments/2026-12-31_islands/results.txt
"""
from pathlib import Path

from ca_gold_pan.catalog import Catalog

HERE = Path(__file__).resolve().parent


def blocks(text: str):
    title, sql = None, []
    for line in text.splitlines():
        if line.startswith(".print "):
            if title is not None:
                yield title, "\n".join(sql)
            title, sql = line[len(".print "):].strip("'"), []
        else:
            sql.append(line)
    if title is not None:
        yield title, "\n".join(sql)


def main() -> None:
    con = Catalog(HERE.parent.parent).connect()
    con.execute((HERE.parent / "2026-12-28_stages-5s" / "classes.sql").read_text())
    for title, sql in blocks((HERE / "results.sql").read_text()):
        rel = con.sql(sql)
        rows = rel.fetchall()
        cols = rel.columns
        cells = [cols] + [["NULL" if v is None else str(v) for v in r] for r in rows]
        widths = [max(len(c[i]) for c in cells) for i in range(len(cols))]
        print(title)
        for i, row in enumerate(cells):
            print("  " + "  ".join(v.ljust(w) for v, w in zip(row, widths)).rstrip())
            if i == 0:
                print("  " + "  ".join("-" * w for w in widths))
        print()


if __name__ == "__main__":
    main()
