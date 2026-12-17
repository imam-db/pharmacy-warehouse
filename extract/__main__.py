"""CLI: uv run python -m extract  — satu kali extract incremental (seperti job harian)."""

from __future__ import annotations

import argparse

from simulator.db import connect, dsn_from_env

from .extractor import Extractor, duckdb_path_from_env


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m extract",
                                     description="Extract incremental OLTP pharmacy ke DuckDB schema raw.")
    parser.add_argument("--dsn", default=dsn_from_env(), help="DSN Postgres (bawaan: env PHARMACY_OLTP_DSN)")
    parser.add_argument("--duckdb", default=duckdb_path_from_env(),
                        help="file DuckDB tujuan (bawaan: env PHARMACY_DUCKDB_PATH atau data/pharmacy.duckdb)")
    args = parser.parse_args(argv)

    with connect(args.dsn) as pg, Extractor(pg, args.duckdb) as extractor:
        results = extractor.run()
    if not results:
        print("Tidak ada perubahan sejak extract terakhir.")
        return
    print(f"{sum(r.rows for r in results):,} baris dari {len(results)} tabel:")
    for r in results:
        print(f"  {r.table:<22} {r.rows:>9,}  sampai {r.watermark_to.isoformat()}")


if __name__ == "__main__":
    main()
