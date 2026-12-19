# Spec: Pharmacy Warehouse (OLTP → data warehouse)

Status: **Draft** · Created: 2026-12-17 · Related ADRs: [0001](../adr/0001-stack-postgres-duckdb-dbt.md), [0002](../adr/0002-kimball-dimensional-modelling.md), [0003](../adr/0003-synthetic-data-with-simulated-clock.md), [0004](../adr/0004-append-only-raw-and-scd2-from-raw.md), [0005](../adr/0005-key-and-dimension-range-conventions.md)

## 1. Goal

A data engineering showcase that demonstrates **data modelling and SQL**: from the operational database (OLTP) of a fictional pharmacy chain to a star schema data warehouse that answers real business questions.

What it should show (and what is deliberately made to happen in the data):

- a realistic normalised (3NF) OLTP schema
- data that **changes** over time, so SCD Type 2 means something
- a watermark-based **incremental extract**, not a full refresh
- **late-arriving data** (a branch till that goes offline and syncs later) and **soft deletes**
- three kinds of Kimball fact table: transaction, periodic snapshot, accumulating snapshot
- data quality tests and reconciliation of the warehouse against the source
- analytical SQL (window functions, cohorts, ranking) and an OLTP vs. star schema performance comparison

Non-goals: a complicated BI dashboard, real-time streaming, or a paid stack. Anyone must be able to run everything with Docker and one command.

## 2. Business case

**Apotek Sehat Bersama** (fictional; "Healthy Together Pharmacy"): a chain of 8 pharmacies in 4 cities (Jakarta, Bandung, Surabaya, Yogyakarta) and one central warehouse. It sells prescription and non-prescription medicines, runs a member programme and buys from several suppliers (PBF, pharmaceutical wholesalers).

Pharmacy-specific details that are modelled:

- **Drug classes**: OTC (bebas), limited OTC (bebas terbatas), prescription-only (keras), psychotropic, narcotic. Prescription-only and above require a prescription.
- **Batches and expiry dates**: every goods receipt carries a batch number and expiry. Sales pick batches by **FEFO** (*first expired, first out*).
- **Stock adjustments**: damaged, lost, expired (destroyed), stock-take differences.
- **Stock transfers** between branches and from the central warehouse.
- **Offline POS**: some branches go offline now and then, and their transactions reach the central server several hours to 2 days later.

All product names are generic (e.g. "Paracetamol 500 mg tablet"), with no trade names. Customer data is entirely synthetic.

## 3. Architecture

```
simulator (Python, fixed seed, simulated clock)
        │ INSERT/UPDATE like an application
        ▼
Postgres 16  ── OLTP, schema "pharmacy" (3NF)
        │ incremental extract per table (updated_at watermark)
        ▼
DuckDB  ── raw schema: append-only, every row version + _extracted_at
        │ dbt build
        ▼
DuckDB  ── staging → intermediate → marts (star schema)
        │
        ├── analysis/   SQL for the business questions
        └── dbt docs    static site (lineage, column descriptions)
```

Stack: Postgres 16 (Docker), Python 3.12 + uv, DuckDB, dbt-core + dbt-duckdb, SQLFluff, pytest, GitHub Actions. Rationale in ADR 0001.

## 4. OLTP (Postgres, schema `pharmacy`)

Every table has `created_at` and `updated_at` (filled from the simulated clock). Master tables that can be "deleted" have `deleted_at` (soft delete).

| Table | Contents | Notes |
| --- | --- | --- |
| `city` | cities | |
| `branch` | branches and the central warehouse | `branch_type`: store / warehouse |
| `employee` | pharmacists, assistants, cashiers | `branch_id` can change (transfer) |
| `product_category` | therapeutic categories (analgesic, antibiotic, vitamin, …) | |
| `product` | products | `drug_class`, `requires_prescription`, `unit`; `category_id` can change |
| `product_price` | effective selling price | one active row per product; a price rise = a new row + closing the old one |
| `supplier` | PBF | |
| `member` | loyalty members | city and tier can change; `deleted_at` |
| `purchase_order`, `purchase_order_line` | orders to suppliers | status: draft → ordered → partially_received → received → paid / cancelled |
| `batch` | lot from a supplier | `batch_no`, `expiry_date`, `unit_cost`; one batch can be spread across several branches |
| `goods_receipt`, `goods_receipt_line` | goods receipts | every line refers to the `batch` received |
| `stock_batch` | stock per branch per batch | `qty_on_hand` column is mutable |
| `stock_transfer`, `stock_transfer_line` | transfers between branches | |
| `stock_adjustment` | stock adjustments | `reason`: damaged, lost, expired, opname |
| `prescription` | prescriptions | prescribing doctor (text), prescription date |
| `sale`, `sale_line` | till transactions | `sale_line` refers to `batch` (FEFO; the product is derived from the batch); `sale.synced_at` ≥ `sale.sold_at`; a transaction can be voided (`status = voided`) |
| `payment` | payment per sale | cash, debit, QRIS, e-wallet |

DDL: [`oltp/schema.sql`](../../oltp/schema.sql). ERD and design notes: [`docs/erd-oltp.md`](../erd-oltp.md).

## 5. Simulator

Python, deterministic with `--seed`. It works with a **simulated clock**: it starts at a given date, advances one day at a time, and every `created_at`/`updated_at` is filled from that clock (ADR 0003).

Per simulated day:

1. Sales with a busy-hour pattern, weekday vs. weekend, and seasonality (e.g. cough and cold medicines rise in the rainy season).
2. Some sales use a prescription; prescription-only medicines are always sold with one.
3. Offline tills: a small chance per branch per day; its transactions sync 1–48 hours later (`synced_at`, `updated_at`). Now and then a transaction is voided the next day, so an old row changes and the extract must pick it up again.
4. New members, changes of member city/tier, occasionally a member is deleted (soft delete).
5. Product price rises (several times over the simulation), occasionally a product moves category.
6. Employee transfers between branches.
7. Automatic reorder when stock falls below the reorder point; PO cycles with varying supplier lead times, sometimes late or short-shipped.
8. Batches past expiry are recorded as an `expired` adjustment; now and then damage/loss; monthly stock-take with small differences.
9. Stock transfers from the central warehouse to branches.

Invariants tested (pytest): stock is never negative, FEFO is respected, prescription medicines always have a `prescription_id`, `payment` total = `sale` total, `synced_at ≥ sold_at`.

Default scale: 365 days, about 130 products, about 8,000 members, about 335,000 `sale_line` rows. It can be shrunk for CI (`--days 60`).

### Implementation (phase 2)

- The `simulator/` package (Python, uv). Run: `uv run python -m simulator --days 365 --seed 42 [--reset]`. DSN from `--dsn` or env `PHARMACY_OLTP_DSN`.
- Reference data (cities, branches, suppliers, about 80 generic active ingredients with their variants, name lists) is written by hand in `simulator/catalog.py`, with no fake-data library, so results do not change with library versions.
- One `random.Random(seed)` for all decisions. Row ids are set explicitly by the simulator; identity sequences are aligned at the end.
- Each day is written in one transaction: inserts through `COPY`, updates through `executemany`. Updates that must precede inserts (closing the old price before the new one) are marked specially.
- **Offline tills**: their transactions are held in memory and only written when the till reconnects (`synced_at`), so an extract on the day of the transaction cannot see them yet. Physical stock (`stock_batch`) is already reduced at the time of the transaction. Offline episodes do not start in the last 3 days, so all transactions are synced by the end of the simulation.
- **Demand**: active-ingredient popularity × variant (later variants sell less) × per-branch product affinity (lognormal) × rainy season (November–March) for certain categories. The number of transactions per branch follows branch size and the day (Saturday busy, Sunday quiet).
- **Stock policy**: a branch reorders when stock + goods in transit < 7 days of demand, at least 1 box (10 units); the warehouse orders from suppliers at least 1 carton (100 units); batches with < 30 days to expiry are not shipped to branches. Shelf life: solids 18–36 months, liquids/drops/creams 8–16 months, short-dated batches 3–7 months.
- **Calibration** (seed 42, 365 days): 200k transactions, 335k lines, 82 expiry events (about 0.1% of revenue, the largest from PBF-04, which most often sends short-dated batches), about 900 voids, about 5,400 offline transactions, 81 price rises, 12 employee transfers. Run time about 90 seconds.

## 6. Extract

- One Python script reads each OLTP table with the watermark `updated_at > last_watermark` (kept in the `raw._watermark` table).
- The result is **appended** to `raw.<table>` in DuckDB with the columns `_extracted_at` and `_batch_id`. There is no update or delete in raw (ADR 0004).
- It runs after every simulated day, so raw keeps the row version history like a real daily pipeline.
- The watermark uses `updated_at`, **not** `created_at`/`sold_at`, so late-arriving transactions from offline branches are still picked up.

### Implementation (phase 3)

- The `extract/` package. One run: `uv run python -m extract` (DSN from `PHARMACY_OLTP_DSN`, file from `PHARMACY_DUCKDB_PATH`, default `data/pharmacy.duckdb`). Daily pipeline: `uv run python -m simulator --reset --extract-to data/pharmacy.duckdb`, which runs the extract on every simulated day at 00:30 simulated time (`_extracted_at`).
- **Source consistency**: all tables are read in one Postgres `REPEATABLE READ, READ ONLY` transaction (one snapshot). For each table the upper bound `hi = max(updated_at)` is taken, then the rows in the range `(watermark, hi]`, so rows that arrive while the extract runs are neither missed nor picked up twice.
- **Transport**: `COPY … TO STDOUT (FORMAT csv)` to a temporary file, then DuckDB `read_csv` with explicit column types (no auto-detection). The DuckDB `postgres` extension is not used, so nothing is downloaded at runtime.
- **Atomic**: the inserts into all `raw.<table>`, the `raw._watermark` advance, `raw._extract_log` (one row per table per batch) and `raw._extract_run` (one row per run) are in one DuckDB transaction. A run that fails halfway leaves nothing behind, and the next run re-reads the same range.
- **Raw schema** is created from Postgres `information_schema` (types mapped explicitly). If a source column changes, the extract stops with `SchemaDriftError` and does not adapt silently.
- **Result** (seed 42, 365 days): 366 batches, about 990k row versions in raw. For example `stock_batch` has 168k versions of 11.5k rows, and `sale` has about 970 extra versions because of voids. Extract overhead is about 0.65 seconds per simulated day.
- **Tests** (`tests/test_extract.py`): the latest version per key in raw is exactly equal to the OLTP for all 21 tables (all columns), no duplicate versions, history is kept, offline sales arrive in the next batch, watermark = `max(updated_at)`, re-extracting without changes yields 0 rows, a failure halfway leaves no data, and schema drift is rejected.

## 7. Warehouse (dbt)

### Layers

| Layer | Materialisation | Contents |
| --- | --- | --- |
| `staging/stg_*` | view | renames and simple derived columns, one model per raw table; all versions without duplicates, with `version_no` and `is_latest` (the last version per key) |
| `intermediate/int_*` | view/table | version history (`int_*_versions`), the stock movement ledger, batch cost allocation |
| `marts/` | table / incremental | dimensions and facts |

### Dimensions

| Dimension | Type | Key | Main attributes |
| --- | --- | --- | --- |
| `dim_date` | static | `date_key` (yyyymmdd) | day, week, month, quarter, public holiday, season |
| `dim_branch` | SCD1 | `branch_key` | name, city, type |
| `dim_product` | **SCD2** | `product_key` (surrogate per version) | name, category, drug class, requires prescription, selling price; `valid_from`, `valid_to`, `is_current` |
| `dim_member` | **SCD2** | `member_key` | city, tier, sign-up date, `is_deleted` |
| `dim_employee` | **SCD2** | `employee_key` | role, branch |
| `dim_supplier` | SCD1 | `supplier_key` | name, city |
| `dim_batch` | SCD1 | `batch_key` | batch no., product, supplier, expiry date, cost per unit |
| `dim_sale_profile` | junk | `sale_profile_key` | payment method, with/without prescription, member/non-member, synced late |

SCD2 versions are built from the history in raw (not dbt snapshots), so the warehouse can be rebuilt from scratch with the same result (ADR 0004). Non-member customers use the special member row `-1` ("Bukan member", i.e. not a member). Key and time-range conventions: ADR 0005.

### Dimension implementation (phase 4)

- The dbt project in `warehouse/` (dbt-core 1.12 + dbt-duckdb), run from the repo root: `uv run dbt build --project-dir warehouse --profiles-dir warehouse`. The DuckDB file is the same as the extract target (`PHARMACY_DUCKDB_PATH`, default `data/pharmacy.duckdb`). Resulting schemas: `staging`, `intermediate`, `marts`, `reference` (seed).
- **Staging**: the macro `raw_versions` drops duplicate versions from raw (if the extract repeats a range), then adds `version_no` and `is_latest`.
- **SCD2**: the macro `scd2_ranges` turns a sequence of states into `[valid_from, valid_to)` ranges and collapses consecutive states whose tracked attributes are equal. `int_product_versions` combines two history sources (versions of the `product` row and ranges of `product_price`) with a DuckDB **ASOF JOIN**. Tracked attributes: product (name, category, drug class, requires prescription, price, deleted status), member (city, tier, deleted status), employee (branch, role). Other attributes use the latest value.
- **`dim_batch`** adds `received_date`, `shelf_days_at_receipt` and `is_short_dated` (remaining life < 210 days at receipt) for supplier analysis.
- **`dim_date`**: 2024–2026 with day/month names in Indonesian, weekends, rainy season and 2025 public holidays from the `id_public_holidays` seed.
- **`dim_sale_profile`**: 40 combinations (5 payment methods including `split` × prescription × member × late sync > 1 hour). Its key is built with the macro `sale_profile_key`, which the facts will use too.
- **Tests**: generic `not_null`/`unique`/`accepted_values`/`relationships`. There are two custom generic tests: `unique_combination` and `scd2_valid` (no gaps, no overlaps, exactly one current version). Two singular tests check that the current versions of `dim_product` and `dim_member` equal the latest state in the source.
- **Result** (seed 42, one year): 162 nodes pass. `dim_product` has 221 versions for 134 products (87 extra versions = 81 price rises + 6 reclassifications), `dim_member` 9,647 versions for 8,157 members, `dim_employee` 12 extra versions = 12 transfers.

### Facts and grain

| Fact | Kind | Grain (one row = …) | Measures |
| --- | --- | --- | --- |
| `fct_sales_line` | transaction, incremental | one item in one transaction (`sale_line_id`) | qty, price, discount, net, COGS (from batch cost), margin |
| `fct_stock_daily` | periodic snapshot | one batch at one branch at the end of one day | qty on hand, stock value (cost), days to expiry |
| `fct_purchase_order_line` | accumulating snapshot | one PO line | qty ordered/received, order date, first receipt, complete receipt, payment; lags between stages; late flag |
| `fct_stock_movement` | transaction | one stock movement (receipt, sale, return from void, transfer in/out, adjustment) | signed qty, value |

`fct_sales_line` is joined to the `dim_product`/`dim_member`/`dim_employee` version **in force at `sold_at`**, not the current version. The incremental model uses `_extracted_at` with a 3-day lookback window to catch late data.

### Bus matrix

| Business process | date | branch | product | member | employee | supplier | batch | sale_profile |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| Sales (`fct_sales_line`) | ✓ | ✓ | ✓ | ✓ | ✓ | | ✓ | ✓ |
| Daily stock (`fct_stock_daily`) | ✓ | ✓ | ✓ | | | ✓ | ✓ | |
| Purchasing (`fct_purchase_order_line`) | ✓ | ✓ | ✓ | | | ✓ | | |
| Stock movement (`fct_stock_movement`) | ✓ | ✓ | ✓ | | ✓ | ✓ | ✓ | |

### Fact implementation (phase 5)

- **`fct_sales_line`** (incremental, `delete+insert` on `sale_line_id`). A row is reprocessed if a version of its `sale_line` or `sale` was picked up by an extract after the last run, with a 3-day window from `max(source_extracted_at)`. The reference is extract time, not `sold_at`, so late-arriving offline sales and next-day voids are processed too. Voided transactions stay, with `is_voided`. The payment method is `split` when one transaction has more than one payment. COGS = qty × the cost of the FEFO batch that was actually sold.
- **`fct_stock_movement`** is built from the `int_stock_movements` ledger. A sale reduces stock at `sold_at`, and a void returns it at `voided_at` (`void_return`). Cancelled transfers are not counted; transfers still in transit have only a `transfer_out`. Movements without an employee (transfers) use `employee_key = '-1'`.
- **`fct_stock_daily`** is filled from the version history of `stock_batch` in raw. The end-of-day state of each position's last day is carried forward to the following days until it changes. Only stock > 0 is kept. The snapshot stops at the last complete day before the last extract.
- **`fct_purchase_order_line`**: one row per PO line with the milestones ordered, first received, fully received and paid (role-playing `dim_date`). Milestones that have not happened use the special row `date_key = -1`. Derived measures: lead time, days late against `expected_on`, `is_short_shipped`.
- **Dimension additions**: special rows in `dim_date` (-1 "Belum terjadi", i.e. has not happened) and `dim_employee` (-1 "Tidak tercatat", i.e. not recorded), per ADR 0005.
- **Incremental test**: the var `max_extract_batch` limits the raw batches visible to all staging models (and the horizon of `fct_stock_daily`). Procedure:
  1. `dbt build --full-refresh --vars '{max_extract_batch: 300}'`
  2. `dbt build`, which is an incremental run for the remaining 66 batches
  3. compare the contents of `fct_sales_line` with `dbt build --full-refresh -s fct_sales_line`

  Result (seed 42): 335,466 rows and 0 differing rows. The incremental run processed 63,505 rows.
- **Result** (seed 42, one year): 227 nodes pass.
  - `fct_sales_line`: 335,466 rows, 1,621 void rows, net sales Rp 7.92 billion, gross margin 31.2%.
  - `fct_stock_movement`: 375,265 rows.
  - `fct_stock_daily`: 659,519 rows, year-end stock value Rp 613.5 million.
  - `fct_purchase_order_line`: 1,436 rows. PBF-04 has the longest lead time (4.7 days) and is late most often (31.7%).

## 8. Analysis (`analysis/`)

Each file: the business question, the SQL, a sample result and a sentence or two of findings.

1. Value of stock expiring within 30/60/90 days, per branch.
2. Expiry losses per supplier and category (does any supplier send short-dated batches?).
3. Supplier lead time and the rate of late or short-shipped POs.
4. Margin per category before and after a price rise (uses SCD2).
5. Member retention per sign-up month cohort.
6. RFM segmentation of members.
7. Transfer recommendations: products that sell well at one branch but pile up and near expiry at another.
8. Share of prescription vs. non-prescription sales, and busy hours per branch.
9. Impact of offline tills: what share of sales arrive late, and how much the daily report changes once late data arrives.
10. **OLTP vs. star schema**: the same question written for both, comparing query length and `EXPLAIN ANALYZE`.

### Implementation (phase 6)

- One SQL file per analysis in `analysis/`. Each file may contain several queries; each query starts with a title comment. `analysis/run.py` runs them against DuckDB and writes markdown tables to `analysis/results/` (English number format, at most 40 rows).
- Analysis 10 is in `analysis/10_oltp_vs_star/`: `oltp.sql` (Postgres), `star.sql` (DuckDB) and `compare.py`, which measures time (median of 5 runs), saves the `EXPLAIN ANALYZE` of both sides, and compares results per category. It needs an OLTP filled by a simulation with the same seed as the warehouse.
- Findings are written in `analysis/README.md`. Findings that depend on patterns the simulator does *not* model (price elasticity, delivery seasonality, differences between branches) are stated as noise and not explained with invented reasons.
- Analysis 9 uses the version history in staging, not the marts, to reconstruct what the morning report showed. This is an example of the value of an append-only raw layer.
- Two analysis mistakes were found while checking the results, and are recorded in the findings:
  - Opening-stock POs (December 2024) got mixed into December 2025, because the grouping used the month without the year.
  - The warehouse's sales rate was treated as zero in the transfer recommendation, although the warehouse supplies all stores.

## 9. Testing

- **Simulator**: pytest for the invariants in section 5.
- **dbt generic tests**: `unique`, `not_null`, `relationships`, `accepted_values` on all keys and categorical columns.
- **dbt singular tests**:
  - reconciliation: row count, qty and net of `fct_sales_line` per day × branch × void status = the latest version of `sale_line` in staging (which pytest in turn tests to equal the OLTP in the extract tests)
  - stock: `fct_stock_daily` on the last day = the latest `stock_batch.qty_on_hand`
  - ledger: the cumulative sum of `fct_stock_movement` up to the end of **every day** = `fct_stock_daily` for every branch × batch (two independent sources: transaction rows vs. state history)
  - SCD2: no overlapping or gapped intervals, exactly one `is_current` per natural key
  - the price in `fct_sales_line` = the price in the chosen `dim_product` version (proof that the version join is right)
  - PO milestones are consistent (in time order, received ≤ ordered, paid only if complete)
  - every fact row gets exactly one dimension version: `not_null` + `relationships` on dimension keys, and `unique` on fact keys (a fan-out join would duplicate rows)
- **SQLFluff** for SQL style.
- **CI** (GitHub Actions): Postgres as a service container, 60-day simulation, per-day extract, `dbt build`, pytest, sqlfluff.

### CI implementation (phase 7)

The workflow `.github/workflows/ci.yml` runs on every pull request and every push to `main`. One `build` job runs, in order:

1. `uv sync --locked`
2. SQLFluff over models, tests, macros and analysis
3. the OLTP schema + `oltp/smoke_test.sql` on Postgres 16 (service container)
4. pytest, with a separate `pharmacy_test` database
5. a 60-day simulation with a daily extract
6. `dbt build`
7. the incremental test `scripts/check_incremental.py`, which repeats the phase 5 test automatically: full refresh up to 80% of batches, incremental for the rest, then a row-by-row comparison with a full refresh
8. analyses 1–10
9. `dbt docs generate --static`

The `deploy-docs` job publishes `static_index.html` to GitHub Pages, only from a push to `main`.

The lint decisions are in `.sqlfluff`: DuckDB dialect, jinja templater with dbt builtins (no warehouse connection), lowercase, `cast()` for type conversion. Rules that are switched off are recorded in that file with the reasons.

While setting up CI it turned out that `ntile()` and `order by` on tied values made analysis results change between runs (parallel DuckDB). All analyses now have a tie-breaker.

## 10. Done criteria

- [x] `docker compose up` + one command builds everything from scratch: `uv run python scripts/build_all.py` (Docker Compose itself has not been tried on the development laptop; CI uses the same `postgres:16` image)
- [x] A simulation with the same seed produces an identical warehouse (two 30-day builds from scratch: same marts fingerprint, `build_all.py --fingerprint`)
- [x] All dbt tests and pytest pass in CI ([run 2026-12-18](https://github.com/imam-db/pharmacy-warehouse/actions/runs/50306237874))
- [x] OLTP ERD, star schema diagram, bus matrix and grain statements are in the docs ([erd-oltp](../erd-oltp.md), [star-schema](../star-schema.md), §7)
- [x] The 10 analyses in section 8 are complete with results and findings
- [x] dbt docs are deployed as a static site ([imam-db.github.io/pharmacy-warehouse](https://imam-db.github.io/pharmacy-warehouse/))
- [x] The README explains the project story and its design decisions in ≤ 5 minutes of reading

## 11. Out of scope (for now)

- An orchestrator (Airflow/Dagster): a Makefile and GitHub Actions are enough at this scale
- Log-based CDC (Debezium): noted as future work
- An interactive BI dashboard
