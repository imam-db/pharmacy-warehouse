"""Export for the warehouse.vvizh.com site: raw values, deterministic JSON, manifest and warehouse summaries."""

from __future__ import annotations

import datetime as dt
import json
import sys
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analysis import jsonout  # noqa: E402
import export_site  # noqa: E402


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        (True, True),
        (7, 7),
        (Decimal("12"), 12),
        (Decimal("25.80"), 25.8),
        (Decimal("NaN"), None),
        (0.1 + 0.2, 0.3),
        (-0.0000001, 0.0),
        (float("inf"), None),
        (dt.date(2025, 1, 2), "2025-01-02"),
        (dt.datetime(2025, 1, 2, 8, 30), "2025-01-02T08:30:00"),
        ("PBF-04", "PBF-04"),
    ],
)
def test_jsonable_keeps_raw_values(value, expected):
    assert jsonout.jsonable(value) == expected


def test_table_from_duckdb_relation():
    rel = duckdb.sql("select 'a' as k, 1.5::decimal(5, 2) as v, 3 as n union all select 'b', 2, 4 order by k")
    out = jsonout.table("judul", rel.columns, rel.types, rel.fetchall())
    assert [c["name"] for c in out["columns"]] == ["k", "v", "n"]
    assert [c["type"].split("(")[0] for c in out["columns"]] == ["VARCHAR", "DECIMAL", "INTEGER"]
    assert out["rows"] == [["a", 1.5, 3], ["b", 2, 4]]


def test_dumps_is_valid_sorted_and_one_row_per_line():
    obj = jsonout.result("02", "contoh", "analysis/02_contoh.sql", [
        {"title": "t", "columns": [{"type": "BIGINT", "name": "x"}], "rows": [[1], [2]]},
    ])
    text = jsonout.dumps(obj)
    assert json.loads(text) == obj
    assert text == jsonout.dumps(json.loads(text))
    assert '    {"name": "x", "type": "BIGINT"}' in text  # scalar objects on one line, sorted keys
    assert "        [1],\n        [2]" in text
    assert text.index('"id"') < text.index('"schema_version"') < text.index('"tables"')


def test_dbt_summary_counts_own_nodes_and_orders_marts():
    def node(name, kind, meta=None, package="pharmacy_warehouse"):
        return {"name": name, "resource_type": kind, "package_name": package, "schema": "marts",
                "config": {"meta": meta or {}}}
    manifest = {"nodes": {
        "a": node("dim_b", "model", {"kind": "dimension", "scd": 2}),
        "b": node("fct_a", "model", {"kind": "fact", "grain": "g"}),
        "c": node("stg_x", "model"),
        "d": node("t1", "test"),
        "e": node("holidays", "seed"),
        "f": node("other", "model", {"kind": "fact"}, package="dbt_utils"),
    }}
    counts, marts = export_site.dbt_summary(manifest)
    assert counts == {"models": 3, "tests": 1, "seeds": 1}
    assert [m["name"] for m in marts] == ["fct_a", "dim_b"]


def test_warehouse_summary_reads_counts_period_and_branches():
    con = duckdb.connect()
    con.sql("create schema marts")
    con.sql("create table marts.dim_date as select 20250101 as date_key, date '2025-01-01' as date_day "
            "union all select 20250105, date '2025-01-05'")
    con.sql("create table marts.fct_sales_line as select 20250101 as date_key union all select 20250105")
    con.sql("create table marts.dim_branch as select 'store' as branch_type union all select 'warehouse'")
    marts = [{"name": "fct_sales_line", "schema": "marts", "kind": "fact"},
             {"name": "dim_branch", "schema": "marts", "kind": "dimension"}]
    data, tables = export_site.warehouse_summary(con, marts)
    assert data == {"period_start": "2025-01-01", "period_end": "2025-01-05", "stores": 1, "branches": 2}
    assert tables == [{"name": "fct_sales_line", "kind": "fact", "rows": 2},
                      {"name": "dim_branch", "kind": "dimension", "rows": 2}]
