"""Koneksi dan penyiapan skema OLTP."""

from __future__ import annotations

import os
from pathlib import Path

import psycopg

DEFAULT_DSN = "postgresql://pharmacy:pharmacy@localhost:5433/pharmacy"
SCHEMA_FILE = Path(__file__).resolve().parents[1] / "oltp" / "schema.sql"


def dsn_from_env() -> str:
    return os.environ.get("PHARMACY_OLTP_DSN", DEFAULT_DSN)


def connect(dsn: str) -> psycopg.Connection:
    # autocommit: setiap flush harian membuka transaksinya sendiri lewat conn.transaction().
    return psycopg.connect(dsn, autocommit=True)


def reset_schema(conn: psycopg.Connection) -> None:
    """Hapus skema pharmacy beserta isinya, lalu buat ulang dari oltp/schema.sql."""
    with conn.cursor() as cur:
        cur.execute("DROP SCHEMA IF EXISTS pharmacy CASCADE")
        cur.execute(SCHEMA_FILE.read_text(encoding="utf-8"))
        cur.execute("RESET search_path")


def ensure_ready(conn: psycopg.Connection) -> None:
    """Buat skema bila belum ada; tolak bila sudah berisi data (simulasi selalu mulai dari kosong)."""
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('pharmacy.city') IS NOT NULL")
        exists = cur.fetchone()[0]
        if not exists:
            cur.execute(SCHEMA_FILE.read_text(encoding="utf-8"))
            cur.execute("RESET search_path")
            return
        cur.execute("SELECT EXISTS (SELECT 1 FROM pharmacy.city)")
        if cur.fetchone()[0]:
            raise SystemExit("Skema pharmacy sudah berisi data. Jalankan ulang dengan --reset untuk mengosongkannya.")
