# Changelog

| Tanggal | PR | Perubahan | Spesifikasi / ADR |
| --- | --- | --- | --- |
| 2026-12-18 | – | Push ke `main` dan pull request kembali memicu CI; catatan "Belum beres" ditutup | – |
| 2026-12-18 | [#2](https://github.com/imam-db/pharmacy-warehouse/pull/2) | Fase 9: ekspor JSON untuk situs warehouse.vvizh.com (kontrak v1); meta Inggris di model marts | [spesifikasi situs §5](https://github.com/imam-db/vvizh-warehouse/blob/main/docs/specs/warehouse-site.md) |
| 2026-12-18 | – | `CLAUDE.md`: bagian Struktur diperbarui (bukan rencana lagi; tambah `scripts/`, CI, `docs/`) | – |
| 2026-12-18 | – | Semua kriteria selesai di spesifikasi §10 terpenuhi: CI lulus di GitHub dan dbt docs ter-deploy | [spesifikasi §10](docs/specs/pharmacy-warehouse.md#10-kriteria-selesai) |
| 2026-12-18 | – | Repo publik di GitHub; deploy dbt docs juga dari run manual di `main`; badge CI dan link docs di README | [spesifikasi §9](docs/specs/pharmacy-warehouse.md#9-pengujian) |
| 2026-12-18 | – | Fase 8: README akhir, diagram, satu perintah build, bukti reprodusibel | [spesifikasi §10](docs/specs/pharmacy-warehouse.md#10-kriteria-selesai) |
| 2026-12-17 | – | Fase 7: CI GitHub Actions, SQLFluff, uji incremental otomatis, deploy dbt docs | [spesifikasi §9](docs/specs/pharmacy-warehouse.md#9-pengujian) |
| 2026-12-17 | – | Fase 6: 10 analisis bisnis dan perbandingan OLTP vs star schema | [spesifikasi §8](docs/specs/pharmacy-warehouse.md#8-analisis-analysis), [temuan](analysis/README.md) |
| 2026-12-17 | – | Fase 5: empat tabel fakta dan tes rekonsiliasi | [spesifikasi §7](docs/specs/pharmacy-warehouse.md#7-warehouse-dbt) |
| 2026-12-17 | – | Fase 4: dbt staging, versi SCD2, dimensi | [spesifikasi §7](docs/specs/pharmacy-warehouse.md#7-warehouse-dbt), [ADR 0005](docs/adr/0005-konvensi-kunci-dan-rentang-dimensi.md) |
| 2026-12-17 | – | Fase 3: extract incremental OLTP → DuckDB raw | [spesifikasi §6](docs/specs/pharmacy-warehouse.md#6-extract), [ADR 0004](docs/adr/0004-raw-append-only-dan-scd2-dari-raw.md) |
| 2026-12-17 | – | Fase 2: simulator data apotek + pytest invarian | [spesifikasi §5](docs/specs/pharmacy-warehouse.md#5-simulator), [ADR 0003](docs/adr/0003-data-sintetis-dengan-jam-simulasi.md) |
| 2026-12-17 | – | Fase 1: skema OLTP Postgres, Docker Compose, smoke test, ERD | [spesifikasi §4](docs/specs/pharmacy-warehouse.md#4-oltp-postgres-skema-pharmacy) |
| 2026-12-17 | – | Fondasi dokumen proyek | [spesifikasi](docs/specs/pharmacy-warehouse.md), ADR [0001](docs/adr/0001-stack-postgres-duckdb-dbt.md)–[0004](docs/adr/0004-raw-append-only-dan-scd2-dari-raw.md) |


## 2026-12-18 — CI terpicu lagi

### Diperbaiki

- Push ke `main` dan pull request kembali memicu GitHub Actions. Ini terlihat pertama kali di PR #2 ([run PR](https://github.com/imam-db/pharmacy-warehouse/actions/runs/50318434231)) dan merge-nya ke `main` ([run push](https://github.com/imam-db/pharmacy-warehouse/actions/runs/50319103133), termasuk deploy dbt docs). Tidak ada yang diubah di repo; perbaikannya terjadi di sisi GitHub, dan penyebab pastinya tetap tidak diketahui. Run manual (`gh workflow run ci.yml --ref main`) tidak lagi diperlukan.

## 2026-12-18 — Fase 9: ekspor untuk warehouse.vvizh.com

### Ditambah

- `analysis/jsonout.py`: menulis hasil analisis sebagai JSON kontrak v1 (nilai mentah, kunci terurut, satu baris data per baris teks, desimal dibulatkan 6 angka).
- `analysis/run.py` dan `analysis/10_oltp_vs_star/compare.py` menulis `export/results/NN.json` di samping markdown, dari query yang sama.
- `scripts/export_site.py`: `export/case.json` (identitas kasus, periode dan jumlah cabang, jumlah model dan tes dbt, tabel marts dengan grain dan jumlah baris) dan `export/assets/architecture.svg`.
- `export/` di-commit, dari build setahun (seed 42).
- `tests/test_site_export.py`: konversi nilai, format JSON, ringkasan manifest dan warehouse.

### Diubah

- Model marts mendapat `config.meta` berbahasa Inggris: jenis tabel, jenis fakta, grain, SCD, dan ringkasan. Ikut tampil di dbt docs.
- `scripts/build_all.py` menjalankan analisis 10 dan ekspor situs. CI menjalankan ekspor setelah analisis.

## 2026-12-18 — Proyek selesai

### Belum beres

- Push ke `main` dan pull request belum memicu CI (diuji dengan PR #1); hanya run manual yang jalan, jadi masalahnya ada di sisi GitHub untuk repo ini. Penyebab pastinya belum diketahui. Pemicu `push` benar, actionlint bersih, push datang dari akun pemilik dengan token biasa, dan tidak ada penanda `[skip ci]`. Mendaftarkan ulang workflow dan commit dengan email noreply GitHub tidak membantu. GitHub mencatat setiap push dan membuat check suite untuk aplikasi lain, tapi tidak untuk GitHub Actions. Sementara ini CI dijalankan manual: `gh workflow run ci.yml --ref main`. *(Beres sejak PR #2, lihat entri "CI terpicu lagi".)*

### Diubah

- Spesifikasi §10: kriteria "tes lulus di CI" dan "dbt docs ter-deploy" dicentang, dengan tautan ke run CI dan situs docs. Semua kriteria selesai kini terpenuhi.
- Roadmap: fase 7 dan 8 berstatus Selesai.

## 2026-12-18 — Repo publik

### Diubah

- Repo dipublikasikan di `github.com/imam-db/pharmacy-warehouse` dengan GitHub Pages bersumber GitHub Actions. Run CI pertama (dipicu manual di `main`) lulus.
- `deploy-docs` sekarang berjalan untuk semua run di `main` kecuali pull request, termasuk run manual. Sebelumnya hanya untuk push, sehingga run manual tidak menerbitkan docs.
- README: badge CI dan link ke dbt docs di GitHub Pages.

## 2026-12-18 — Fase 8: README dan diagram

### Ditambah

- `scripts/build_all.py`: satu perintah untuk simulasi + extract, `dbt build`, dan analisis; `--fingerprint` mencetak sidik jari isi marts untuk membuktikan build yang reprodusibel.
- `docs/star-schema.md`: alur data, diagram star schema (Mermaid), dan grain setiap fakta.
- `docs/architecture.svg`: diagram arsitektur untuk README dan kartu portfolio.

### Diubah

- `README.md` ditulis ulang: kasus, yang dibangun, temuan, keputusan desain, cara pengujian, cara menjalankan, peta repo.
- Spesifikasi §10: kriteria satu perintah, reprodusibel, diagram, dan README dicentang; CI dan dbt docs menunggu repo GitHub.
- `docs/README.md`: peta dokumen ditambah ERD, star schema, diagram, dan temuan analisis.

## 2026-12-17 — Fase 7: CI

### Ditambah

- `.github/workflows/ci.yml`: lint, smoke test skema, pytest, simulasi 60 hari + extract, `dbt build`, uji incremental, analisis, dbt docs statis; deploy docs ke GitHub Pages dari `main`.
- `scripts/check_incremental.py`: uji otomatis `fct_sales_line` incremental vs full refresh.
- SQLFluff (`.sqlfluff`, `.sqlfluffignore`) sebagai dependensi dev.

### Diubah

- Semua SQL di `warehouse/` dan `analysis/` dirapikan sesuai SQLFluff (tata letak, `inner join` eksplisit, `cast()`, referensi berkualifikasi). `dbt build` tetap lulus dan hasil analisis tidak berubah selain urutan baris yang seri.

### Diperbaiki

- Hasil analisis tidak deterministik: `ntile()` di RFM dan `order by` atas nilai seri sekarang punya pemecah seri. Temuan RFM di `analysis/README.md` disesuaikan (Berisiko hilang 21% member, 27% pendapatan).

## 2026-12-17 — Fase 6: analisis

### Ditambah

- `analysis/01`–`09`: SQL analisis di atas marts (stok mendekati kedaluwarsa, kerugian kedaluwarsa per supplier, kinerja supplier, margin sebelum/sesudah kenaikan harga, retensi kohort, RFM, rekomendasi transfer, resep dan jam sibuk, dampak kasir offline).
- `analysis/10_oltp_vs_star/`: pertanyaan yang sama di OLTP Postgres dan star schema DuckDB, dengan pengukuran waktu, `EXPLAIN ANALYZE`, dan perbandingan hasil.
- `analysis/run.py`: menjalankan analisis dan menulis hasil ke `analysis/results/`.
- `analysis/README.md`: temuan setiap analisis, termasuk batas data sintetis.

### Diubah

- Spesifikasi §8: catatan implementasi; kriteria selesai "10 analisis" dicentang.

## 2026-12-17 — Fase 5: fakta

### Ditambah

- `fct_sales_line` (transaction, incremental berdasarkan waktu extract dengan jendela 3 hari), `fct_stock_movement` (transaction, dari ledger `int_stock_movements`), `fct_stock_daily` (periodic snapshot dari riwayat `stock_batch`), `fct_purchase_order_line` (accumulating snapshot).
- Tes singular: rekonsiliasi penjualan dengan staging, ledger pergerakan stok = snapshot harian untuk setiap hari, snapshot hari terakhir = sumber, harga penjualan = versi `dim_product`, konsistensi tonggak PO. Tes relasi semua kunci fakta.
- Var `max_extract_batch` untuk membangun warehouse seolah-olah hanya sebagian extract yang sudah jalan; dipakai untuk menguji incremental terhadap full refresh (hasilnya identik).
- Baris khusus `date_key = -1` di `dim_date` dan `employee_key = '-1'` di `dim_employee`.

### Diubah

- `.gitignore`: `warehouse/.user.yml` (id lokal dbt) tidak di-commit lagi.

## 2026-12-17 — Fase 4: dimensi

### Ditambah

- Proyek dbt `warehouse/` (dbt-core 1.12, dbt-duckdb) dengan profil DuckDB lokal dan nama schema apa adanya.
- Staging untuk 21 tabel raw: semua versi tanpa duplikat, `version_no`, `is_latest`, beserta tes kunci, nilai yang diterima, dan relasi.
- Intermediate `int_product_versions` (ASOF JOIN riwayat produk + harga), `int_member_versions`, `int_employee_versions`.
- Dimensi `dim_product`, `dim_member`, `dim_employee` (SCD2), `dim_branch`, `dim_supplier`, `dim_batch` (SCD1), `dim_date`, `dim_sale_profile` (junk).
- Macro `raw_versions`, `scd2_ranges`, `effective_from`, `to_local`, `date_key`, `version_key`, `sale_profile_key`; tes generik `unique_combination` dan `scd2_valid`; dua tes singular (versi aktif = sumber).
- Seed `id_public_holidays` (libur nasional 2025).
- ADR 0005: konvensi surrogate key hash, rentang `[valid_from, valid_to)` dengan akhir 9999-12-31, waktu berlaku = waktu perubahan bisnis.
- Dependensi `dbt-core`, `dbt-duckdb`.

### Diubah

- Spesifikasi §7: staging memakai flag `is_latest` (bukan model `stg_*_latest` terpisah); detail implementasi dimensi dan hasilnya.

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
