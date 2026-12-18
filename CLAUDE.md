# pharmacy-warehouse

Showcase data engineering: OLTP jaringan apotek fiktif (Postgres) → data warehouse star schema (DuckDB + dbt). Spesifikasi lengkap: `docs/specs/pharmacy-warehouse.md`; status fase: `docs/roadmap.md`.

## Perintah

- `docker compose up -d` — Postgres 16 OLTP di port 5433, `oltp/schema.sql` dijalankan saat volume pertama dibuat (setelah mengubah DDL: `docker compose down -v`)
- `psql … -v ON_ERROR_STOP=1 -f oltp/smoke_test.sql` — smoke test skema (transaksi, di-rollback)
- `uv run python -m simulator [--days N] [--seed S] [--reset] [--extract-to data/pharmacy.duckdb]` — isi OLTP (DSN: `--dsn` atau env `PHARMACY_OLTP_DSN`), opsional extract tiap hari simulasi
- `uv run python -m extract` — satu kali extract incremental ke DuckDB (`PHARMACY_DUCKDB_PATH`, bawaan `data/pharmacy.duckdb`)
- `uv run dbt build --project-dir warehouse --profiles-dir warehouse` — model + tes dbt (jalankan dari root repo; path DuckDB relatif ke root)
- `uv run python scripts/build_all.py [--days N] [--fingerprint]` — semuanya dari nol: simulasi + extract, dbt build, analisis
- `uv run sqlfluff lint warehouse/models warehouse/tests warehouse/macros analysis` — lint SQL (`sqlfluff fix` untuk merapikan); CI gagal bila ada pelanggaran
- `uv run python scripts/check_incremental.py` — uji fct_sales_line incremental vs full refresh (menulis ulang warehouse DuckDB)
- `uv run python analysis/run.py [NN ...]` — jalankan analisis 1–9, tulis `analysis/results/`; analisis 10: `analysis/10_oltp_vs_star/compare.py` (butuh OLTP berisi simulasi seed yang sama)
- `uv run python scripts/export_site.py [--seed S]` — tulis `export/case.json` dan aset untuk situs warehouse.vvizh.com (setelah dbt build dan analisis 1–10; hasil analisis JSON ditulis `analysis/run.py` dan `compare.py`)
- `uv run pytest` — unit test; tes integrasi jalan bila env `PHARMACY_TEST_DSN` di-set (skema di database itu di-reset)
- Laptop pemilik tidak punya Docker, tapi ada Postgres 14 dan 18 lokal di `C:\Program Files\PostgreSQL`. Untuk tes, buat cluster sementara dengan `initdb` di folder temp dan port lain, jangan memakai cluster milik pemilik.

## Struktur

- `simulator/` — Python, menulis ke OLTP dengan jam simulasi dan seed tetap
- `extract/` — extract incremental OLTP → `raw` DuckDB (append-only)
- `oltp/` — DDL Postgres skema `pharmacy`
- `warehouse/` — proyek dbt (staging → intermediate → marts)
- `analysis/` — SQL pertanyaan bisnis beserta hasil dan temuan
- `export/` — ekspor untuk warehouse.vvizh.com (kontrak v1: `case.json`, `results/NN.json`, `assets/`); dibuat skrip, jangan diedit tangan
- `scripts/` — `build_all.py` (satu perintah) dan `check_incremental.py`
- `.github/workflows/ci.yml` — CI dan deploy dbt docs ke GitHub Pages
- `docs/` — spesifikasi, ADR, roadmap, ERD, star schema, diagram arsitektur

## Prinsip

- Semua data sintetis; nama produk generik, tanpa merek dagang.
- Build harus deterministik: seed yang sama → warehouse yang identik.
- Grain setiap fakta ditulis di spesifikasi dan di `schema.yml` model-nya.

## Aturan dokumentasi

- Setiap perubahan yang di-commit memperbarui `CHANGELOG.md` di commit yang sama.
- Keputusan yang sulit diubah dicatat sebagai ADR baru di `docs/adr/` (ADR yang diterima tidak diubah; buat yang baru dan tandai yang lama "Digantikan oleh NNNN").
- Fitur menengah ke atas punya spesifikasi di `docs/specs/` sebelum dikerjakan; status di `docs/roadmap.md`.
- Bahasa dokumen: Indonesia. Peta dokumen: `docs/README.md`.
