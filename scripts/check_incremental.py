"""Check the incremental fct_sales_line model against a full refresh.

1. Build the whole warehouse as if only extracts up to batch N had run
   (var `max_extract_batch`, N = about 80% of the number of batches).
2. Run a plain `dbt build`: fct_sales_line is processed incrementally for the remaining batches.
3. Save the result, then rebuild fct_sales_line with --full-refresh.
4. Both results must be identical row by row (except the technical column source_extracted_at).

Rewrites the DuckDB warehouse (PHARMACY_DUCKDB_PATH); the end state equals a plain `dbt build`.
Run from the repo root after the extract:

    uv run python scripts/check_incremental.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import duckdb

DUCKDB_PATH = os.environ.get("PHARMACY_DUCKDB_PATH", "data/pharmacy.duckdb")
DBT_ARGS = ["--project-dir", "warehouse", "--profiles-dir", "warehouse", "--quiet"]


def dbt(*args: str) -> None:
    # Separate process: dbt-duckdb inside the same process would keep holding a connection to the DuckDB file.
    if subprocess.run([shutil.which("dbt") or "dbt", *args, *DBT_ARGS]).returncode != 0:
        sys.exit(f"dbt {' '.join(args)} failed")


def snapshot(path: Path) -> int:
    with duckdb.connect(DUCKDB_PATH) as con:
        con.sql(
            "copy (select * exclude (source_extracted_at) from marts.fct_sales_line) "
            f"to '{path.as_posix()}' (format parquet)"
        )
        return con.sql("select count(*) from marts.fct_sales_line").fetchall()[0][0]


def main() -> None:
    with duckdb.connect(DUCKDB_PATH, read_only=True) as con:
        batches = con.sql("select max(batch_id) from raw._extract_run").fetchall()[0][0]
    if not batches or batches < 5:
        sys.exit("Needs at least 5 extract batches")
    cutoff = int(batches * 0.8)

    print(f"1/3 full refresh up to batch {cutoff} of {batches}")
    dbt("build", "--full-refresh", "--vars", f"{{max_extract_batch: {cutoff}}}")
    with duckdb.connect(DUCKDB_PATH, read_only=True) as con:
        partial = con.sql("select count(*) from marts.fct_sales_line").fetchall()[0][0]

    print(f"2/3 incremental for batches {cutoff + 1}–{batches}")
    dbt("build")

    with tempfile.TemporaryDirectory() as tmp:
        incremental, full = Path(tmp, "incremental.parquet"), Path(tmp, "full.parquet")
        rows = snapshot(incremental)

        print("3/3 full refresh of fct_sales_line")
        dbt("build", "--full-refresh", "--select", "fct_sales_line")
        snapshot(full)

        diff = duckdb.sql(
            f"select count(*) from ("
            f"(from '{incremental.as_posix()}' except all from '{full.as_posix()}') union all "
            f"(from '{full.as_posix()}' except all from '{incremental.as_posix()}'))"
        ).fetchall()[0][0]

    print(f"rows after batch {cutoff}: {partial:,}, after incremental: {rows:,}, differing rows: {diff}")
    if diff:
        sys.exit("FAILED: incremental result differs from full refresh")
    print("OK: incremental is identical to full refresh")


if __name__ == "__main__":
    main()
