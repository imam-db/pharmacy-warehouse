"""Extract incremental OLTP Postgres → DuckDB schema `raw` (append-only). Spesifikasi §6, ADR 0004.

Cara kerja satu kali jalan (satu `_batch_id`):

1. Di Postgres, dalam satu transaksi REPEATABLE READ (satu snapshot), untuk setiap tabel:
   ambil batas atas `hi = max(updated_at)` dari baris dengan `updated_at > watermark`,
   lalu COPY baris di rentang `(watermark, hi]` ke file CSV sementara.
2. Di DuckDB, dalam satu transaksi: tambahkan baris ke `raw.<tabel>` beserta
   `_extracted_at` dan `_batch_id`, geser watermark ke `hi`, catat log.

Karena watermark hanya bergeser di transaksi yang sama dengan insert-nya, jalan yang
gagal di tengah tidak meninggalkan data setengah jadi: jalan berikutnya mengambil
ulang rentang yang sama (exactly-once per versi baris).

Keterbatasan yang disengaja (ADR 0004): bila satu baris berubah dua kali di antara
dua kali extract, hanya versi terakhirnya yang tertangkap.
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import psycopg

DEFAULT_DUCKDB_PATH = "data/pharmacy.duckdb"
SOURCE_SCHEMA = "pharmacy"
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
META_COLUMNS = ("_extracted_at", "_batch_id")

PG_TO_DUCKDB = {
    "smallint": "SMALLINT",
    "integer": "INTEGER",
    "bigint": "BIGINT",
    "text": "VARCHAR",
    "boolean": "BOOLEAN",
    "date": "DATE",
    "timestamp with time zone": "TIMESTAMPTZ",
}


class SchemaDriftError(RuntimeError):
    """Kolom tabel sumber tidak lagi sama dengan tabel raw yang sudah ada."""


def duckdb_path_from_env() -> str:
    return os.environ.get("PHARMACY_DUCKDB_PATH", DEFAULT_DUCKDB_PATH)


def duckdb_type(data_type: str, precision: int | None, scale: int | None) -> str:
    if data_type == "numeric":
        return f"DECIMAL({precision},{scale})"
    try:
        return PG_TO_DUCKDB[data_type]
    except KeyError:
        raise ValueError(f"tipe Postgres belum dipetakan ke DuckDB: {data_type}") from None


@dataclass(frozen=True)
class Column:
    name: str
    duck_type: str


@dataclass(frozen=True)
class TableResult:
    table: str
    rows: int
    watermark_from: datetime | None
    watermark_to: datetime


def _from_epoch_us(us: int | None) -> datetime | None:
    if us is None:
        return None
    return datetime.fromtimestamp(us // 1_000_000, timezone.utc).replace(microsecond=us % 1_000_000)


class Extractor:
    def __init__(self, pg: psycopg.Connection, duckdb_path: str | Path) -> None:
        """pg harus koneksi autocommit (transaksi dibuka sendiri per jalan)."""
        self.pg = pg
        path = Path(duckdb_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.duck = duckdb.connect(str(path))
        self._setup_meta()
        self.tables = self._source_tables()
        for table, cols in self.tables.items():
            self._ensure_raw_table(table, cols)

    def close(self) -> None:
        self.duck.close()

    def __enter__(self) -> Extractor:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # --- penyiapan -----------------------------------------------------------------

    def _setup_meta(self) -> None:
        self.duck.execute("CREATE SCHEMA IF NOT EXISTS raw")
        self.duck.execute("""
            CREATE TABLE IF NOT EXISTS raw._extract_run (
                batch_id      BIGINT PRIMARY KEY,
                extracted_at  TIMESTAMPTZ NOT NULL,
                total_rows    BIGINT NOT NULL
            )""")
        self.duck.execute("""
            CREATE TABLE IF NOT EXISTS raw._watermark (
                table_name    VARCHAR PRIMARY KEY,
                watermark     TIMESTAMPTZ NOT NULL,
                batch_id      BIGINT NOT NULL
            )""")
        self.duck.execute("""
            CREATE TABLE IF NOT EXISTS raw._extract_log (
                batch_id        BIGINT NOT NULL,
                table_name      VARCHAR NOT NULL,
                row_count       BIGINT NOT NULL,
                watermark_from  TIMESTAMPTZ,
                watermark_to    TIMESTAMPTZ NOT NULL,
                PRIMARY KEY (batch_id, table_name)
            )""")

    def _source_tables(self) -> dict[str, list[Column]]:
        rows = self.pg.execute("""
            SELECT c.table_name, c.column_name, c.data_type, c.numeric_precision, c.numeric_scale
              FROM information_schema.columns c
              JOIN information_schema.tables t USING (table_schema, table_name)
             WHERE c.table_schema = %s AND t.table_type = 'BASE TABLE'
             ORDER BY c.table_name, c.ordinal_position
        """, (SOURCE_SCHEMA,)).fetchall()
        tables: dict[str, list[Column]] = {}
        for table, column, data_type, precision, scale in rows:
            tables.setdefault(table, []).append(Column(column, duckdb_type(data_type, precision, scale)))
        if not tables:
            raise RuntimeError(f"skema sumber '{SOURCE_SCHEMA}' kosong atau tidak ada")
        missing = [t for t, cols in tables.items() if "updated_at" not in {c.name for c in cols}]
        if missing:
            raise RuntimeError(f"tabel tanpa kolom updated_at tidak bisa di-extract incremental: {missing}")
        return tables

    def _ensure_raw_table(self, table: str, cols: list[Column]) -> None:
        existing = self.duck.execute("""
            SELECT column_name, data_type FROM information_schema.columns
             WHERE table_schema = 'raw' AND table_name = ? ORDER BY ordinal_position
        """, [table]).fetchall()
        expected = [(c.name, c.duck_type) for c in cols] + [("_extracted_at", "TIMESTAMP WITH TIME ZONE"),
                                                           ("_batch_id", "BIGINT")]
        if not existing:
            defs = ", ".join(f"{c.name} {c.duck_type}" for c in cols)
            self.duck.execute(f"CREATE TABLE raw.{table} ({defs}, _extracted_at TIMESTAMPTZ NOT NULL,"
                              f" _batch_id BIGINT NOT NULL)")
            return
        normalized = [(name, "TIMESTAMPTZ" if dtype == "TIMESTAMP WITH TIME ZONE" else dtype)
                      for name, dtype in existing]
        wanted = [(name, "TIMESTAMPTZ" if dtype == "TIMESTAMP WITH TIME ZONE" else dtype) for name, dtype in expected]
        if normalized != wanted:
            raise SchemaDriftError(f"kolom raw.{table} berbeda dari sumber.\n  raw:    {normalized}\n"
                                   f"  sumber: {wanted}")

    # --- status ----------------------------------------------------------------------

    def run_count(self) -> int:
        return self.duck.execute("SELECT count(*) FROM raw._extract_run").fetchone()[0]

    def watermarks(self) -> dict[str, datetime]:
        rows = self.duck.execute("SELECT table_name, epoch_us(watermark) FROM raw._watermark").fetchall()
        return {table: _from_epoch_us(us) for table, us in rows}

    # --- extract -----------------------------------------------------------------------

    def run(self, extracted_at: datetime | None = None) -> list[TableResult]:
        """Satu kali extract untuk semua tabel. extracted_at: waktu jalan (bawaan: sekarang, UTC)."""
        extracted_at = extracted_at or datetime.now(timezone.utc)
        batch_id = self.duck.execute("SELECT coalesce(max(batch_id), 0) + 1 FROM raw._extract_run").fetchone()[0]
        watermarks = self.watermarks()
        results: list[TableResult] = []

        with tempfile.TemporaryDirectory(prefix="pharmacy-extract-") as tmp:
            files: dict[str, Path] = {}
            with self.pg.transaction(), self.pg.cursor() as cur:
                cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                cur.execute("SET LOCAL TimeZone = 'UTC'")
                for table, cols in self.tables.items():
                    low = watermarks.get(table)
                    cur.execute(f"SELECT max(updated_at), count(*) FROM {SOURCE_SCHEMA}.{table} WHERE updated_at > %s",
                                (low or EPOCH,))
                    high, count = cur.fetchone()
                    if not count:
                        continue
                    path = Path(tmp) / f"{table}.csv"
                    column_list = ", ".join(c.name for c in cols)
                    with open(path, "wb") as fh, cur.copy(
                        f"COPY (SELECT {column_list} FROM {SOURCE_SCHEMA}.{table}"
                        f" WHERE updated_at > %s AND updated_at <= %s ORDER BY {cols[0].name}, updated_at)"
                        f" TO STDOUT (FORMAT csv)",
                        (low or EPOCH, high),
                    ) as copy:
                        for chunk in copy:
                            fh.write(chunk)
                    files[table] = path
                    results.append(TableResult(table, count, low, high))

            self.duck.execute("BEGIN TRANSACTION")
            try:
                for result in results:
                    self._load(result, files[result.table], extracted_at, batch_id)
                self.duck.execute("INSERT INTO raw._extract_run VALUES (?, ?, ?)",
                                  [batch_id, extracted_at, sum(r.rows for r in results)])
                self.duck.execute("COMMIT")
            except BaseException:
                self.duck.execute("ROLLBACK")
                raise
        return results

    def _load(self, result: TableResult, path: Path, extracted_at: datetime, batch_id: int) -> None:
        cols = self.tables[result.table]
        spec = ", ".join(f"'{c.name}': '{c.duck_type}'" for c in cols)
        csv_path = path.as_posix().replace("'", "''")
        # INSERT di DuckDB mengembalikan jumlah baris yang masuk; tidak perlu memindai tabel raw lagi.
        loaded = self.duck.execute(
            f"INSERT INTO raw.{result.table} SELECT *, ?::TIMESTAMPTZ, ? FROM read_csv('{csv_path}',"
            f" columns = {{{spec}}}, header = false, auto_detect = false, allow_quoted_nulls = false)",
            [extracted_at, batch_id],
        ).fetchone()[0]
        if loaded != result.rows:
            raise RuntimeError(f"{result.table}: {loaded} baris termuat, seharusnya {result.rows}")
        self.duck.execute("INSERT OR REPLACE INTO raw._watermark VALUES (?, ?, ?)",
                          [result.table, result.watermark_to, batch_id])
        self.duck.execute("INSERT INTO raw._extract_log VALUES (?, ?, ?, ?, ?)",
                          [batch_id, result.table, result.rows, result.watermark_from, result.watermark_to])
