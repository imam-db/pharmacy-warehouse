"""CLI: uv run python -m simulator --days 365 --seed 42 --reset"""

from __future__ import annotations

import argparse
import time
from dataclasses import replace
from datetime import date

from .config import SimConfig
from .db import connect, dsn_from_env, ensure_ready, reset_schema
from .engine import Simulation


def main(argv: list[str] | None = None) -> None:
    defaults = SimConfig()
    parser = argparse.ArgumentParser(prog="python -m simulator",
                                     description="Isi OLTP pharmacy dengan data simulasi yang deterministik.")
    parser.add_argument("--dsn", default=dsn_from_env(), help="DSN Postgres (bawaan: env PHARMACY_OLTP_DSN)")
    parser.add_argument("--seed", type=int, default=defaults.seed)
    parser.add_argument("--start", type=date.fromisoformat, default=defaults.start, help="tanggal mulai, YYYY-MM-DD")
    parser.add_argument("--days", type=int, default=defaults.days)
    parser.add_argument("--reset", action="store_true", help="hapus dan buat ulang skema pharmacy sebelum mulai")
    args = parser.parse_args(argv)

    cfg = replace(defaults, seed=args.seed, start=args.start, days=args.days)
    started = time.perf_counter()
    with connect(args.dsn) as conn:
        if args.reset:
            reset_schema(conn)
        else:
            ensure_ready(conn)
        stats = Simulation(cfg, conn).run()
    print(f"Selesai dalam {time.perf_counter() - started:.1f} detik.")
    for key in sorted(stats):
        print(f"  {key:<24} {stats[key]:>9,}")


if __name__ == "__main__":
    main()
