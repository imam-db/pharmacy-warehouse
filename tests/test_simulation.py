"""Invariants of the simulated data (spec §5), checked directly on the OLTP.

Needs an empty Postgres that may be reset: set env PHARMACY_TEST_DSN.
The `pharmacy` schema in that database is dropped and recreated.
"""

from __future__ import annotations

import os
from datetime import date

import pytest

from simulator.config import SimConfig
from simulator.db import connect, reset_schema
from simulator.engine import Simulation

DSN = os.environ.get("PHARMACY_TEST_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PHARMACY_TEST_DSN is not set")

# Small configuration, but every phenomenon is scheduled to appear within its range.
CFG = SimConfig(seed=7, start=date(2025, 1, 1), days=40, price_change_days=(10, 25), reclass_day=20,
                mutation_every_days=10, offline_prob=0.08, void_prob=0.02)

FINGERPRINT_SQL = """
SELECT md5(string_agg(t, '|' ORDER BY t)) FROM (
    SELECT concat_ws(',', sale_line_id, sale_id, batch_id, qty, unit_price, discount_amount, updated_at) AS t
      FROM pharmacy.sale_line
    UNION ALL
    SELECT concat_ws(',', sale_id, member_id, status, sold_at, synced_at, voided_at) FROM pharmacy.sale
    UNION ALL
    SELECT concat_ws(',', stock_batch_id, branch_id, batch_id, qty_on_hand, updated_at) FROM pharmacy.stock_batch
    UNION ALL
    SELECT concat_ws(',', member_id, city_id, tier, deleted_at, updated_at) FROM pharmacy.member
    UNION ALL
    SELECT concat_ws(',', po_id, status, paid_at, updated_at) FROM pharmacy.purchase_order
) x
"""


def _simulate(conn) -> str:
    reset_schema(conn)
    Simulation(CFG, conn, log=None).run()
    return conn.execute(FINGERPRINT_SQL).fetchone()[0]


@pytest.fixture(scope="module")
def db():
    with connect(DSN) as conn:
        first = _simulate(conn)
        second = _simulate(conn)
        yield conn, first, second


def scalar(conn, sql: str):
    return conn.execute(sql).fetchone()[0]


def test_seed_sama_menghasilkan_data_identik(db):
    _conn, first, second = db
    assert first == second


def test_stok_sama_dengan_ledger_pergerakan(db):
    conn, *_ = db
    mismatches = scalar(conn, """
        WITH movement AS (
            SELECT gr.branch_id, grl.batch_id, grl.qty_received AS qty
              FROM pharmacy.goods_receipt_line grl JOIN pharmacy.goods_receipt gr USING (receipt_id)
            UNION ALL
            SELECT t.from_branch_id, l.batch_id, -l.qty
              FROM pharmacy.stock_transfer_line l JOIN pharmacy.stock_transfer t USING (transfer_id)
             WHERE t.status <> 'cancelled'
            UNION ALL
            SELECT t.to_branch_id, l.batch_id, l.qty
              FROM pharmacy.stock_transfer_line l JOIN pharmacy.stock_transfer t USING (transfer_id)
             WHERE t.status = 'received'
            UNION ALL
            SELECT s.branch_id, sl.batch_id, -sl.qty
              FROM pharmacy.sale_line sl JOIN pharmacy.sale s USING (sale_id)
             WHERE s.status = 'completed'
            UNION ALL
            SELECT branch_id, batch_id, qty_delta FROM pharmacy.stock_adjustment
        ), ledger AS (
            SELECT branch_id, batch_id, sum(qty) AS qty FROM movement GROUP BY 1, 2
        )
        SELECT count(*)
          FROM ledger l FULL JOIN pharmacy.stock_batch sb USING (branch_id, batch_id)
         WHERE coalesce(l.qty, 0) <> coalesce(sb.qty_on_hand, 0)
    """)
    assert mismatches == 0


def test_obat_resep_selalu_dengan_resep(db):
    conn, *_ = db
    assert scalar(conn, """
        SELECT count(*)
          FROM pharmacy.sale_line sl
          JOIN pharmacy.sale s USING (sale_id)
          JOIN pharmacy.batch b USING (batch_id)
          JOIN pharmacy.product p USING (product_id)
         WHERE p.requires_prescription AND s.prescription_id IS NULL
    """) == 0
    # Conversely, a prescription is only created when the sale contains a prescription drug.
    assert scalar(conn, """
        SELECT count(*) FROM pharmacy.sale s
         WHERE s.prescription_id IS NOT NULL
           AND NOT EXISTS (SELECT 1 FROM pharmacy.sale_line sl
                             JOIN pharmacy.batch b USING (batch_id)
                             JOIN pharmacy.product p USING (product_id)
                            WHERE sl.sale_id = s.sale_id AND p.requires_prescription)
    """) == 0


def test_total_pembayaran_sama_dengan_total_transaksi(db):
    conn, *_ = db
    assert scalar(conn, """
        WITH line AS (SELECT sale_id, sum(qty * unit_price - discount_amount) AS total
                        FROM pharmacy.sale_line GROUP BY 1),
             pay AS (SELECT sale_id, sum(amount) AS total FROM pharmacy.payment GROUP BY 1)
        SELECT count(*) FROM pharmacy.sale s
          LEFT JOIN line l USING (sale_id) LEFT JOIN pay p USING (sale_id)
         WHERE l.total IS NULL OR p.total IS NULL OR l.total <> p.total
    """) == 0


def test_batch_yang_dijual_belum_kedaluwarsa(db):
    conn, *_ = db
    assert scalar(conn, """
        SELECT count(*) FROM pharmacy.sale_line sl
          JOIN pharmacy.sale s USING (sale_id) JOIN pharmacy.batch b USING (batch_id)
         WHERE b.expiry_date <= (s.sold_at AT TIME ZONE 'Asia/Jakarta')::date
    """) == 0


def test_updated_at_tidak_mendahului_created_at(db):
    conn, *_ = db
    tables = [r[0] for r in conn.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'pharmacy'").fetchall()]
    assert len(tables) == 21
    for table in tables:
        assert scalar(conn, f"SELECT count(*) FROM pharmacy.{table} WHERE updated_at < created_at") == 0, table


def test_semua_fenomena_muncul(db):
    conn, *_ = db
    checks = {
        "sales synced late (> 1 hour)": "SELECT count(*) FROM pharmacy.sale WHERE synced_at > sold_at + interval '1 hour'",
        "voided sales": "SELECT count(*) FROM pharmacy.sale WHERE status = 'voided'",
        "price increases": "SELECT count(*) FROM pharmacy.product_price WHERE valid_to IS NOT NULL",
        "products moved to another category": "SELECT count(*) FROM pharmacy.product WHERE updated_at > created_at",
        "employee transfers": "SELECT count(*) FROM pharmacy.employee WHERE updated_at > created_at",
        "members moved city / changed tier": "SELECT count(*) FROM pharmacy.member WHERE updated_at > created_at AND deleted_at IS NULL",
        "members deleted (soft delete)": "SELECT count(*) FROM pharmacy.member WHERE deleted_at IS NOT NULL",
        "expired batches written off": "SELECT count(*) FROM pharmacy.stock_adjustment WHERE reason = 'expired'",
        "stock count": "SELECT count(*) FROM pharmacy.stock_adjustment WHERE reason = 'opname'",
        "POs received in parts": "SELECT count(*) FROM (SELECT po_id FROM pharmacy.goods_receipt GROUP BY po_id HAVING count(*) > 1) x",
        "POs paid": "SELECT count(*) FROM pharmacy.purchase_order WHERE status = 'paid'",
        "transfers to branches": "SELECT count(*) FROM pharmacy.stock_transfer WHERE status = 'received'",
    }
    missing = [label for label, sql in checks.items() if scalar(conn, sql) == 0]
    assert not missing, f"did not appear: {missing}"


def test_tidak_ada_penjualan_tertahan_di_akhir_simulasi(db):
    """All offline sales are synced before the last day, so the ledger above is complete."""
    conn, *_ = db
    last_day = date.fromordinal(CFG.start.toordinal() + CFG.days - 1)
    assert scalar(conn, "SELECT max((synced_at AT TIME ZONE 'Asia/Jakarta')::date) FROM pharmacy.sale") <= last_day
