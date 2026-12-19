# Roadmap

Technical detail: [specs/pharmacy-warehouse.md](specs/pharmacy-warehouse.md).

| Phase | Scope | Status |
| --- | --- | --- |
| 0 | Documentation foundation: spec, first ADRs, roadmap | Done |
| 1 | OLTP: Docker Compose Postgres, DDL for the `pharmacy` schema, ERD | Done |
| 2 | Simulator: master data, simulated clock, sales, POs, batches/FEFO, late data, master changes; pytest invariants | Done |
| 3 | Incremental extract into DuckDB `raw` (`updated_at` watermark) | Done |
| 4 | dbt: staging, intermediate, dimensions (including SCD2 from raw) | Done |
| 5 | dbt: four fact tables, generic and reconciliation tests | Done |
| 6 | Analysis: 10 business questions, OLTP vs. star schema comparison | Done |
| 7 | GitHub Actions CI; deploy dbt docs as a static site | Done |
| 8 | Final README, diagram, portfolio card on vvizh | Done (card live on vvizh, PR imam-db/vvizh#28) |
| 9 | Export for the warehouse.vvizh.com site (contract v1, spec in the vvizh-warehouse repo) | Done |

## Future work (not scheduled)

- Log-based CDC (Debezium) instead of the watermark
- An orchestrator (Dagster) if the pipeline grows
- A lightweight dashboard on top of the marts
