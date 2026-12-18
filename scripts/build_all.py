"""Bangun semuanya dari nol dengan satu perintah: simulasi + extract harian, dbt build, analisis, ekspor situs.

Butuh Postgres OLTP yang sudah berjalan (`docker compose up -d`, atau PHARMACY_OLTP_DSN ke Postgres 16+).
OLTP dan file DuckDB dikosongkan dulu. Jalankan dari root repo:

    uv run python scripts/build_all.py              # setahun penuh (±7 menit)
    uv run python scripts/build_all.py --days 60    # versi cepat, seperti CI

Seed yang sama menghasilkan warehouse yang identik; `--fingerprint` mencetak sidik jari isi semua
tabel marts untuk membuktikannya.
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
        sys.exit(f"Gagal: {' '.join(cmd)}")


def fingerprint() -> str:
    """Hash isi semua tabel marts, tidak bergantung urutan baris.

    Kolom teknis waktu extract (source_extracted_at) dikecualikan karena berisi waktu dinding.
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
            print(f"  {table:<28} {rows:>9,} baris")
            digest.update(f"{table}:{rows}:{total};".encode())
    return digest.hexdigest()[:16]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--skip-analysis", action="store_true", help="lewati analisis dan ekspor situs")
    parser.add_argument("--fingerprint", action="store_true", help="cetak sidik jari isi marts di akhir")
    args = parser.parse_args()

    python = sys.executable
    run(python, "-m", "simulator", "--reset", "--days", str(args.days), "--seed", str(args.seed),
        "--extract-to", DUCKDB_PATH)
    run(shutil.which("dbt") or "dbt", "build", *DBT_ARGS)
    if not args.skip_analysis:
        run(python, "analysis/run.py")
        run(python, "analysis/10_oltp_vs_star/compare.py")  # OLTP yang sama baru saja diisi simulasi di atas
        run(python, "scripts/export_site.py", "--seed", str(args.seed))
    if args.fingerprint:
        print("\nIsi marts:")
        print(f"sidik jari: {fingerprint()}")


if __name__ == "__main__":
    main()
