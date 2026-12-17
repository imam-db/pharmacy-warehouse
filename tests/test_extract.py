"""Extract incremental: raw harus menyimpan setiap versi yang terlihat, dan versi terakhirnya = OLTP.

Butuh env PHARMACY_TEST_DSN (skema pharmacy di database itu di-reset).
"""

from __future__ import annotations

import os
from datetime import date, timedelta

import pytest

from extract.extractor import Extractor, SchemaDriftError, duckdb_type
from simulator.config import SimConfig
from simulator.db import connect, reset_schema
from simulator.engine import Simulation, at

DSN = os.environ.get("PHARMACY_TEST_DSN")
needs_db = pytest.mark.skipif(not DSN, reason="PHARMACY_TEST_DSN belum di-set")

CFG = SimConfig(seed=11, start=date(2025, 1, 1), days=30, price_change_days=(8,), reclass_day=12,
                mutation_every_days=10, offline_prob=0.1, void_prob=0.02)


def test_pemetaan_tipe_postgres_ke_duckdb():
    assert duckdb_type("numeric", 12, 2) == "DECIMAL(12,2)"
    assert duckdb_type("timestamp with time zone", None, None) == "TIMESTAMPTZ"
    assert duckdb_type("text", None, None) == "VARCHAR"
    with pytest.raises(ValueError):
        duckdb_type("jsonb", None, None)


@pytest.fixture(scope="module")
def pipeline(tmp_path_factory):
    path = tmp_path_factory.mktemp("duck") / "pharmacy.duckdb"
    with connect(DSN) as pg:
        reset_schema(pg)
        extractor = Extractor(pg, path)

        def on_day_end(d: date) -> None:
            extractor.run(extracted_at=at(d + timedelta(days=1), 0, 30))

        Simulation(CFG, pg, log=None).run(on_day_end)
        yield pg, extractor, path
        extractor.close()


def pk(extractor: Extractor, table: str) -> str:
    return extractor.tables[table][0].name


@needs_db
def test_satu_batch_per_hari_simulasi(pipeline):
    _pg, extractor, _ = pipeline
    assert extractor.run_count() == CFG.days + 1  # + bootstrap (hari 0)


@needs_db
def test_versi_terakhir_di_raw_sama_persis_dengan_oltp(pipeline):
    pg, extractor, _ = pipeline
    for table, cols in extractor.tables.items():
        names = ", ".join(c.name for c in cols)
        key = pk(extractor, table)
        source = pg.execute(f"SELECT {names} FROM pharmacy.{table} ORDER BY {key}").fetchall()
        latest = extractor.duck.execute(f"""
            SELECT {names} FROM raw.{table}
            QUALIFY row_number() OVER (PARTITION BY {key} ORDER BY updated_at DESC, _batch_id DESC) = 1
            ORDER BY {key}
        """).fetchall()
        assert latest == source, table


@needs_db
def test_tidak_ada_versi_ganda(pipeline):
    _pg, extractor, _ = pipeline
    for table in extractor.tables:
        key = pk(extractor, table)
        dup = extractor.duck.execute(f"""
            SELECT count(*) FROM (SELECT {key}, updated_at FROM raw.{table} GROUP BY ALL HAVING count(*) > 1)
        """).fetchone()[0]
        assert dup == 0, table


@needs_db
def test_raw_menyimpan_riwayat_perubahan(pipeline):
    pg, extractor, _ = pipeline
    for table in ("stock_batch", "member", "sale", "purchase_order", "stock_transfer", "product_price", "product"):
        raw_rows = extractor.duck.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0]
        oltp_rows = pg.execute(f"SELECT count(*) FROM pharmacy.{table}").fetchone()[0]
        assert raw_rows > oltp_rows, table
    # Transaksi void terlihat dua kali: completed lalu voided.
    both = extractor.duck.execute("""
        SELECT count(*) FROM (SELECT sale_id FROM raw.sale GROUP BY sale_id
                               HAVING bool_or(status = 'completed') AND bool_or(status = 'voided'))
    """).fetchone()[0]
    assert both > 0


@needs_db
def test_penjualan_offline_terambil_di_batch_berikutnya(pipeline):
    _pg, extractor, _ = pipeline
    late = extractor.duck.execute("""
        SELECT count(*) FROM raw.sale
         WHERE _extracted_at > date_trunc('day', sold_at AT TIME ZONE 'Asia/Jakarta') + INTERVAL 1 DAY
                                 + INTERVAL 30 MINUTE
    """).fetchone()[0]
    assert late > 0


@needs_db
def test_watermark_sama_dengan_updated_at_terakhir(pipeline):
    pg, extractor, _ = pipeline
    marks = extractor.watermarks()
    for table in extractor.tables:
        assert marks[table] == pg.execute(f"SELECT max(updated_at) FROM pharmacy.{table}").fetchone()[0], table


@needs_db
def test_extract_ulang_tanpa_perubahan_tidak_menambah_baris(pipeline):
    _pg, extractor, _ = pipeline
    before = extractor.run_count()
    assert extractor.run() == []
    assert extractor.run_count() == before + 1


@needs_db
def test_jalan_gagal_tidak_meninggalkan_data_setengah_jadi(pipeline, monkeypatch):
    pg, extractor, _ = pipeline
    pg.execute("UPDATE pharmacy.city SET updated_at = updated_at + interval '1 day' WHERE city_id = 1")
    pg.execute("UPDATE pharmacy.supplier SET updated_at = now() + interval '1 day' WHERE supplier_id = 1")
    raw_city = extractor.duck.execute("SELECT count(*) FROM raw.city").fetchone()[0]
    runs = extractor.run_count()

    original = Extractor._load
    calls = {"n": 0}

    def failing_load(self, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("gagal di tengah jalan (disengaja)")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Extractor, "_load", failing_load)
    with pytest.raises(RuntimeError, match="disengaja"):
        extractor.run()
    monkeypatch.setattr(Extractor, "_load", original)

    assert extractor.duck.execute("SELECT count(*) FROM raw.city").fetchone()[0] == raw_city
    assert extractor.run_count() == runs
    results = {r.table: r.rows for r in extractor.run()}
    assert results == {"city": 1, "supplier": 1}


@needs_db
def test_schema_drift_ditolak(pipeline):
    """Kolom baru di sumber harus menghentikan extract, bukan diam-diam hilang dari raw."""
    pg, _extractor, path = pipeline
    pg.execute("ALTER TABLE pharmacy.city ADD COLUMN island text")
    try:
        with pytest.raises(SchemaDriftError, match="raw.city"):
            Extractor(pg, path)
    finally:
        pg.execute("ALTER TABLE pharmacy.city DROP COLUMN island")
