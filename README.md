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

Saat ini tersedia lapisan OLTP:

```bash
docker compose up -d          # Postgres 16 di localhost:5433, skema dibuat otomatis
docker compose exec -T oltp psql -U pharmacy -d pharmacy -v ON_ERROR_STOP=1 < oltp/smoke_test.sql
```

Tanpa Docker: jalankan `oltp/schema.sql` lalu `oltp/smoke_test.sql` dengan `psql` ke Postgres 16+ mana pun. ERD ada di [docs/erd-oltp.md](docs/erd-oltp.md).

## Stack

Postgres 16 · DuckDB · dbt-core · Python 3.12 (uv) · pytest · SQLFluff · GitHub Actions

Alasan setiap pilihan ada di [docs/adr/](docs/adr/README.md).
