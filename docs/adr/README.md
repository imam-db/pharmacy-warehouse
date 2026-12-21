# Architecture Decision Records

Notes on **why** big decisions were made. An accepted ADR is not edited; if a decision changes, write a new ADR and mark the old one "Superseded by NNNN". Template: [template.md](template.md).

| No. | Title | Status | Date |
| --- | --- | --- | --- |
| [0001](0001-stack-postgres-duckdb-dbt.md) | Stack: Postgres as OLTP, DuckDB as the warehouse, dbt for transformation | Accepted | 2026-12-17 |
| [0002](0002-kimball-dimensional-modelling.md) | Kimball dimensional modelling (star schema) for the marts layer | Accepted | 2026-12-17 |
| [0003](0003-synthetic-data-with-simulated-clock.md) | Synthetic data from a simulator with a simulated clock and a fixed seed | Accepted | 2026-12-17 |
| [0004](0004-append-only-raw-and-scd2-from-raw.md) | Append-only raw layer, and SCD2 built from the raw history | Accepted | 2026-12-17 |
| [0005](0005-key-and-dimension-range-conventions.md) | Key and dimension time-range conventions | Accepted | 2026-12-17 |
| [0006](0006-english-only.md) | Code, docs and commit messages in English | Accepted | 2026-12-19 |
| [0007](0007-publish-the-marts-as-a-file.md) | Publish the marts as a DuckDB file | Accepted | 2026-12-21 |
