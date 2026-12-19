# 0001. Stack: Postgres as OLTP, DuckDB as the warehouse, dbt for transformation

- Status: Accepted
- Date: 2026-12-17

## Context

This project is a showcase. Reviewers (recruiters, other engineers) must be able to run it themselves with no cloud account and no cost, ideally with Docker and one command. At the same time the stack should reflect industry practice.

## Decision

- **OLTP**: Postgres 16 in Docker, because it is the most common application database.
- **Warehouse**: DuckDB (a single file), a columnar engine that is fast for analytics and needs no server.
- **Transformation**: dbt-core with the dbt-duckdb adapter, for the model layers, tests, documentation and lineage.
- **Simulator and extract**: Python 3.12 with uv.
- **Quality**: pytest, dbt tests, SQLFluff, run in GitHub Actions.

## Options considered

- **Snowflake / BigQuery**: the most "industry standard", but they need an account and can cost money; reviewers could not re-run the project.
- **Postgres as the warehouse too**: simpler (one engine), but it would not show the difference between row-based OLTP and columnar OLAP, which is a point of the project's story.
- **ClickHouse**: powerful, but needs an extra server and its dialect is further from standard SQL.

## Consequences

- The whole pipeline runs locally and in CI without secrets.
- dbt models are written in SQL that is as portable as possible, so moving to a cloud warehouse later takes a different adapter and a few dialect adjustments.
- DuckDB allows only one writer at a time; that is enough for this project, not for a large team.
