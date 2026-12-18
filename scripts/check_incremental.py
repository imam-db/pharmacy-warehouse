"""Uji model incremental fct_sales_line terhadap full refresh.

1. Bangun seluruh warehouse seolah-olah hanya extract s.d. batch N yang sudah jalan
   (var `max_extract_batch`, N = sekitar 80% dari jumlah batch).
2. Jalankan `dbt build` biasa: fct_sales_line diproses secara incremental untuk batch sisanya.
3. Simpan isinya, lalu bangun ulang fct_sales_line dengan --full-refresh.
4. Kedua hasil harus identik baris per baris (kecuali kolom teknis source_extracted_at).

Menulis ulang warehouse DuckDB (PHARMACY_DUCKDB_PATH); hasil akhirnya sama dengan `dbt build` biasa.
Jalankan dari root repo setelah extract:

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
    # Proses terpisah: dbt-duckdb di dalam proses yang sama tetap memegang koneksi ke file DuckDB.
    if subprocess.run([shutil.which("dbt") or "dbt", *args, *DBT_ARGS]).returncode != 0:
        sys.exit(f"dbt {' '.join(args)} gagal")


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
        sys.exit("Butuh minimal 5 batch extract")
    cutoff = int(batches * 0.8)

    print(f"1/3 full refresh s.d. batch {cutoff} dari {batches}")
    dbt("build", "--full-refresh", "--vars", f"{{max_extract_batch: {cutoff}}}")
    with duckdb.connect(DUCKDB_PATH, read_only=True) as con:
        partial = con.sql("select count(*) from marts.fct_sales_line").fetchall()[0][0]

    print(f"2/3 incremental untuk batch {cutoff + 1}–{batches}")
    dbt("build")

    with tempfile.TemporaryDirectory() as tmp:
        incremental, full = Path(tmp, "incremental.parquet"), Path(tmp, "full.parquet")
        rows = snapshot(incremental)

        print("3/3 full refresh fct_sales_line")
        dbt("build", "--full-refresh", "--select", "fct_sales_line")
        snapshot(full)

        diff = duckdb.sql(
            f"select count(*) from ("
            f"(from '{incremental.as_posix()}' except all from '{full.as_posix()}') union all "
            f"(from '{full.as_posix()}' except all from '{incremental.as_posix()}'))"
        ).fetchall()[0][0]

    print(f"baris setelah batch {cutoff}: {partial:,}, setelah incremental: {rows:,}, baris berbeda: {diff}")
    if diff:
        sys.exit("GAGAL: hasil incremental berbeda dari full refresh")
    print("OK: incremental identik dengan full refresh")


if __name__ == "__main__":
    main()
