"""Penampung tulisan harian ke OLTP: insert lewat COPY, update lewat executemany.

Simulator mengumpulkan semua perubahan satu hari simulasi, lalu menulisnya dalam
satu transaksi. Update dengan kunci yang sama di hari yang sama hanya ditulis
versi terakhirnya, seperti aplikasi yang menyimpan state terakhir sebuah baris.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import psycopg

# Urutan insert mengikuti foreign key.
COLUMNS: dict[str, tuple[str, ...]] = {
    "city": ("city_id", "name", "province", "created_at", "updated_at"),
    "branch": ("branch_id", "code", "name", "branch_type", "city_id", "address", "opened_on", "created_at", "updated_at"),
    "employee": ("employee_id", "branch_id", "full_name", "role", "license_no", "hired_on", "created_at", "updated_at"),
    "product_category": ("category_id", "name", "created_at", "updated_at"),
    "product": ("product_id", "sku", "name", "category_id", "drug_class", "requires_prescription", "dosage_form",
                "strength", "sales_unit", "reorder_point", "reorder_qty", "created_at", "updated_at"),
    "product_price": ("price_id", "product_id", "unit_price", "valid_from", "valid_to", "created_at", "updated_at"),
    "supplier": ("supplier_id", "code", "name", "city_id", "license_no", "typical_lead_days", "created_at", "updated_at"),
    "member": ("member_id", "member_no", "full_name", "phone", "birth_year", "gender", "city_id", "tier",
               "registered_branch_id", "registered_at", "created_at", "updated_at"),
    "purchase_order": ("po_id", "po_no", "supplier_id", "branch_id", "status", "ordered_at", "expected_on",
                       "created_at", "updated_at"),
    "purchase_order_line": ("po_line_id", "po_id", "product_id", "qty_ordered", "unit_cost", "created_at", "updated_at"),
    "batch": ("batch_id", "product_id", "supplier_id", "batch_no", "expiry_date", "unit_cost", "created_at", "updated_at"),
    "goods_receipt": ("receipt_id", "receipt_no", "po_id", "branch_id", "received_at", "received_by",
                      "created_at", "updated_at"),
    "goods_receipt_line": ("receipt_line_id", "receipt_id", "po_line_id", "batch_id", "qty_received",
                           "created_at", "updated_at"),
    "stock_batch": ("stock_batch_id", "branch_id", "batch_id", "qty_on_hand", "created_at", "updated_at"),
    "stock_transfer": ("transfer_id", "transfer_no", "from_branch_id", "to_branch_id", "status", "shipped_at",
                       "received_at", "created_at", "updated_at"),
    "stock_transfer_line": ("transfer_line_id", "transfer_id", "batch_id", "qty", "created_at", "updated_at"),
    "stock_adjustment": ("adjustment_id", "branch_id", "batch_id", "qty_delta", "reason", "adjusted_at",
                         "employee_id", "note", "created_at", "updated_at"),
    "prescription": ("prescription_id", "prescription_no", "branch_id", "member_id", "doctor_name", "issued_on",
                     "received_at", "created_at", "updated_at"),
    "sale": ("sale_id", "sale_no", "branch_id", "cashier_id", "member_id", "prescription_id", "status", "sold_at",
             "synced_at", "voided_at", "created_at", "updated_at"),
    "sale_line": ("sale_line_id", "sale_id", "line_no", "batch_id", "qty", "unit_price", "discount_amount",
                  "created_at", "updated_at"),
    "payment": ("payment_id", "sale_id", "method", "amount", "paid_at", "created_at", "updated_at"),
}

PRIMARY_KEYS: dict[str, str] = {table: cols[0] for table, cols in COLUMNS.items()}


class Writer:
    def __init__(self) -> None:
        self.inserts: dict[str, list[tuple[Any, ...]]] = defaultdict(list)
        self.updates: dict[str, dict[Any, tuple[Any, ...]]] = {}
        self.pre_updates: dict[str, dict[Any, tuple[Any, ...]]] = {}

    def insert(self, table: str, row: tuple[Any, ...]) -> None:
        assert len(row) == len(COLUMNS[table]), (table, row)
        self.inserts[table].append(row)

    def update(self, sql: str, key: Any, params: tuple[Any, ...], before_inserts: bool = False) -> None:
        """Daftarkan UPDATE; panggilan berikutnya dengan (sql, key) yang sama menimpa yang lama.

        before_inserts=True untuk update yang harus terjadi sebelum insert hari yang sama,
        mis. menutup harga lama sebelum harga baru masuk (unique index satu harga aktif).
        Baris yang di-update dengan cara ini harus sudah ada di database dari hari sebelumnya.
        """
        target = self.pre_updates if before_inserts else self.updates
        target.setdefault(sql, {})[key] = params

    def flush(self, conn: psycopg.Connection) -> None:
        with conn.transaction(), conn.cursor() as cur:
            for sql, keyed in self.pre_updates.items():
                cur.executemany(sql, list(keyed.values()))
            for table, cols in COLUMNS.items():
                rows = self.inserts.get(table)
                if not rows:
                    continue
                with cur.copy(f"COPY pharmacy.{table} ({', '.join(cols)}) FROM STDIN") as copy:
                    for row in rows:
                        copy.write_row(row)
            for sql, keyed in self.updates.items():
                cur.executemany(sql, list(keyed.values()))
        self.inserts.clear()
        self.updates.clear()
        self.pre_updates.clear()


def sync_identity_sequences(conn: psycopg.Connection) -> None:
    """Simulator mengisi id secara eksplisit; samakan sequence identity agar insert biasa tetap jalan."""
    with conn.cursor() as cur:
        for table, pk in PRIMARY_KEYS.items():
            cur.execute(
                f"SELECT setval(pg_get_serial_sequence('pharmacy.{table}', '{pk}'),"
                f" (SELECT coalesce(max({pk}), 0) + 1 FROM pharmacy.{table}), false)"
            )
