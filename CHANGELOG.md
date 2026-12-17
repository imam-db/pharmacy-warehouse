# Changelog

| Tanggal | PR | Perubahan | Spesifikasi / ADR |
| --- | --- | --- | --- |
| 2026-12-17 | – | Fase 3: extract incremental OLTP → DuckDB raw | [spesifikasi §6](docs/specs/pharmacy-warehouse.md#6-extract), [ADR 0004](docs/adr/0004-raw-append-only-dan-scd2-dari-raw.md) |
| 2026-12-17 | – | Fase 2: simulator data apotek + pytest invarian | [spesifikasi §5](docs/specs/pharmacy-warehouse.md#5-simulator), [ADR 0003](docs/adr/0003-data-sintetis-dengan-jam-simulasi.md) |
| 2026-12-17 | – | Fase 1: skema OLTP Postgres, Docker Compose, smoke test, ERD | [spesifikasi §4](docs/specs/pharmacy-warehouse.md#4-oltp-postgres-skema-pharmacy) |
| 2026-12-17 | – | Fondasi dokumen proyek | [spesifikasi](docs/specs/pharmacy-warehouse.md), ADR [0001](docs/adr/0001-stack-postgres-duckdb-dbt.md)–[0004](docs/adr/0004-raw-append-only-dan-scd2-dari-raw.md) |

## 2026-12-17 — Fase 3: extract

### Ditambah

- Paket `extract/` (`uv run python -m extract`): extract incremental berbasis watermark `updated_at` dari satu snapshot Postgres, transport `COPY` CSV, dimuat append-only ke `raw.<tabel>` di DuckDB dengan `_extracted_at` dan `_batch_id`; tabel meta `raw._watermark`, `raw._extract_log`, `raw._extract_run`; satu transaksi DuckDB per jalan; deteksi schema drift.
- Opsi `--extract-to` di simulator: extract dijalankan setiap akhir hari simulasi (00:30 jam simulasi), sehingga raw berisi riwayat versi seperti pipeline harian.
- `tests/test_extract.py`: 10 tes (kesamaan isi raw terbaru vs OLTP untuk 21 tabel, tanpa versi ganda, riwayat, data telat, watermark, idempotensi, atomisitas saat gagal, schema drift).
- Dependensi `duckdb`.

### Diubah

- Spesifikasi §6: detail implementasi dan hasil.

## 2026-12-17 — Fase 2: simulator

### Ditambah

- Paket `simulator/` (`uv run python -m simulator`): mengisi OLTP dengan data satu tahun yang deterministik per seed: penjualan (resep/non-resep, member, diskon tier, pembayaran terpisah), kasir offline dengan sinkron telat, void, FEFO per batch, transfer gudang → cabang, siklus PO (terlambat, kurang kirim, batal, bayar), kedaluwarsa, rusak/hilang, stock opname, kenaikan harga, reklasifikasi produk, mutasi karyawan, perubahan dan penghapusan member.
- Katalog ±130 produk generik dari ±80 zat aktif, 6 supplier dengan profil keandalan berbeda.
- `pyproject.toml` + `uv.lock` (psycopg 3, pytest).
- Tes: unit test alokasi FEFO; tes integrasi (butuh `PHARMACY_TEST_DSN`) untuk determinisme seed, ledger stok = `stock_batch`, obat resep ↔ resep, total pembayaran = total transaksi, tidak menjual batch kedaluwarsa, `updated_at ≥ created_at`, dan munculnya semua fenomena yang dijadwalkan.

### Diubah

- Spesifikasi §5: detail implementasi, kebijakan stok, dan hasil kalibrasi; skala produk disesuaikan menjadi ±130.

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
