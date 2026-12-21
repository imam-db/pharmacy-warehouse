# Changelog

| Date | PR | Change | Spec / ADR |
| --- | --- | --- | --- |
| 2026-12-21 | – | `scripts/export_marts.py`: a DuckDB file with the marts schema only, for downstream readers; ADR 0007. Published as release [`marts-v1`](https://github.com/imam-db/pharmacy-warehouse/releases/tag/marts-v1) | [ADR 0007](docs/adr/0007-publish-the-marts-as-a-file.md) |
| 2026-12-19 | [#3](https://github.com/imam-db/pharmacy-warehouse/pull/3) | Repo translated to English: README, CLAUDE.md, CHANGELOG, spec, ADRs, roadmap, ERD, star schema, analysis findings, code comments and messages | [ADR 0006](docs/adr/0006-english-only.md) |
| 2026-12-18 | – | Pushes to `main` and pull requests trigger CI again; the "Not done yet" note is closed | – |
| 2026-12-18 | [#2](https://github.com/imam-db/pharmacy-warehouse/pull/2) | Phase 9: JSON export for the warehouse.vvizh.com site (contract v1); English meta on the marts models | [site spec §5](https://github.com/imam-db/vvizh-warehouse/blob/main/docs/specs/warehouse-site.md) |
| 2026-12-18 | – | `CLAUDE.md`: Structure section updated (no longer a plan; added `scripts/`, CI, `docs/`) | – |
| 2026-12-18 | – | All done criteria in spec §10 are met: CI passes on GitHub and the dbt docs are deployed | [spec §10](docs/specs/pharmacy-warehouse.md#10-done-criteria) |
| 2026-12-18 | – | Public repo on GitHub; dbt docs also deploy from manual runs on `main`; CI badge and docs link in the README | [spec §9](docs/specs/pharmacy-warehouse.md#9-testing) |
| 2026-12-18 | – | Phase 8: final README, diagram, one-command build, reproducibility proof | [spec §10](docs/specs/pharmacy-warehouse.md#10-done-criteria) |
| 2026-12-17 | – | Phase 7: GitHub Actions CI, SQLFluff, automated incremental test, dbt docs deploy | [spec §9](docs/specs/pharmacy-warehouse.md#9-testing) |
| 2026-12-17 | – | Phase 6: 10 business analyses and the OLTP vs. star schema comparison | [spec §8](docs/specs/pharmacy-warehouse.md#8-analysis-analysis), [findings](analysis/README.md) |
| 2026-12-17 | – | Phase 5: four fact tables and reconciliation tests | [spec §7](docs/specs/pharmacy-warehouse.md#7-warehouse-dbt) |
| 2026-12-17 | – | Phase 4: dbt staging, SCD2 versions, dimensions | [spec §7](docs/specs/pharmacy-warehouse.md#7-warehouse-dbt), [ADR 0005](docs/adr/0005-key-and-dimension-range-conventions.md) |
| 2026-12-17 | – | Phase 3: incremental extract OLTP → DuckDB raw | [spec §6](docs/specs/pharmacy-warehouse.md#6-extract), [ADR 0004](docs/adr/0004-append-only-raw-and-scd2-from-raw.md) |
| 2026-12-17 | – | Phase 2: pharmacy data simulator + pytest invariants | [spec §5](docs/specs/pharmacy-warehouse.md#5-simulator), [ADR 0003](docs/adr/0003-synthetic-data-with-simulated-clock.md) |
| 2026-12-17 | – | Phase 1: Postgres OLTP schema, Docker Compose, smoke test, ERD | [spec §4](docs/specs/pharmacy-warehouse.md#4-oltp-postgres-schema-pharmacy) |
| 2026-12-17 | – | Project documentation foundation | [spec](docs/specs/pharmacy-warehouse.md), ADRs [0001](docs/adr/0001-stack-postgres-duckdb-dbt.md)–[0004](docs/adr/0004-append-only-raw-and-scd2-from-raw.md) |


## 2026-12-19 — English only

### Changed

- All documentation is now in English: `README.md`, `CLAUDE.md`, `CHANGELOG.md`, the spec, the ADRs (decisions unchanged), the roadmap, the ERD, the star schema notes and the findings in `analysis/README.md`. Code comments, log and error messages, dbt descriptions (shown in the dbt docs), SQL comments and CI step names were translated in the same change.
- ADR files were renamed to English slugs (`0002-kimball-dimensional-modelling.md`, `0003-synthetic-data-with-simulated-clock.md`, `0004-append-only-raw-and-scd2-from-raw.md`, `0005-key-and-dimension-range-conventions.md`) and `templat.md` became `template.md`.
- Data values stay Indonesian (product categories, the company name), and SQL file and column names in `analysis/` are unchanged because warehouse.vvizh.com reads them.
- Analysis table titles are English, so `analysis/results/` and `export/results/` were regenerated. Every value is unchanged except the query timings in analysis 10, which change on every run.
- Generated markdown in `analysis/results/` uses English number format (7,919,080,365); it used Indonesian format before. Booleans print as yes/no.

### Fixed

- Analysis 10 listed the two reclassified categories in a random order, because their differences are equally large and the tie was broken by Python's set order. The category name now breaks ties, so `export/results/10.json` is the same on every run.

### Added

- ADR 0006: code, docs and commit messages in English.

## 2026-12-18 — CI triggers again

### Fixed

- Pushes to `main` and pull requests trigger GitHub Actions again. This was first seen in PR #2 ([PR run](https://github.com/imam-db/pharmacy-warehouse/actions/runs/50318434231)) and its merge into `main` ([push run](https://github.com/imam-db/pharmacy-warehouse/actions/runs/50319103133), including the dbt docs deploy). Nothing was changed in the repo; the fix happened on GitHub's side, and the exact cause remains unknown. Manual runs (`gh workflow run ci.yml --ref main`) are no longer needed.

## 2026-12-18 — Phase 9: export for warehouse.vvizh.com

### Added

- `analysis/jsonout.py`: writes analysis results as contract v1 JSON (raw values, sorted keys, one data row per line of text, decimals rounded to 6 digits).
- `analysis/run.py` and `analysis/10_oltp_vs_star/compare.py` write `export/results/NN.json` next to the markdown, from the same queries.
- `scripts/export_site.py`: `export/case.json` (case identity, period and number of branches, number of dbt models and tests, marts tables with grain and row counts) and `export/assets/architecture.svg`.
- `export/` is committed, from the one-year build (seed 42).
- `tests/test_site_export.py`: value conversion, JSON format, manifest and warehouse summary.

### Changed

- The marts models got English `config.meta`: table kind, fact kind, grain, SCD and a summary. It also shows in the dbt docs.
- `scripts/build_all.py` runs analysis 10 and the site export. CI runs the export after the analyses.

## 2026-12-18 — Project complete

### Not done yet

- Pushes to `main` and pull requests did not trigger CI yet (tested with PR #1); only manual runs worked, so the problem is on GitHub's side for this repo. The exact cause is not known yet. The `push` trigger is correct, actionlint is clean, the push came from the owner's account with a normal token, and there is no `[skip ci]` marker. Re-registering the workflow and committing with the GitHub noreply email did not help. GitHub records every push and creates check suites for other apps, but not for GitHub Actions. For now CI is run manually: `gh workflow run ci.yml --ref main`. *(Done since PR #2, see the "CI triggers again" entry.)*

### Changed

- Spec §10: the criteria "tests pass in CI" and "dbt docs deployed" are ticked, with links to the CI run and the docs site. All done criteria are now met.
- Roadmap: phases 7 and 8 are Done.

## 2026-12-18 — Public repo

### Changed

- The repo was published at `github.com/imam-db/pharmacy-warehouse` with GitHub Pages sourced from GitHub Actions. The first CI run (triggered manually on `main`) passed.
- `deploy-docs` now runs for all runs on `main` except pull requests, including manual runs. Before, it ran only for pushes, so manual runs did not publish the docs.
- README: CI badge and a link to the dbt docs on GitHub Pages.

## 2026-12-18 — Phase 8: README and diagram

### Added

- `scripts/build_all.py`: one command for simulation + extract, `dbt build` and analysis; `--fingerprint` prints a fingerprint of the marts contents to prove a reproducible build.
- `docs/star-schema.md`: data flow, star schema diagram (Mermaid) and the grain of each fact.
- `docs/architecture.svg`: architecture diagram for the README and the portfolio card.

### Changed

- `README.md` rewritten: the case, what is built, findings, design decisions, how it is tested, how to run it, repo map.
- Spec §10: the criteria one command, reproducible, diagram and README are ticked; CI and dbt docs wait for the GitHub repo.
- `docs/README.md`: the document map gained the ERD, star schema, diagram and analysis findings.

## 2026-12-17 — Phase 7: CI

### Added

- `.github/workflows/ci.yml`: lint, schema smoke test, pytest, 60-day simulation + extract, `dbt build`, incremental test, analysis, static dbt docs; deploys the docs to GitHub Pages from `main`.
- `scripts/check_incremental.py`: an automated test of incremental vs. full refresh for `fct_sales_line`.
- SQLFluff (`.sqlfluff`, `.sqlfluffignore`) as a dev dependency.

### Changed

- All SQL in `warehouse/` and `analysis/` was tidied to SQLFluff (layout, explicit `inner join`, `cast()`, qualified references). `dbt build` still passes and analysis results are unchanged apart from the order of tied rows.

### Fixed

- Analysis results were not deterministic: `ntile()` in RFM and `order by` on tied values now have a tie-breaker. The RFM findings in `analysis/README.md` were adjusted (At-risk: 21% of members, 27% of revenue).

## 2026-12-17 — Phase 6: analysis

### Added

- `analysis/01`–`09`: analysis SQL on top of the marts (stock near expiry, expiry losses per supplier, supplier performance, margin before/after a price rise, cohort retention, RFM, transfer recommendations, prescriptions and busy hours, impact of offline tills).
- `analysis/10_oltp_vs_star/`: the same question on the Postgres OLTP and the DuckDB star schema, with timing, `EXPLAIN ANALYZE` and a comparison of results.
- `analysis/run.py`: runs the analyses and writes the results to `analysis/results/`.
- `analysis/README.md`: the findings of each analysis, including the limits of synthetic data.

### Changed

- Spec §8: implementation notes; the done criterion "10 analyses" is ticked.

## 2026-12-17 — Phase 5: facts

### Added

- `fct_sales_line` (transaction, incremental on extract time with a 3-day window), `fct_stock_movement` (transaction, from the `int_stock_movements` ledger), `fct_stock_daily` (periodic snapshot from the `stock_batch` history), `fct_purchase_order_line` (accumulating snapshot).
- Singular tests: sales reconciliation against staging, stock movement ledger = daily snapshot for every day, last-day snapshot = source, sales price = `dim_product` version, PO milestone consistency. Relationship tests on all fact keys.
- The var `max_extract_batch` to build the warehouse as if only part of the extracts had run; used to test incremental against full refresh (the result is identical).
- Special rows `date_key = -1` in `dim_date` and `employee_key = '-1'` in `dim_employee`.

### Changed

- `.gitignore`: `warehouse/.user.yml` (dbt's local id) is no longer committed.

## 2026-12-17 — Phase 4: dimensions

### Added

- The dbt project `warehouse/` (dbt-core 1.12, dbt-duckdb) with a local DuckDB profile and schema names used as they are.
- Staging for the 21 raw tables: all versions without duplicates, `version_no`, `is_latest`, with tests for keys, accepted values and relationships.
- Intermediate models `int_product_versions` (ASOF JOIN of product history + prices), `int_member_versions`, `int_employee_versions`.
- Dimensions `dim_product`, `dim_member`, `dim_employee` (SCD2), `dim_branch`, `dim_supplier`, `dim_batch` (SCD1), `dim_date`, `dim_sale_profile` (junk).
- Macros `raw_versions`, `scd2_ranges`, `effective_from`, `to_local`, `date_key`, `version_key`, `sale_profile_key`; generic tests `unique_combination` and `scd2_valid`; two singular tests (current version = source).
- Seed `id_public_holidays` (2025 national holidays).
- ADR 0005: hash surrogate key convention, `[valid_from, valid_to)` ranges ending at 9999-12-31, effective time = business change time.
- Dependencies `dbt-core`, `dbt-duckdb`.

### Changed

- Spec §7: staging uses the `is_latest` flag (not separate `stg_*_latest` models); implementation details and results for the dimensions.

## 2026-12-17 — Phase 3: extract

### Added

- The `extract/` package (`uv run python -m extract`): an incremental extract based on the `updated_at` watermark from one Postgres snapshot, `COPY` CSV transport, loaded append-only into `raw.<table>` in DuckDB with `_extracted_at` and `_batch_id`; meta tables `raw._watermark`, `raw._extract_log`, `raw._extract_run`; one DuckDB transaction per run; schema drift detection.
- The `--extract-to` option in the simulator: the extract runs at the end of every simulated day (00:30 simulated time), so raw holds the version history like a daily pipeline.
- `tests/test_extract.py`: 10 tests (the latest raw contents equal the OLTP for 21 tables, no duplicate versions, history, late data, watermark, idempotency, atomicity on failure, schema drift).
- Dependency `duckdb`.

### Changed

- Spec §6: implementation details and results.

## 2026-12-17 — Phase 2: simulator

### Added

- The `simulator/` package (`uv run python -m simulator`): fills the OLTP with a year of data, deterministic per seed: sales (prescription/non-prescription, members, tier discounts, split payments), offline tills with late sync, voids, FEFO per batch, warehouse → branch transfers, PO cycles (late, short-shipped, cancelled, paid), expiry, damaged/lost, stock-takes, price rises, product reclassification, employee transfers, member changes and deletions.
- A catalogue of about 130 generic products from about 80 active ingredients, 6 suppliers with different reliability profiles.
- `pyproject.toml` + `uv.lock` (psycopg 3, pytest).
- Tests: a unit test of FEFO allocation; integration tests (need `PHARMACY_TEST_DSN`) for seed determinism, stock ledger = `stock_batch`, prescription medicines ↔ prescriptions, payment total = transaction total, no expired batch sold, `updated_at ≥ created_at`, and all scheduled phenomena appearing.

### Changed

- Spec §5: implementation details, stock policy and calibration results; the product scale was adjusted to about 130.

## 2026-12-17 — Phase 1: OLTP schema

### Added

- `oltp/schema.sql`: 21 tables in the `pharmacy` schema (3NF) with business constraints (drug class ↔ requires prescription, one active price per product, non-negative stock, `synced_at ≥ sold_at`, etc.) and `updated_at` indexes for the incremental extract.
- `oltp/smoke_test.sql`: minimal valid data and 9 constraint checks, run in a transaction and then rolled back.
- `docker-compose.yml` (Postgres 16, port 5433) and `.env.example`.
- `docs/erd-oltp.md`: a Mermaid ERD and design notes.
- `.gitignore`, `.gitattributes` (LF for all text files).

### Changed

- Spec §4: the `batch` table was split from `stock_batch`; `sale_line` refers to `batch`; a `sale` can be voided. Simulator §5 now mentions voids too.

## 2026-12-17 — Documentation foundation

### Added

- The project spec: the pharmacy chain business case, OLTP schema, simulator, incremental extract, star schema (dimensions, facts, grain, bus matrix), analysis, testing, done criteria.
- ADRs 0001–0004: Postgres/DuckDB/dbt stack, Kimball modelling, synthetic data with a simulated clock, append-only raw and SCD2 from raw.
- Roadmap by phase, document map, the project's `CLAUDE.md`, README.
