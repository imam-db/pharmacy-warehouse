"""Build everything from scratch with one command: simulation + daily extract, dbt build, analysis, site export.

Needs a running OLTP Postgres (`docker compose up -d`, or PHARMACY_OLTP_DSN pointing at Postgres 16+).
The OLTP and the DuckDB file are emptied first. Run from the repo root:

    uv run python scripts/build_all.py              # a full year (~7 minutes)
    uv run python scripts/build_all.py --days 60    # quick version, as in CI

The same seed produces an identical warehouse; `--fingerprint` prints a fingerprint of the contents
of all marts tables to prove it.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys

import duckdb

DUCKDB_PATH = os.environ.get("PHARMACY_DUCKDB_PATH", "data/pharmacy.duckdb")
DBT_ARGS = ["--project-dir", "warehouse", "--profiles-dir", "warehouse"]


def run(*cmd: str) -> None:
    print(f"\n$ {' '.join(cmd)}", flush=True)
    if subprocess.run(list(cmd)).returncode != 0:
        sys.exit(f"Failed: {' '.join(cmd)}")


def fingerprint() -> str:
    """Hash the contents of all marts tables, independent of row order.

    The technical extract-time column (source_extracted_at) is excluded because it holds wall-clock time.
    """
    digest = hashlib.sha256()
    with duckdb.connect(DUCKDB_PATH, read_only=True) as con:
        tables = [r[0] for r in con.sql(
            "select table_name from information_schema.tables where table_schema = 'marts' order by 1"
        ).fetchall()]
        for table in tables:
            cols = [r[0] for r in con.sql(
                "select column_name from information_schema.columns "
                f"where table_schema = 'marts' and table_name = '{table}' "
                "and column_name <> 'source_extracted_at' order by ordinal_position"
            ).fetchall()]
            rows, total = con.sql(
                f"select count(*), coalesce(sum(hash(({', '.join(cols)}))), 0) from marts.{table}"
            ).fetchall()[0]
            print(f"  {table:<28} {rows:>9,} rows")
            digest.update(f"{table}:{rows}:{total};".encode())
    return digest.hexdigest()[:16]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--skip-analysis", action="store_true", help="skip the analysis and the site export")
    parser.add_argument("--fingerprint", action="store_true", help="print a fingerprint of the marts contents at the end")
    args = parser.parse_args()

    python = sys.executable
    run(python, "-m", "simulator", "--reset", "--days", str(args.days), "--seed", str(args.seed),
        "--extract-to", DUCKDB_PATH)
    run(shutil.which("dbt") or "dbt", "build", *DBT_ARGS)
    if not args.skip_analysis:
        run(python, "analysis/run.py")
        run(python, "analysis/10_oltp_vs_star/compare.py")  # the same OLTP was just filled by the simulation above
        run(python, "scripts/export_site.py", "--seed", str(args.seed))
    if args.fingerprint:
        print("\nMarts contents:")
        print(f"fingerprint: {fingerprint()}")


if __name__ == "__main__":
    main()
