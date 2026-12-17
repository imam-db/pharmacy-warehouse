# pharmacy-warehouse

Showcase data engineering: OLTP jaringan apotek fiktif (Postgres) → data warehouse star schema (DuckDB + dbt). Spesifikasi lengkap: `docs/specs/pharmacy-warehouse.md`; status fase: `docs/roadmap.md`.

## Struktur (rencana)

- `simulator/` — Python, menulis ke OLTP dengan jam simulasi dan seed tetap
- `extract/` — extract incremental OLTP → `raw` DuckDB (append-only)
- `oltp/` — DDL Postgres skema `pharmacy`
- `warehouse/` — proyek dbt (staging → intermediate → marts)
- `analysis/` — SQL pertanyaan bisnis beserta hasil dan temuan

## Prinsip

- Semua data sintetis; nama produk generik, tanpa merek dagang.
- Build harus deterministik: seed yang sama → warehouse yang identik.
- Grain setiap fakta ditulis di spesifikasi dan di `schema.yml` model-nya.

## Aturan dokumentasi

- Setiap perubahan yang di-commit memperbarui `CHANGELOG.md` di commit yang sama.
- Keputusan yang sulit diubah dicatat sebagai ADR baru di `docs/adr/` (ADR yang diterima tidak diubah; buat yang baru dan tandai yang lama "Digantikan oleh NNNN").
- Fitur menengah ke atas punya spesifikasi di `docs/specs/` sebelum dikerjakan; status di `docs/roadmap.md`.
- Bahasa dokumen: Indonesia. Peta dokumen: `docs/README.md`.
