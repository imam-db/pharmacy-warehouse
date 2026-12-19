"""Write export/case.json and export/assets/ for the warehouse.vvizh.com site (contract v1, vvizh-warehouse ADR 0002).

The analysis results (export/results/NN.json) are written by analysis/run.py and analysis/10_oltp_vs_star/compare.py.
This script adds the case identity, warehouse statistics, and the list of marts tables from the dbt manifest, then
checks that all analysis results exist. Run from the repo root after `dbt build` and the analysis:

    uv run python scripts/export_site.py [--seed 42]

The seed is not stored in the warehouse; pass the same seed the simulation used (default: the simulator default).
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
    """Count this project's nodes and collect the meta of every marts model (facts and dimensions)."""
    nodes = [n for n in manifest["nodes"].values() if n["package_name"] == PROJECT]
    counts = {kind: sum(1 for n in nodes if n["resource_type"] == kind) for kind in ("model", "test", "seed")}
    marts = []
    for node in nodes:
        meta = node["config"].get("meta") or {}
        if node["resource_type"] == "model" and meta.get("kind") in ("fact", "dimension"):
            marts.append({"name": node["name"], "schema": node["schema"], **meta})
    if not marts:
        raise SystemExit("manifest has no marts models with meta.kind; run `dbt parse` or `dbt build` first")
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
    parser.add_argument("--seed", type=int, default=SimConfig().seed, help="seed of the simulation that built the warehouse")
    args = parser.parse_args()

    missing = [n for n in ANALYSES if not (jsonout.EXPORT / "results" / f"{n}.json").exists()]
    if missing:
        raise SystemExit(f"analysis results not exported yet: {', '.join(missing)} (run analysis/run.py and compare.py)")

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
    print(f"{path.relative_to(ROOT).as_posix()}: {len(tables)} marts tables, {dbt['models']} models, {dbt['tests']} dbt tests")


if __name__ == "__main__":
    main()
