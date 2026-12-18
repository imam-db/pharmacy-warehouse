# Pharmacy Warehouse

Dari database operasional jaringan apotek ke data warehouse star schema: **Postgres (OLTP) → DuckDB + dbt (OLAP)**.

> Status: tahap perancangan. Lihat [spesifikasi](docs/specs/pharmacy-warehouse.md) dan [roadmap](docs/roadmap.md).

## Kasusnya

*Apotek Sehat Bersama* (fiktif): 8 apotek di 4 kota dan satu gudang pusat. Data dihasilkan simulator yang meniru aplikasi kasir dan pembelian selama setahun, lengkap dengan hal-hal yang membuat data engineering menarik:

- harga naik, member pindah kota, apoteker dimutasi → **SCD Type 2**
- kasir cabang offline lalu sinkron belakangan → **late-arriving data**
- obat punya batch dan tanggal kedaluwarsa → stok **FEFO** dan analisis kerugian kedaluwarsa
- extract harian berbasis watermark → **incremental load**

## Yang dibangun

| Lapisan | Isi |
| --- | --- |
| OLTP | Skema 3NF di Postgres: produk, batch, penjualan, resep, PO, transfer, penyesuaian stok |
| Raw | Setiap versi baris yang berubah, append-only di DuckDB |
| Marts | `fct_sales_line`, `fct_stock_daily`, `fct_purchase_order_line`, `fct_stock_movement` + dimensi bersama |
| Analisis | 10 pertanyaan bisnis dalam SQL, termasuk perbandingan OLTP vs. star schema |

## Menjalankan

Saat ini tersedia OLTP, simulator, dan extract ke DuckDB. Butuh Docker dan [uv](https://docs.astral.sh/uv/).

```bash
docker compose up -d                          # Postgres 16 di localhost:5433, skema dibuat otomatis
uv sync
uv run python -m simulator --reset --extract-to data/pharmacy.duckdb   # ±5 menit: 1 tahun data + extract tiap malam
```

Lalu bangun warehouse (staging, versi SCD2, dimensi, fakta) beserta tesnya:

```bash
uv run dbt build --project-dir warehouse --profiles-dir warehouse
```

CI (`.github/workflows/ci.yml`) menjalankan seluruh rantai di atas untuk 60 hari simulasi di setiap pull request: lint SQLFluff, smoke test skema, pytest, `dbt build`, uji incremental vs full refresh, dan analisis. Setiap push ke `main` juga menerbitkan dbt docs ke GitHub Pages.

Analisis bisnis dan temuannya ada di [`analysis/`](analysis/README.md). Untuk menulis ulang hasilnya:

```bash
uv run python analysis/run.py
```

Tanpa `--extract-to` simulator hanya mengisi OLTP (±90 detik). Extract juga bisa dijalankan sendiri seperti job harian: `uv run python -m extract`. Seed yang sama menghasilkan data yang identik; `--reset` mengosongkan OLTP dan file DuckDB sebelum mulai.

Tes:

```bash
uv run pytest                                  # unit test saja
PHARMACY_TEST_DSN=postgresql://pharmacy:pharmacy@localhost:5433/pharmacy uv run pytest   # + tes integrasi (skema di-reset!)
```

Tanpa Docker: arahkan `PHARMACY_OLTP_DSN` ke Postgres 16+ mana pun. ERD ada di [docs/erd-oltp.md](docs/erd-oltp.md).

## Stack

Postgres 16 · DuckDB · dbt-core · Python 3.12 (uv) · pytest · SQLFluff · GitHub Actions

Alasan setiap pilihan ada di [docs/adr/](docs/adr/README.md).
