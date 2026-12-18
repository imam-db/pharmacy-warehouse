# Pharmacy Warehouse

[![CI](https://github.com/imam-db/pharmacy-warehouse/actions/workflows/ci.yml/badge.svg)](https://github.com/imam-db/pharmacy-warehouse/actions/workflows/ci.yml) · [dbt docs](https://imam-db.github.io/pharmacy-warehouse/)

Dari database operasional jaringan apotek ke data warehouse star schema: **Postgres (OLTP) → DuckDB + dbt (OLAP)**, lengkap dengan simulator data, extract incremental, SCD Type 2, tes rekonsiliasi, dan 10 analisis bisnis.

![Arsitektur: simulator → Postgres OLTP → extract harian → DuckDB raw → dbt → star schema dengan 4 fakta dan 8 dimensi](docs/architecture.svg)

## Kasusnya

*Apotek Sehat Bersama* adalah jaringan apotek fiktif: 8 apotek di 4 kota dan satu gudang pusat. Simulator meniru aplikasi kasir dan pembelian selama setahun. Data itu sengaja dibuat berantakan seperti data sungguhan:

| Yang terjadi di apotek | Tantangan data engineering-nya |
| --- | --- |
| Harga naik, produk pindah kategori, member pindah kota, kasir dimutasi | **SCD Type 2**: penjualan Maret harus tetap tercatat dengan harga dan kategori Maret |
| Kasir cabang offline, transaksinya baru masuk sampai dua hari kemudian | **Late-arriving data**: model incremental tidak boleh melewatkannya |
| Transaksi dibatalkan keesokan harinya | Fakta yang berubah setelah dimuat |
| Obat punya batch dan tanggal kedaluwarsa, dijual FEFO | Stok per batch, snapshot harian, kerugian kedaluwarsa per supplier |
| PO diterima sebagian, terlambat, lalu dibayar | Accumulating snapshot dengan tonggak yang belum terjadi |

Satu tahun simulasi menghasilkan ±200 ribu transaksi kasir (335 ribu baris item), 8 ribu member, dan 1.400 baris PO. Semuanya deterministik dari satu seed.

## Yang dibangun

1. **OLTP** ([`oltp/schema.sql`](oltp/schema.sql), [ERD](docs/erd-oltp.md)). 21 tabel 3NF di Postgres. Aturan bisnis dijaga constraint, misalnya obat keras wajib resep, stok tidak boleh negatif, dan hanya satu harga aktif per produk. Ada juga smoke test yang membuktikan constraint itu menolak data salah.
2. **Simulator** ([`simulator/`](simulator/)). Jam simulasi dan `random.Random(seed)` membuat data reprodusibel. Penjualan memakai FEFO, gudang memesan ke supplier dengan MOQ, dan setiap supplier punya profil keterlambatan.
3. **Extract** ([`extract/`](extract/)). Berjalan tiap malam dengan watermark `updated_at` dari satu snapshot `REPEATABLE READ`. Data dimuat ke lapisan raw DuckDB yang append-only, dalam satu transaksi per run, dengan deteksi perubahan skema.
4. **Warehouse dbt** ([`warehouse/`](warehouse/), [star schema](docs/star-schema.md)). Terdiri dari staging, versi SCD2 yang dibangun dari riwayat raw, 8 dimensi, dan 4 fakta, yaitu satu dari setiap jenis Kimball: transaction, incremental, periodic snapshot, dan accumulating snapshot.
5. **Analisis** ([`analysis/`](analysis/README.md)). Sepuluh pertanyaan bisnis dalam SQL beserta hasil dan temuannya, termasuk perbandingan langsung OLTP vs star schema.

## Beberapa temuan

- Batch yang sudah berumur pendek saat diterima **32 kali lebih mungkin** berakhir kedaluwarsa (25,8% vs 0,8%). Supplier yang paling sering mengirimnya juga punya rasio kerugian tertinggi.
- Kalau `dim_product` dibuat SCD1 (hanya harga terbaru), pendapatan setahun tercatat **3,3% terlalu tinggi**.
- Pertanyaan yang sama di OLTP dan star schema menghasilkan total yang identik, tapi OLTP salah menempatkan **Rp 477 juta** penjualan ke kategori yang salah karena tidak menyimpan riwayat reklasifikasi.
- Data dari kasir offline membuat laporan penjualan pagi berubah rata-rata **2%**, dan sampai **26%** pada hari terburuk. Angka ini hanya bisa dihitung karena raw menyimpan setiap versi.

Simulator tidak memodelkan elastisitas harga atau musim pada pengiriman. Temuan yang menyentuh hal itu menyebutkannya, alih-alih mengarang penjelasan.

## Keputusan desain

| Keputusan | Kenapa | ADR |
| --- | --- | --- |
| Postgres untuk OLTP, DuckDB + dbt untuk OLAP | Dua mesin yang berbeda sifat, tanpa server warehouse | [0001](docs/adr/0001-stack-postgres-duckdb-dbt.md) |
| Pemodelan dimensional Kimball | Pertanyaan bisnis per proses, dimensi dipakai bersama (bus matrix) | [0002](docs/adr/0002-pemodelan-dimensional-kimball.md) |
| Data sintetis dengan jam simulasi | Bisa dibagikan, reprodusibel, dan fenomenanya bisa dikendalikan | [0003](docs/adr/0003-data-sintetis-dengan-jam-simulasi.md) |
| Raw append-only; SCD2 dibangun dari raw, bukan dbt snapshot | Warehouse bisa dibangun ulang dari nol dengan hasil yang sama | [0004](docs/adr/0004-raw-append-only-dan-scd2-dari-raw.md) |
| Kunci hash, rentang `[valid_from, valid_to)` sampai 9999-12-31, waktu berlaku = waktu bisnis | Kunci stabil antar build, dan data telat jatuh ke versi yang benar | [0005](docs/adr/0005-konvensi-kunci-dan-rentang-dimensi.md) |

## Bagaimana kebenarannya diuji

- **pytest (24 tes).**
  - Simulator: determinisme, stok tidak pernah minus, resep, kedaluwarsa.
  - Extract: versi terbaru di raw sama persis dengan OLTP untuk semua kolom; run ulang tidak menambah apa pun; run yang gagal tidak meninggalkan data separuh; perubahan skema terdeteksi.
- **dbt (189 tes).**
  - Tes kunci dan relasi untuk setiap fakta dan dimensi.
  - Tes generik buatan sendiri, `scd2_valid`: tanpa celah, tanpa tumpang tindih, tepat satu versi aktif.
  - Tes rekonsiliasi. Contohnya, jumlah kumulatif ledger pergerakan stok sampai akhir **setiap hari** harus sama dengan snapshot stok harian. Keduanya dibangun dari sumber yang berbeda.
- **Incremental = full refresh.** [`scripts/check_incremental.py`](scripts/check_incremental.py) membangun warehouse sampai 80% batch, menjalankan incremental untuk sisanya, lalu membandingkannya baris per baris dengan full refresh.
- **Reprodusibel.** Dua build dari nol dengan seed yang sama menghasilkan isi marts yang identik (`scripts/build_all.py --fingerprint`). Hasil analisis juga deterministik.
- **CI** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)). Menjalankan semuanya di atas, ditambah SQLFluff dan simulasi 60 hari, di setiap pull request. dbt docs (lineage dan deskripsi setiap kolom) diterbitkan ke [GitHub Pages](https://imam-db.github.io/pharmacy-warehouse/) dari `main`.

## Menjalankan

Butuh [uv](https://docs.astral.sh/uv/) dan Postgres 16+, misalnya lewat Docker.

```bash
docker compose up -d                       # Postgres 16 di localhost:5433, skema dibuat otomatis
uv sync
uv run python scripts/build_all.py         # simulasi setahun + extract tiap malam, dbt build, analisis (±7 menit)
```

Versi cepat seperti CI: `--days 60`. Tanpa Docker, arahkan `PHARMACY_OLTP_DSN` ke Postgres mana pun. Hasilnya ada di `data/pharmacy.duckdb`, dengan schema `marts` untuk star schema dan `raw` untuk setiap versi dari OLTP.

Langkah satu per satu:

```bash
uv run python -m simulator --reset --extract-to data/pharmacy.duckdb   # OLTP + extract harian
uv run python -m extract                                                # satu extract incremental
uv run dbt build --project-dir warehouse --profiles-dir warehouse      # model + tes
uv run dbt docs generate --project-dir warehouse --profiles-dir warehouse && uv run dbt docs serve --project-dir warehouse --profiles-dir warehouse
uv run python analysis/run.py                                           # tulis ulang analysis/results/
uv run sqlfluff lint warehouse/models warehouse/tests warehouse/macros analysis
uv run pytest                                                           # + PHARMACY_TEST_DSN untuk tes integrasi (skema di-reset!)
```

## Peta repo

| Folder | Isi |
| --- | --- |
| `oltp/` | DDL Postgres dan smoke test constraint |
| `simulator/` | Katalog (cabang, supplier, produk), engine simulasi, alokasi FEFO, writer COPY |
| `extract/` | Extract incremental ke DuckDB raw |
| `warehouse/` | Proyek dbt: `staging/`, `intermediate/`, `marts/`, macro, seed hari libur, tes singular |
| `analysis/` | 10 analisis, hasil di `results/`, temuan di `README.md` |
| `scripts/` | `build_all.py` (satu perintah), `check_incremental.py`, `export_site.py` |
| `export/` | Hasil analisis dan ringkasan warehouse sebagai JSON untuk situs warehouse.vvizh.com (dalam pembuatan, repo `vvizh-warehouse`) |
| `docs/` | [Spesifikasi](docs/specs/pharmacy-warehouse.md), [ADR](docs/adr/README.md), [roadmap](docs/roadmap.md), ERD, star schema |

Riwayat perubahan per fase ada di [CHANGELOG](CHANGELOG.md).

## Stack

Postgres 16 · DuckDB · dbt-core + dbt-duckdb · Python 3.12 (uv, psycopg 3) · pytest · SQLFluff · GitHub Actions
