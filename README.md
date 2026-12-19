# Pharmacy Warehouse

[![CI](https://github.com/imam-db/pharmacy-warehouse/actions/workflows/ci.yml/badge.svg)](https://github.com/imam-db/pharmacy-warehouse/actions/workflows/ci.yml) · [dbt docs](https://imam-db.github.io/pharmacy-warehouse/)

From a pharmacy chain's operational database to a star schema data warehouse: **Postgres (OLTP) → DuckDB + dbt (OLAP)**, with a data simulator, an incremental extract, SCD Type 2, reconciliation tests and 10 business analyses.

![Architecture: simulator → Postgres OLTP → daily extract → DuckDB raw → dbt → star schema with 4 facts and 8 dimensions](docs/architecture.svg)

## The case

*Apotek Sehat Bersama* is a fictional pharmacy chain: 8 pharmacies in 4 cities and one central warehouse. A simulator plays the part of its till and purchasing software for a year. The data is made messy on purpose, the way real data is:

| What happens at the pharmacy | What it asks of data engineering |
| --- | --- |
| Prices rise, products change category, members move city, cashiers move branch | **SCD Type 2**: a sale in March must keep March's price and category |
| A branch till goes offline and its transactions arrive up to two days later | **Late-arriving data**: an incremental model must not miss them |
| A transaction is voided the next day | A fact that changes after it was loaded |
| Medicines have batches and expiry dates and are sold FEFO | Stock per batch, a daily snapshot, expiry losses per supplier |
| POs are received in parts, late, then paid | An accumulating snapshot with milestones that have not happened yet |

One simulated year produces about 200,000 till transactions (335,000 item lines), 8,000 members and 1,400 PO lines. Everything is deterministic from one seed.

## What is built

1. **OLTP** ([`oltp/schema.sql`](oltp/schema.sql), [ERD](docs/erd-oltp.md)). 21 3NF tables in Postgres. Business rules are guarded by constraints, for example prescription-only medicines need a prescription, stock cannot go negative, and a product has only one active price. A smoke test proves the constraints reject bad data.
2. **Simulator** ([`simulator/`](simulator/)). A simulated clock and `random.Random(seed)` make the data reproducible. Sales use FEFO, the warehouse orders from suppliers with a MOQ, and every supplier has its own lateness profile.
3. **Extract** ([`extract/`](extract/)). Runs every night with an `updated_at` watermark from a single `REPEATABLE READ` snapshot. Data is loaded into an append-only DuckDB raw layer, in one transaction per run, with schema drift detection.
4. **dbt warehouse** ([`warehouse/`](warehouse/), [star schema](docs/star-schema.md)). Staging, SCD2 versions built from the raw history, 8 dimensions and 4 facts, one of each kind Kimball describes: sales lines as a transaction fact loaded incrementally, stock movements as a ledger, a daily stock periodic snapshot, and purchase order lines as an accumulating snapshot.
5. **Analysis** ([`analysis/`](analysis/README.md)). Ten business questions in SQL with results and findings, including a direct comparison of OLTP vs. star schema.

## Some findings

- Batches that arrive already short-dated are **32 times as likely** to end up expired (25.8% vs. 0.8%). The supplier that sends them most often also has the highest loss ratio.
- If `dim_product` were SCD1 (latest price only), the year's revenue would be recorded **3.3% too high**.
- The same question on the OLTP and on the star schema gives identical totals, but the OLTP puts **Rp 477 million** of sales in the wrong category because it keeps no reclassification history.
- Data from offline tills revises the morning sales report by **2%** on average, and by up to **26%** on the worst day. This can only be computed because raw keeps every version.

The simulator does not model price elasticity or seasonality in deliveries. Findings that touch on those say so instead of inventing an explanation.

## Design decisions

| Decision | Why | ADR |
| --- | --- | --- |
| Postgres for OLTP, DuckDB + dbt for OLAP | Two engines with different characters, and no warehouse server | [0001](docs/adr/0001-stack-postgres-duckdb-dbt.md) |
| Kimball dimensional modelling | Business questions per process, dimensions shared across them (bus matrix) | [0002](docs/adr/0002-kimball-dimensional-modelling.md) |
| Synthetic data with a simulated clock | Shareable, reproducible, and the phenomena can be controlled | [0003](docs/adr/0003-synthetic-data-with-simulated-clock.md) |
| Append-only raw; SCD2 built from raw, not dbt snapshots | The warehouse can be rebuilt from scratch with the same result | [0004](docs/adr/0004-append-only-raw-and-scd2-from-raw.md) |
| Hash keys, `[valid_from, valid_to)` ranges up to 9999-12-31, effective time = business time | Keys are stable across builds, and late data lands on the right version | [0005](docs/adr/0005-key-and-dimension-range-conventions.md) |
| Code, docs and commit messages in English | A public portfolio repo read by people who may not read Indonesian | [0006](docs/adr/0006-english-only.md) |

## How correctness is tested

- **pytest (24 tests).**
  - Simulator: determinism, stock never negative, prescriptions, expiry.
  - Extract: the latest version in raw equals the OLTP exactly for every column; re-running adds nothing; a failed run leaves no half-written data; schema changes are detected.
- **dbt (189 tests).**
  - Key and relationship tests on every fact and dimension.
  - A custom generic test, `scd2_valid`: no gaps, no overlaps, exactly one current version.
  - Reconciliation tests. For example, the cumulative sum of the stock movement ledger up to the end of **every day** must equal the daily stock snapshot. The two are built from different sources.
- **Incremental = full refresh.** [`scripts/check_incremental.py`](scripts/check_incremental.py) builds the warehouse up to 80% of the batches, runs an incremental build for the rest, then compares it row by row with a full refresh.
- **Reproducible.** Two builds from scratch with the same seed produce identical marts (`scripts/build_all.py --fingerprint`). The analysis results are deterministic too.
- **CI** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)). Runs all of the above, plus SQLFluff and a 60-day simulation, on every pull request. The dbt docs (lineage and a description of every column) are published to [GitHub Pages](https://imam-db.github.io/pharmacy-warehouse/) from `main`.

## Run it

You need [uv](https://docs.astral.sh/uv/) and Postgres 16+, for example through Docker.

```bash
docker compose up -d                       # Postgres 16 on localhost:5433, schema created automatically
uv sync
uv run python scripts/build_all.py         # one-year simulation + nightly extract, dbt build, analysis (about 7 minutes)
```

A quick version like CI's: `--days 60`. Without Docker, point `PHARMACY_OLTP_DSN` at any Postgres. The result is in `data/pharmacy.duckdb`, with the `marts` schema for the star schema and `raw` for every version from the OLTP.

Step by step:

```bash
uv run python -m simulator --reset --extract-to data/pharmacy.duckdb   # OLTP + daily extract
uv run python -m extract                                                # one incremental extract
uv run dbt build --project-dir warehouse --profiles-dir warehouse      # models + tests
uv run dbt docs generate --project-dir warehouse --profiles-dir warehouse && uv run dbt docs serve --project-dir warehouse --profiles-dir warehouse
uv run python analysis/run.py                                           # rewrite analysis/results/
uv run sqlfluff lint warehouse/models warehouse/tests warehouse/macros analysis
uv run pytest                                                           # + PHARMACY_TEST_DSN for integration tests (the schema is reset!)
```

## Repo map

| Folder | Contents |
| --- | --- |
| `oltp/` | Postgres DDL and the constraint smoke test |
| `simulator/` | Catalogue (branches, suppliers, products), the simulation engine, FEFO allocation, the COPY writer |
| `extract/` | Incremental extract into DuckDB raw |
| `warehouse/` | The dbt project: `staging/`, `intermediate/`, `marts/`, macros, a public holiday seed, singular tests |
| `analysis/` | 10 analyses, results in `results/`, findings in `README.md` |
| `scripts/` | `build_all.py` (one command), `check_incremental.py`, `export_site.py` |
| `export/` | Analysis results and a warehouse summary as JSON read by [warehouse.vvizh.com/pharmacy/](https://warehouse.vvizh.com/pharmacy/) (repo [`vvizh-warehouse`](https://github.com/imam-db/vvizh-warehouse)) |
| `docs/` | [Spec](docs/specs/pharmacy-warehouse.md), [ADRs](docs/adr/README.md), [roadmap](docs/roadmap.md), ERD, star schema |

The change history by phase is in the [CHANGELOG](CHANGELOG.md).

## Stack

Postgres 16 · DuckDB · dbt-core + dbt-duckdb · Python 3.12 (uv, psycopg 3) · pytest · SQLFluff · GitHub Actions
