"""CLI: uv run python -m extract  — a single incremental extract (like the daily job)."""

from __future__ import annotations

import argparse

from simulator.db import connect, dsn_from_env

from .extractor import Extractor, duckdb_path_from_env


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m extract",
                                     description="Incrementally extract the pharmacy OLTP into the raw schema of DuckDB.")
    parser.add_argument("--dsn", default=dsn_from_env(), help="Postgres DSN (default: env PHARMACY_OLTP_DSN)")
    parser.add_argument("--duckdb", default=duckdb_path_from_env(),
                        help="target DuckDB file (default: env PHARMACY_DUCKDB_PATH or data/pharmacy.duckdb)")
    args = parser.parse_args(argv)

    with connect(args.dsn) as pg, Extractor(pg, args.duckdb) as extractor:
        results = extractor.run()
    if not results:
        print("No changes since the last extract.")
        return
    print(f"{sum(r.rows for r in results):,} rows from {len(results)} tables:")
    for r in results:
        print(f"  {r.table:<22} {r.rows:>9,}  up to {r.watermark_to.isoformat()}")


if __name__ == "__main__":
    main()
