"""Compare one business question on the OLTP (Postgres) and on the star schema (DuckDB).

Measures query length, number of joins and execution time (median of 5 runs), saves the execution plans
(EXPLAIN ANALYZE), and compares the results. The OLTP and the warehouse must come from a simulation with
the same seed. Run from the repo root:

    PHARMACY_OLTP_DSN=postgresql://... uv run python analysis/10_oltp_vs_star/compare.py

The results are written to analysis/results/10_oltp_vs_star.md, the execution plans to analysis/results/10_plan_*.txt,
and the raw values to export/results/10.json for the site (analysis/jsonout.py). Execution time is a measurement, so it
changes on every run; everything else is deterministic.
"""

from __future__ import annotations

import os
import re
import statistics
import sys
import time
from decimal import Decimal
from pathlib import Path

import duckdb
import psycopg

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))  # repo root, so simulator can be imported

from analysis import jsonout  # noqa: E402
from simulator.db import DEFAULT_DSN  # noqa: E402
RESULTS = HERE.parent / "results"
RUNS = 5


def body(sql: str) -> str:
    return "\n".join(line for line in sql.splitlines() if not line.lstrip().startswith("--")).strip()


def shape(sql: str) -> dict[str, int]:
    return {
        "lines": len(sql.splitlines()),
        "join": len(re.findall(r"\bjoin\b", sql, re.I)),
        "join conditions": len(re.findall(r"\bon\b|\busing\b", sql, re.I)),
    }


def timed(run) -> tuple[float, list[tuple]]:
    times, rows = [], []
    for _ in range(RUNS):
        start = time.perf_counter()
        rows = run()
        times.append(time.perf_counter() - start)
    return statistics.median(times) * 1000, rows


def main() -> None:
    oltp_sql = body((HERE / "oltp.sql").read_text(encoding="utf-8"))
    star_sql = body((HERE / "star.sql").read_text(encoding="utf-8"))

    with psycopg.connect(os.environ.get("PHARMACY_OLTP_DSN", DEFAULT_DSN)) as pg:
        pg.execute("analyze")
        pg_ms, pg_rows = timed(lambda: pg.execute(oltp_sql).fetchall())
        pg_plan = "\n".join(r[0] for r in pg.execute("explain (analyze, buffers) " + oltp_sql).fetchall())

    con = duckdb.connect(os.environ.get("PHARMACY_DUCKDB_PATH", "data/pharmacy.duckdb"), read_only=True)
    dk_ms, dk_rows = timed(lambda: con.sql(star_sql).fetchall())
    dk_plan = con.sql("explain analyze " + star_sql).fetchall()[0][1]

    (RESULTS / "10_plan_oltp_postgres.txt").write_text(pg_plan + "\n", encoding="utf-8", newline="\n")
    (RESULTS / "10_plan_star_duckdb.txt").write_text(dk_plan + "\n", encoding="utf-8", newline="\n")

    # Compare results: total per category on both sides.
    def by_category(rows):
        out: dict[str, Decimal] = {}
        for _month, category, _city, _member, net in rows:
            out[category] = out.get(category, Decimal(0)) + Decimal(net)
        return out

    pg_cat, dk_cat = by_category(pg_rows), by_category(dk_rows)
    total_pg, total_dk = sum(pg_cat.values()), sum(dk_cat.values())
    diffs = sorted(
        ((c, pg_cat.get(c, Decimal(0)), dk_cat.get(c, Decimal(0))) for c in pg_cat.keys() | dk_cat.keys()),
        key=lambda x: (-abs(x[1] - x[2]), x[0]),  # name breaks ties, so the order is stable across runs
    )

    sp, ss = shape(oltp_sql), shape(star_sql)
    md = [
        "# 10_oltp_vs_star",
        "",
        "SQL: [`oltp.sql`](../10_oltp_vs_star/oltp.sql) (Postgres), [`star.sql`](../10_oltp_vs_star/star.sql) (DuckDB). "
        "Execution plans: [`10_plan_oltp_postgres.txt`](10_plan_oltp_postgres.txt), "
        "[`10_plan_star_duckdb.txt`](10_plan_star_duckdb.txt).",
        "",
        "## Query shape and execution time",
        "",
        "| | OLTP (Postgres) | Star schema (DuckDB) |",
        "| --- | --- | --- |",
        f"| SQL lines | {sp['lines']} | {ss['lines']} |",
        f"| Join | {sp['join']} | {ss['join']} |",
        f"| Result rows | {len(pg_rows):,} | {len(dk_rows):,} |",
        f"| Time (median of {RUNS} runs) | {pg_ms:,.0f} ms | {dk_ms:,.0f} ms |",
        "",
        "## Total net sales",
        "",
        "| OLTP | Star | Difference |",
        "| --- | --- | --- |",
        f"| {total_pg:,.0f} | {total_dk:,.0f} | {total_dk - total_pg:,.0f} |",
        "",
        "## Categories that differ (current category vs category at transaction time)",
        "",
        "| Category | OLTP (million) | Star (million) | Difference (million) |",
        "| --- | --- | --- | --- |",
    ]
    for category, a, b in diffs:
        if a != b:
            md.append(f"| {category} | {a / 1_000_000:,.2f} | {b / 1_000_000:,.2f} | {(b - a) / 1_000_000:+,.2f} |")
    (RESULTS / "10_oltp_vs_star.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")

    shape_cols = ["ukuran", "oltp_postgres", "star_duckdb"]
    tables = [
        jsonout.table(
            "Query shape and execution time", shape_cols, ["VARCHAR", "DOUBLE", "DOUBLE"],
            [
                ("baris_sql", sp["lines"], ss["lines"]),
                ("join", sp["join"], ss["join"]),
                ("baris_hasil", len(pg_rows), len(dk_rows)),
                (f"waktu_median_{RUNS}x_ms", round(pg_ms), round(dk_ms)),
            ],
        ),
        jsonout.table(
            "Total net sales", ["oltp", "star", "selisih"], ["DECIMAL", "DECIMAL", "DECIMAL"],
            [(total_pg, total_dk, total_dk - total_pg)],
        ),
        jsonout.table(
            "Categories that differ (current category vs category at transaction time)",
            ["kategori", "oltp", "star", "selisih"], ["VARCHAR", "DECIMAL", "DECIMAL", "DECIMAL"],
            [(c, a, b, b - a) for c, a, b in diffs if a != b],
        ),
    ]
    jsonout.write(
        jsonout.EXPORT / "results" / "10.json",
        jsonout.result("10", "oltp_vs_star", "analysis/10_oltp_vs_star/", tables),
    )
    print("\n".join(md))


if __name__ == "__main__":
    main()
