# Changelog

| Tanggal | PR | Perubahan | Spesifikasi / ADR |
| --- | --- | --- | --- |
| 2026-12-17 | – | Fase 1: skema OLTP Postgres, Docker Compose, smoke test, ERD | [spesifikasi §4](docs/specs/pharmacy-warehouse.md#4-oltp-postgres-skema-pharmacy) |
| 2026-12-17 | – | Fondasi dokumen proyek | [spesifikasi](docs/specs/pharmacy-warehouse.md), ADR [0001](docs/adr/0001-stack-postgres-duckdb-dbt.md)–[0004](docs/adr/0004-raw-append-only-dan-scd2-dari-raw.md) |

## 2026-12-17 — Fase 1: skema OLTP

### Ditambah

- `oltp/schema.sql`: 21 tabel skema `pharmacy` (3NF) dengan constraint bisnis (golongan obat ↔ wajib resep, satu harga aktif per produk, stok tidak negatif, `synced_at ≥ sold_at`, dll.) serta indeks `updated_at` untuk extract incremental.
- `oltp/smoke_test.sql`: data minimal valid dan 9 pengecekan constraint, dijalankan dalam transaksi lalu di-rollback.
- `docker-compose.yml` (Postgres 16, port 5433) dan `.env.example`.
- `docs/erd-oltp.md`: ERD Mermaid dan catatan desain.
- `.gitignore`, `.gitattributes` (LF untuk semua file teks).

### Diubah

- Spesifikasi §4: tabel `batch` dipisah dari `stock_batch`; `sale_line` merujuk `batch`; `sale` bisa di-void. Simulator §5 ikut menyebut void.

## 2026-12-17 — Fondasi dokumen

### Ditambah

- Spesifikasi proyek: kasus bisnis jaringan apotek, skema OLTP, simulator, extract incremental, star schema (dimensi, fakta, grain, bus matrix), analisis, pengujian, kriteria selesai.
- ADR 0001–0004: stack Postgres/DuckDB/dbt, pemodelan Kimball, data sintetis dengan jam simulasi, raw append-only dan SCD2 dari raw.
- Roadmap per fase, peta dokumen, `CLAUDE.md` proyek, README.
