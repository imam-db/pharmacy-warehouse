"""scripts/export_marts.py: only the marts schema leaves, and the source is not touched."""

import duckdb
import pytest

from scripts.export_marts import export_marts, sha256


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "full.duckdb"
    con = duckdb.connect(str(path))
    con.execute("create schema raw; create schema marts; create schema staging")
    con.execute("create table raw.sales as select range as id from range(50)")
    con.execute("create table staging.stg_sales as select * from raw.sales")
    con.execute("create table marts.fct_sales_line as select id, id * 2 as amount from raw.sales")
    con.execute("create table marts.dim_branch as select 1 as branch_key, 'Tebet' as branch_name")
    con.execute("create view marts.v_ignored as select 1 as x")
    con.close()
    return path


def test_only_marts_tables_are_copied(source, tmp_path):
    out = tmp_path / "out" / "pharmacy-marts.duckdb"
    before = sha256(source)
    assert export_marts(source, out) == {"dim_branch": 1, "fct_sales_line": 50}
    assert sha256(source) == before
    con = duckdb.connect(str(out), read_only=True)
    found = con.execute("select table_schema, table_name from information_schema.tables order by 1, 2").fetchall()
    assert found == [("marts", "dim_branch"), ("marts", "fct_sales_line")]
    assert con.execute("select sum(amount) from marts.fct_sales_line").fetchone()[0] == 2450
    con.close()


def test_an_existing_output_is_replaced(source, tmp_path):
    out = tmp_path / "pharmacy-marts.duckdb"
    out.write_bytes(b"stale")
    export_marts(source, out)
    assert duckdb.connect(str(out), read_only=True).execute("select count(*) from marts.dim_branch").fetchone()[0] == 1


def test_bad_inputs_are_refused(source, tmp_path):
    with pytest.raises(FileNotFoundError):
        export_marts(tmp_path / "missing.duckdb", tmp_path / "o.duckdb")
    with pytest.raises(ValueError, match="must not be the source"):
        export_marts(source, source)
    with pytest.raises(ValueError, match="must not be named"):
        export_marts(source, tmp_path / "marts.duckdb")  # the catalog would shadow the schema
