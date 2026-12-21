# 0007. Publish the marts as a DuckDB file

- Status: Proposed (waits for the owner)
- Date: 2026-12-21

## Context

The warehouse file is never committed; anyone who wants the data rebuilds it, which needs Postgres. So far only aggregates left the repo: analysis results and the site export.

The [pharmacy-sql-agent](https://github.com/imam-db/pharmacy-sql-agent) live demo runs queries against the marts from a container that is built in CI. It cannot rebuild the warehouse there, and it needs exactly the file its evaluation used.

## Decision

- **A file with the `marts` schema only is published as a GitHub release asset**, with its SHA-256 in the release notes. `scripts/export_marts.py` writes it from the full warehouse file.
- **Consumers pin the release tag and the checksum.** A rebuilt warehouse is a new release, never a replaced asset.
- **`raw`, staging and intermediate tables are not published.** They are not needed downstream and make the file several times larger.

## Options considered

- **Commit the file.** About 47 MB of binary in git history, growing with every rebuild.
- **Parquet files, one per table.** Smaller (about 22 MB), but the consumer would have to recreate the schema and its types; a DuckDB file is opened as it is.
- **Let the consumer rebuild the warehouse.** Needs Postgres and several minutes in every image build, for a result that must be identical anyway.

## Consequences

- Row-level data becomes public, not only aggregates. All of it is synthetic (ADR 0003): no real person, product trade name or transaction. Member and employee names are generated.
- The file's bytes are not promised to be identical between builds or DuckDB versions, so the checksum is published with each release and is the thing to pin.
- The file must be opened with a DuckDB version that reads the format of the one that wrote it; the release notes say which wrote it.
- The file must not be named `marts.duckdb`: DuckDB names the catalog after the file and `marts.x` becomes ambiguous. The script refuses that name.
