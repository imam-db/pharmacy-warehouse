"""Tulis export/case.json dan export/assets/ untuk situs warehouse.vvizh.com (kontrak v1, vvizh-warehouse ADR 0002).

Hasil analisis (export/results/NN.json) ditulis oleh analysis/run.py dan analysis/10_oltp_vs_star/compare.py.
Skrip ini menambahkan identitas kasus, statistik warehouse, dan daftar tabel marts dari manifest dbt, lalu memeriksa
bahwa semua hasil analisis ada. Jalankan dari root repo setelah `dbt build` dan analisis:

    uv run python scripts/export_site.py [--seed 42]

Seed tidak tersimpan di warehouse; berikan seed yang sama dengan yang dipakai simulasi (bawaan: bawaan simulator).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis import jsonout  # noqa: E402
from simulator.config import SimConfig  # noqa: E402

MANIFEST = ROOT / "warehouse" / "target" / "manifest.json"
PROJECT = "pharmacy_warehouse"
ASSETS = [ROOT / "docs" / "architecture.svg"]
ANALYSES = [f"{n:02d}" for n in range(1, 11)]

CASE = {
    "slug": "pharmacy",
    "title": "Pharmacy Warehouse",
    "repo_url": "https://github.com/imam-db/pharmacy-warehouse",
    "docs_url": "https://imam-db.github.io/pharmacy-warehouse/",
    "stack": ["Postgres", "Python", "dbt", "DuckDB", "GitHub Actions"],
}


def dbt_summary(manifest: dict) -> tuple[dict, list[dict]]:
    """Hitung node milik proyek ini dan ambil meta setiap model marts (fakta dan dimensi)."""
    nodes = [n for n in manifest["nodes"].values() if n["package_name"] == PROJECT]
    counts = {kind: sum(1 for n in nodes if n["resource_type"] == kind) for kind in ("model", "test", "seed")}
    marts = []
    for node in nodes:
        meta = node["config"].get("meta") or {}
        if node["resource_type"] == "model" and meta.get("kind") in ("fact", "dimension"):
            marts.append({"name": node["name"], "schema": node["schema"], **meta})
    if not marts:
        raise SystemExit("manifest tidak punya model marts dengan meta.kind; jalankan `dbt parse` atau `dbt build` dulu")
    order = {"fact": 0, "dimension": 1}
    marts.sort(key=lambda m: (order[m["kind"]], m["name"]))
    return {"models": counts["model"], "tests": counts["test"], "seeds": counts["seed"]}, marts


def warehouse_summary(con: duckdb.DuckDBPyConnection, marts: list[dict]) -> tuple[dict, list[dict]]:
    tables = []
    for mart in marts:
        rows = con.sql(f'select count(*) from "{mart["schema"]}"."{mart["name"]}"').fetchall()[0][0]
        tables.append({k: v for k, v in mart.items() if k != "schema"} | {"rows": rows})
    start, end = con.sql(
        "select min(d.date_day), max(d.date_day) from marts.fct_sales_line as f join marts.dim_date as d using (date_key)"
    ).fetchall()[0]
    stores, sites = con.sql(
        "select count(*) filter (where branch_type = 'store'), count(*) from marts.dim_branch"
    ).fetchall()[0]
    data = {"period_start": start.isoformat(), "period_end": end.isoformat(), "stores": stores, "branches": sites}
    return data, tables


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=SimConfig().seed, help="seed simulasi yang membangun warehouse")
    args = parser.parse_args()

    missing = [n for n in ANALYSES if not (jsonout.EXPORT / "results" / f"{n}.json").exists()]
    if missing:
        raise SystemExit(f"hasil analisis belum diekspor: {', '.join(missing)} (jalankan analysis/run.py dan compare.py)")

    dbt, marts = dbt_summary(json.loads(MANIFEST.read_text(encoding="utf-8")))
    con = duckdb.connect(os.environ.get("PHARMACY_DUCKDB_PATH", str(ROOT / "data" / "pharmacy.duckdb")), read_only=True)
    data, tables = warehouse_summary(con, marts)

    asset_dir = jsonout.EXPORT / "assets"
    asset_dir.mkdir(parents=True, exist_ok=True)
    for asset in ASSETS:
        shutil.copyfile(asset, asset_dir / asset.name)

    case = {
        "schema_version": jsonout.SCHEMA_VERSION,
        **CASE,
        "data": {"seed": args.seed, **data},
        "dbt": dbt,
        "tables": tables,
        "analyses": ANALYSES,
        "assets": [a.name for a in ASSETS],
    }
    path = jsonout.write(jsonout.EXPORT / "case.json", case)
    print(f"{path.relative_to(ROOT).as_posix()}: {len(tables)} tabel marts, {dbt['models']} model, {dbt['tests']} tes dbt")


if __name__ == "__main__":
    main()
