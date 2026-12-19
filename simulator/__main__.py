"""CLI: uv run python -m simulator --days 365 --seed 42 --reset [--extract-to data/pharmacy.duckdb]"""

from __future__ import annotations

import argparse
import time
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

from .config import SimConfig
from .db import connect, dsn_from_env, ensure_ready, reset_schema
from .engine import Simulation, at


def main(argv: list[str] | None = None) -> None:
    defaults = SimConfig()
    parser = argparse.ArgumentParser(prog="python -m simulator",
                                     description="Fill the pharmacy OLTP with deterministic simulated data.")
    parser.add_argument("--dsn", default=dsn_from_env(), help="Postgres DSN (default: env PHARMACY_OLTP_DSN)")
    parser.add_argument("--seed", type=int, default=defaults.seed)
    parser.add_argument("--start", type=date.fromisoformat, default=defaults.start, help="start date, YYYY-MM-DD")
    parser.add_argument("--days", type=int, default=defaults.days)
    parser.add_argument("--reset", action="store_true",
                        help="drop and recreate the pharmacy schema (and the --extract-to DuckDB file) before starting")
    parser.add_argument("--extract-to", metavar="DUCKDB",
                        help="run an incremental extract into this DuckDB file at the end of every simulated day")
    args = parser.parse_args(argv)

    cfg = replace(defaults, seed=args.seed, start=args.start, days=args.days)
    started = time.perf_counter()
    with connect(args.dsn) as conn:
        if args.reset:
            reset_schema(conn)
        else:
            ensure_ready(conn)

        extractor = None
        on_day_end = None
        if args.extract_to:
            from extract.extractor import Extractor

            target = Path(args.extract_to)
            if args.reset:
                for suffix in ("", ".wal"):
                    Path(f"{target}{suffix}").unlink(missing_ok=True)
            extractor = Extractor(conn, target)
            if extractor.run_count():
                extractor.close()
                raise SystemExit(f"{target} already holds earlier extract results. Use --reset to start from empty.")

            def on_day_end(d: date) -> None:
                # The extract job runs every night at 00:30 (simulated clock) after day d ends.
                extractor.run(extracted_at=at(d + timedelta(days=1), 0, 30))

        try:
            stats = Simulation(cfg, conn).run(on_day_end)
        finally:
            if extractor:
                extractor.close()
    print(f"Done in {time.perf_counter() - started:.1f} seconds.")
    for key in sorted(stats):
        print(f"  {key:<24} {stats[key]:>9,}")


if __name__ == "__main__":
    main()
