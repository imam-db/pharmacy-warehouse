# Spesifikasi: Pharmacy Warehouse (OLTP → data warehouse)

Status: **Draf** · Dibuat: 2026-12-17 · ADR terkait: [0001](../adr/0001-stack-postgres-duckdb-dbt.md), [0002](../adr/0002-pemodelan-dimensional-kimball.md), [0003](../adr/0003-data-sintetis-dengan-jam-simulasi.md), [0004](../adr/0004-raw-append-only-dan-scd2-dari-raw.md), [0005](../adr/0005-konvensi-kunci-dan-rentang-dimensi.md)

## 1. Tujuan

Proyek showcase data engineering yang menunjukkan **pemodelan data dan SQL**: dari database operasional (OLTP) jaringan apotek fiktif sampai data warehouse berbentuk star schema yang menjawab pertanyaan bisnis nyata.

Yang ingin ditunjukkan (dan sengaja dibuat terjadi di data):

- skema OLTP ternormalisasi (3NF) yang realistis
- data yang **berubah** dari waktu ke waktu, sehingga SCD Type 2 punya arti
- **incremental extract** berbasis watermark, bukan full refresh
- **late-arriving data** (kasir cabang yang offline lalu sinkron belakangan) dan **soft delete**
- tiga jenis tabel fakta Kimball: transaction, periodic snapshot, accumulating snapshot
- pengujian kualitas data dan rekonsiliasi warehouse terhadap sumber
- SQL analitik (window function, kohort, ranking) dan perbandingan kinerja OLTP vs. star schema

Bukan tujuan: dashboard BI yang rumit, streaming real-time, atau stack berbayar. Semua harus bisa dijalankan siapa saja dengan Docker dan satu perintah.

## 2. Kasus bisnis

**Apotek Sehat Bersama** (fiktif): jaringan 8 apotek di 4 kota (Jakarta, Bandung, Surabaya, Yogyakarta), satu gudang pusat. Menjual obat resep dan non-resep, punya program member, membeli dari beberapa supplier (PBF).

Detail khas apotek yang dimodelkan:

- **Golongan obat**: bebas, bebas terbatas, keras, psikotropika, narkotika. Obat keras ke atas wajib resep.
- **Batch dan tanggal kedaluwarsa**: setiap penerimaan barang membawa nomor batch dan expiry. Penjualan mengambil batch dengan **FEFO** (*first expired, first out*).
- **Penyesuaian stok**: rusak, hilang, kedaluwarsa (dimusnahkan), selisih stock opname.
- **Transfer stok** antar cabang dan dari gudang pusat.
- **POS offline**: sebagian cabang kadang offline, transaksinya baru masuk ke server pusat beberapa jam sampai 2 hari kemudian.

Semua nama produk memakai nama generik (mis. "Paracetamol 500 mg tablet"), tanpa merek dagang. Data pelanggan sepenuhnya sintetis.

## 3. Arsitektur

```
simulator (Python, seed tetap, jam simulasi)
        │ INSERT/UPDATE seperti aplikasi
        ▼
Postgres 16  ── OLTP, skema "pharmacy" (3NF)
        │ extract incremental per tabel (watermark updated_at)
        ▼
DuckDB  ── schema raw: append-only, setiap versi baris + _extracted_at
        │ dbt build
        ▼
DuckDB  ── staging → intermediate → marts (star schema)
        │
        ├── analysis/   SQL pertanyaan bisnis
        └── dbt docs    situs statis (lineage, deskripsi kolom)
```

Stack: Postgres 16 (Docker), Python 3.12 + uv, DuckDB, dbt-core + dbt-duckdb, SQLFluff, pytest, GitHub Actions. Alasan di ADR 0001.

## 4. OLTP (Postgres, skema `pharmacy`)

Semua tabel punya `created_at` dan `updated_at` (diisi dari jam simulasi). Tabel master yang bisa "dihapus" punya `deleted_at` (soft delete).

| Tabel | Isi | Catatan |
| --- | --- | --- |
| `city` | kota | |
| `branch` | cabang dan gudang pusat | `branch_type`: store / warehouse |
| `employee` | apoteker, asisten, kasir | `branch_id` bisa berubah (mutasi) |
| `product_category` | kategori terapi (analgesik, antibiotik, vitamin, …) | |
| `product` | produk | `drug_class` (golongan), `requires_prescription`, `unit`, `category_id` bisa berubah |
| `product_price` | harga jual berlaku | satu baris aktif per produk; kenaikan harga = baris baru + menutup yang lama |
| `supplier` | PBF | |
| `member` | pelanggan member | kota dan tier bisa berubah; `deleted_at` |
| `purchase_order`, `purchase_order_line` | pesanan ke supplier | status: draft → ordered → partially_received → received → paid / cancelled |
| `batch` | lot dari supplier | `batch_no`, `expiry_date`, `unit_cost`; satu batch bisa tersebar di beberapa cabang |
| `goods_receipt`, `goods_receipt_line` | penerimaan barang | setiap baris merujuk `batch` yang diterima |
| `stock_batch` | stok per cabang per batch | kolom `qty_on_hand` mutable |
| `stock_transfer`, `stock_transfer_line` | transfer antar cabang | |
| `stock_adjustment` | penyesuaian stok | `reason`: damaged, lost, expired, opname |
| `prescription` | resep | dokter penulis (teks), tanggal resep |
| `sale`, `sale_line` | transaksi kasir | `sale_line` merujuk `batch` (FEFO; produk diturunkan dari batch); `sale.synced_at` ≥ `sale.sold_at`; transaksi bisa dibatalkan (`status = voided`) |
| `payment` | pembayaran per sale | tunai, debit, QRIS, e-wallet |

DDL: [`oltp/schema.sql`](../../oltp/schema.sql). ERD dan catatan desain: [`docs/erd-oltp.md`](../erd-oltp.md).

## 5. Simulator

Python, deterministik dengan `--seed`. Bekerja dengan **jam simulasi**: mulai dari tanggal tertentu, maju per hari, dan semua `created_at`/`updated_at` diisi dari jam itu (ADR 0003).

Per hari simulasi:

1. Penjualan dengan pola jam sibuk, hari kerja vs. akhir pekan, dan musim (mis. obat batuk-pilek naik di musim hujan).
2. Sebagian penjualan memakai resep; obat golongan keras ke atas selalu dengan resep.
3. Kasir offline: peluang kecil per cabang per hari; transaksinya tersinkron 1–48 jam kemudian (`synced_at`, `updated_at`). Sesekali transaksi dibatalkan (void) esok harinya, sehingga baris lama berubah dan harus terambil ulang oleh extract.
4. Member baru, perubahan kota/tier member, sesekali member dihapus (soft delete).
5. Kenaikan harga produk (beberapa kali sepanjang simulasi), sesekali produk pindah kategori.
6. Mutasi karyawan antar cabang.
7. Reorder otomatis bila stok di bawah titik pesan; siklus PO dengan lead time supplier yang bervariasi dan kadang terlambat atau kurang kirim.
8. Batch yang lewat kedaluwarsa dicatat sebagai adjustment `expired`; sesekali rusak/hilang; stock opname bulanan dengan selisih kecil.
9. Transfer stok dari gudang pusat ke cabang.

Invarian yang diuji (pytest): stok tidak pernah negatif, FEFO dipatuhi, obat resep selalu punya `prescription_id`, total `payment` = total `sale`, `synced_at ≥ sold_at`.

Skala bawaan: 365 hari, ±130 produk, ±8.000 member, ±335.000 baris `sale_line`. Bisa diperkecil untuk CI (`--days 60`).

### Implementasi (fase 2)

- Paket `simulator/` (Python, uv). Jalankan: `uv run python -m simulator --days 365 --seed 42 [--reset]`. DSN dari `--dsn` atau env `PHARMACY_OLTP_DSN`.
- Data referensi (kota, cabang, supplier, ±80 zat aktif generik dengan variannya, daftar nama) ditulis sendiri di `simulator/catalog.py`, tanpa library pembuat data palsu, supaya hasilnya tidak berubah karena versi library.
- Satu `random.Random(seed)` untuk semua keputusan. Id baris diisi simulator secara eksplisit; sequence identity disamakan di akhir.
- Setiap hari ditulis dalam satu transaksi: insert lewat `COPY`, update lewat `executemany`. Update yang harus mendahului insert (menutup harga lama sebelum harga baru) ditandai khusus.
- **Kasir offline**: transaksinya ditahan di memori dan baru ditulis saat kasir tersambung (`synced_at`), jadi extract di hari transaksi memang belum bisa melihatnya. Stok fisik (`stock_batch`) sudah berkurang saat transaksi. Episode offline tidak dimulai di 3 hari terakhir, sehingga semua transaksi sudah tersinkron di akhir simulasi.
- **Permintaan**: popularitas zat aktif × varian (varian berikutnya makin jarang) × afinitas produk per cabang (lognormal) × musim hujan (November–Maret) untuk kategori tertentu. Jumlah transaksi per cabang mengikuti ukuran cabang dan hari (Sabtu ramai, Minggu sepi).
- **Kebijakan stok**: cabang memesan ulang bila stok + kiriman di jalan < 7 hari permintaan, minimal 1 boks (10 unit); gudang memesan ke supplier minimal 1 karton (100 unit); batch yang kedaluwarsa < 30 hari lagi tidak dikirim ke cabang. Umur simpan: padat 18–36 bulan, cair/tetes/krim 8–16 bulan, batch short-dated 3–7 bulan.
- **Kalibrasi** (seed 42, 365 hari): 200 rb transaksi, 335 rb baris, 82 kejadian kedaluwarsa (±0,1% omzet, terbesar dari PBF-04 yang paling sering mengirim batch short-dated), ±900 void, ±5.400 transaksi offline, 81 kenaikan harga, 12 mutasi karyawan. Waktu jalan ±90 detik.

## 6. Extract

- Satu skrip Python membaca tiap tabel OLTP dengan watermark `updated_at > last_watermark` (disimpan di tabel `raw._watermark`).
- Hasilnya **ditambahkan** ke `raw.<tabel>` di DuckDB dengan kolom `_extracted_at` dan `_batch_id`. Tidak ada update atau delete di raw (ADR 0004).
- Dijalankan setelah setiap hari simulasi, sehingga raw menyimpan riwayat versi baris seperti pipeline harian sungguhan.
- Watermark memakai `updated_at`, **bukan** `created_at`/`sold_at`, supaya transaksi cabang offline yang telat masuk tetap terambil.

### Implementasi (fase 3)

- Paket `extract/`. Satu kali jalan: `uv run python -m extract` (DSN dari `PHARMACY_OLTP_DSN`, file dari `PHARMACY_DUCKDB_PATH`, bawaan `data/pharmacy.duckdb`). Pipeline harian: `uv run python -m simulator --reset --extract-to data/pharmacy.duckdb`, yang menjalankan extract setiap hari simulasi pukul 00:30 jam simulasi (`_extracted_at`).
- **Konsistensi sumber**: semua tabel dibaca dalam satu transaksi Postgres `REPEATABLE READ, READ ONLY` (satu snapshot). Per tabel diambil batas atas `hi = max(updated_at)` lalu baris di rentang `(watermark, hi]`, jadi baris yang masuk saat extract berjalan tidak terlewat dan tidak terambil dua kali.
- **Transport**: `COPY … TO STDOUT (FORMAT csv)` ke file sementara, lalu `read_csv` DuckDB dengan tipe kolom eksplisit (tanpa deteksi otomatis). Tidak memakai extension `postgres` DuckDB, sehingga tidak ada unduhan saat runtime.
- **Atomik**: insert ke semua `raw.<tabel>`, pergeseran `raw._watermark`, `raw._extract_log` (baris per tabel per batch), dan `raw._extract_run` (satu baris per jalan) ada dalam satu transaksi DuckDB. Jalan yang gagal di tengah tidak meninggalkan apa pun, dan jalan berikutnya mengambil ulang rentang yang sama.
- **Skema raw** dibuat dari `information_schema` Postgres (tipe dipetakan eksplisit). Bila kolom sumber berubah, extract berhenti dengan `SchemaDriftError` dan tidak menyesuaikan diri diam-diam.
- **Hasil** (seed 42, 365 hari): 366 batch, ±990 rb versi baris di raw. Contohnya `stock_batch` punya 168 rb versi dari 11,5 rb baris, dan `sale` punya ±970 versi tambahan karena void. Overhead extract ±0,65 detik per hari simulasi.
- **Tes** (`tests/test_extract.py`): versi terakhir per kunci di raw sama persis dengan OLTP untuk ke-21 tabel (semua kolom), tidak ada versi ganda, riwayat tersimpan, penjualan offline masuk di batch berikutnya, watermark = `max(updated_at)`, extract ulang tanpa perubahan menghasilkan 0 baris, kegagalan di tengah jalan tidak meninggalkan data, dan schema drift ditolak.

## 7. Warehouse (dbt)

### Lapisan

| Lapisan | Materialisasi | Isi |
| --- | --- | --- |
| `staging/stg_*` | view | rename dan kolom turunan sederhana, satu model per tabel raw; semua versi tanpa duplikat, dengan `version_no` dan `is_latest` (versi terakhir per kunci) |
| `intermediate/int_*` | view/table | riwayat versi (`int_*_versions`), ledger pergerakan stok, alokasi biaya batch |
| `marts/` | table / incremental | dimensi dan fakta |

### Dimensi

| Dimensi | Tipe | Kunci | Atribut utama |
| --- | --- | --- | --- |
| `dim_date` | statis | `date_key` (yyyymmdd) | hari, minggu, bulan, kuartal, hari libur nasional, musim |
| `dim_branch` | SCD1 | `branch_key` | nama, kota, tipe |
| `dim_product` | **SCD2** | `product_key` (surrogate per versi) | nama, kategori, golongan, wajib resep, harga jual; `valid_from`, `valid_to`, `is_current` |
| `dim_member` | **SCD2** | `member_key` | kota, tier, tanggal daftar, `is_deleted` |
| `dim_employee` | **SCD2** | `employee_key` | peran, cabang |
| `dim_supplier` | SCD1 | `supplier_key` | nama, kota |
| `dim_batch` | SCD1 | `batch_key` | no. batch, produk, supplier, tanggal kedaluwarsa, biaya per unit |
| `dim_sale_profile` | junk | `sale_profile_key` | metode bayar, dengan/tanpa resep, member/non-member, disinkron telat |

Versi SCD2 dibangun dari riwayat di raw (bukan dbt snapshot), supaya warehouse bisa dibangun ulang dari nol dengan hasil yang sama (ADR 0004). Pelanggan non-member memakai baris anggota khusus `-1` ("Bukan member"). Konvensi kunci dan rentang waktu: ADR 0005.

### Implementasi dimensi (fase 4)

- Proyek dbt di `warehouse/` (dbt-core 1.12 + dbt-duckdb), dijalankan dari root repo: `uv run dbt build --project-dir warehouse --profiles-dir warehouse`. File DuckDB sama dengan tujuan extract (`PHARMACY_DUCKDB_PATH`, bawaan `data/pharmacy.duckdb`). Schema hasil: `staging`, `intermediate`, `marts`, `reference` (seed).
- **Staging**: macro `raw_versions` membuang versi ganda dari raw (bila extract mengulang rentang), lalu menambah `version_no` dan `is_latest`.
- **SCD2**: macro `scd2_ranges` mengubah deretan state menjadi rentang `[valid_from, valid_to)` dan memadatkan state berurutan yang atribut terlacaknya sama. `int_product_versions` menggabungkan dua sumber riwayat (versi baris `product` dan rentang `product_price`) dengan **ASOF JOIN** DuckDB. Atribut yang dilacak: produk (nama, kategori, golongan, wajib resep, harga, status hapus), member (kota, tier, status hapus), karyawan (cabang, peran). Atribut lain memakai nilai terbaru.
- **`dim_batch`** menambah `received_date`, `shelf_days_at_receipt`, dan `is_short_dated` (sisa umur < 210 hari saat diterima) untuk analisis supplier.
- **`dim_date`**: 2024–2026 dengan nama hari/bulan bahasa Indonesia, akhir pekan, musim hujan, dan hari libur nasional 2025 dari seed `id_public_holidays`.
- **`dim_sale_profile`**: 40 kombinasi (5 metode bayar termasuk `split` × resep × member × telat sinkron > 1 jam). Kuncinya dibuat dengan macro `sale_profile_key` yang nanti dipakai juga oleh fakta.
- **Tes**: generic `not_null`/`unique`/`accepted_values`/`relationships`. Ada dua tes generik buatan sendiri: `unique_combination` dan `scd2_valid` (tanpa celah, tanpa tumpang tindih, tepat satu versi aktif). Dua tes singular memastikan versi aktif `dim_product` dan `dim_member` sama dengan state terbaru di sumber.
- **Hasil** (seed 42, setahun): 162 node lulus. `dim_product` 221 versi untuk 134 produk (87 versi tambahan = 81 kenaikan harga + 6 reklasifikasi), `dim_member` 9.647 versi untuk 8.157 member, `dim_employee` 12 versi tambahan = 12 mutasi.

### Fakta dan grain

| Fakta | Jenis | Grain (satu baris = …) | Ukuran |
| --- | --- | --- | --- |
| `fct_sales_line` | transaction, incremental | satu item di satu transaksi (`sale_line_id`) | qty, harga, diskon, net, HPP (dari biaya batch), margin |
| `fct_stock_daily` | periodic snapshot | satu batch di satu cabang di akhir satu hari | qty on hand, nilai stok (biaya), hari menuju kedaluwarsa |
| `fct_purchase_order_line` | accumulating snapshot | satu baris PO | qty pesan/terima, tanggal pesan, terima pertama, terima lengkap, bayar; lag antar tahap; flag terlambat |
| `fct_stock_movement` | transaction | satu pergerakan stok (terima, jual, kembali karena void, transfer masuk/keluar, adjustment) | qty bertanda, nilai |

`fct_sales_line` dijoin ke versi `dim_product`/`dim_member`/`dim_employee` yang **berlaku saat `sold_at`**, bukan versi saat ini. Model incremental memakai `_extracted_at` dengan jendela lookback 3 hari untuk menangkap data telat.

### Bus matrix

| Proses bisnis | date | branch | product | member | employee | supplier | batch | sale_profile |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| Penjualan (`fct_sales_line`) | ✓ | ✓ | ✓ | ✓ | ✓ | | ✓ | ✓ |
| Stok harian (`fct_stock_daily`) | ✓ | ✓ | ✓ | | | ✓ | ✓ | |
| Pembelian (`fct_purchase_order_line`) | ✓ | ✓ | ✓ | | | ✓ | | |
| Pergerakan stok (`fct_stock_movement`) | ✓ | ✓ | ✓ | | ✓ | ✓ | ✓ | |

### Implementasi fakta (fase 5)

- **`fct_sales_line`** (incremental, `delete+insert` pada `sale_line_id`). Baris diproses ulang bila versi `sale_line` atau `sale`-nya terambil extract setelah run terakhir, dengan jendela 3 hari dari `max(source_extracted_at)`. Acuannya waktu extract, bukan `sold_at`, sehingga penjualan offline yang telat masuk dan void hari berikutnya ikut terproses. Transaksi void tetap ada dengan `is_voided`. Metode bayar `split` bila satu transaksi punya lebih dari satu pembayaran. HPP = qty × biaya batch FEFO yang benar-benar terjual.
- **`fct_stock_movement`** dibangun dari ledger `int_stock_movements`. Penjualan mengurangi stok saat `sold_at`, dan void mengembalikannya saat `voided_at` (`void_return`). Transfer yang batal tidak dihitung; transfer yang masih di jalan hanya punya `transfer_out`. Pergerakan tanpa petugas (transfer) memakai `employee_key = '-1'`.
- **`fct_stock_daily`** diisi dari riwayat versi `stock_batch` di raw. State akhir hari terakhir tiap posisi diisi ke hari-hari berikutnya sampai ada perubahan. Hanya stok > 0 yang disimpan. Snapshot berhenti di hari lengkap terakhir sebelum extract terakhir.
- **`fct_purchase_order_line`**: satu baris per baris PO dengan tonggak dipesan, diterima pertama, diterima lengkap, dan dibayar (role-playing `dim_date`). Tonggak yang belum terjadi memakai baris khusus `date_key = -1`. Ukuran turunan: lead time, hari terlambat dari `expected_on`, `is_short_shipped`.
- **Tambahan di dimensi**: baris khusus `dim_date` (-1 "Belum terjadi") dan `dim_employee` (-1 "Tidak tercatat"), sesuai ADR 0005.
- **Uji incremental**: var `max_extract_batch` membatasi batch raw yang terlihat oleh semua model staging (dan horizon `fct_stock_daily`). Prosedurnya:
  1. `dbt build --full-refresh --vars '{max_extract_batch: 300}'`
  2. `dbt build`, yaitu run incremental untuk 66 batch sisanya
  3. bandingkan isi `fct_sales_line` dengan `dbt build --full-refresh -s fct_sales_line`

  Hasil (seed 42): 335.466 baris dan 0 baris berbeda. Run incremental memproses 63.505 baris.
- **Hasil** (seed 42, setahun): 227 node lulus.
  - `fct_sales_line`: 335.466 baris, 1.621 baris void, penjualan bersih Rp 7,92 M, margin kotor 31,2%.
  - `fct_stock_movement`: 375.265 baris.
  - `fct_stock_daily`: 659.519 baris, nilai stok akhir tahun Rp 613,5 juta.
  - `fct_purchase_order_line`: 1.436 baris. PBF-04 punya lead time terpanjang (4,7 hari) dan paling sering terlambat (31,7%).

## 8. Analisis (`analysis/`)

Setiap file: pertanyaan bisnis, SQL, contoh hasil, dan satu-dua kalimat temuan.

1. Nilai stok yang kedaluwarsa dalam 30/60/90 hari, per cabang.
2. Kerugian akibat kedaluwarsa per supplier dan kategori (apakah ada supplier yang mengirim batch berumur pendek?).
3. Lead time supplier dan tingkat keterlambatan/kurang kirim PO.
4. Margin per kategori sebelum dan sesudah kenaikan harga (memanfaatkan SCD2).
5. Retensi member per kohort bulan daftar.
6. Segmentasi RFM member.
7. Rekomendasi transfer: produk yang laku di satu cabang tapi menumpuk dan mendekati kedaluwarsa di cabang lain.
8. Porsi penjualan resep vs. non-resep dan jam sibuk per cabang.
9. Dampak kasir offline: berapa persen penjualan masuk telat, dan seberapa besar laporan harian berubah setelah data telat masuk.
10. **OLTP vs. star schema**: satu pertanyaan yang sama ditulis untuk keduanya, dibandingkan panjang query dan `EXPLAIN ANALYZE`-nya.

### Implementasi (fase 6)

- Satu file SQL per analisis di `analysis/`. Setiap file boleh berisi beberapa query; setiap query diawali komentar judul. `analysis/run.py` menjalankannya terhadap DuckDB dan menulis tabel markdown ke `analysis/results/` (format angka Indonesia, maksimal 40 baris).
- Analisis 10 ada di `analysis/10_oltp_vs_star/`: `oltp.sql` (Postgres), `star.sql` (DuckDB), dan `compare.py`, yang mengukur waktu (median 5 kali), menyimpan `EXPLAIN ANALYZE` kedua sisi, dan membandingkan hasil per kategori. Perlu OLTP yang diisi simulasi dengan seed yang sama dengan warehouse.
- Temuan ditulis di `analysis/README.md`. Temuan yang bergantung pada pola yang *tidak* dimodelkan simulator (elastisitas harga, musim pengiriman, perbedaan pola antar cabang) dinyatakan sebagai noise, bukan dijelaskan secara karangan.
- Analisis 9 memakai riwayat versi di staging, bukan marts, untuk merekonstruksi apa yang terlihat di laporan pagi. Ini contoh nilai lapisan raw append-only.
- Dua kesalahan analisis ditemukan saat memeriksa hasil, dan dicatat di temuan:
  - PO stok awal (Desember 2024) tercampur ke Desember 2025, karena pengelompokan memakai bulan tanpa tahun.
  - Laju jual gudang dianggap nol di rekomendasi transfer, padahal gudang memasok semua toko.

## 9. Pengujian

- **Simulator**: pytest untuk invarian di bagian 5.
- **dbt generic test**: `unique`, `not_null`, `relationships`, `accepted_values` di semua kunci dan kolom kategori.
- **dbt singular test**:
  - rekonsiliasi: jumlah baris, qty, dan net `fct_sales_line` per hari × cabang × status void = versi terakhir `sale_line` di staging (yang sendiri diuji sama dengan OLTP oleh pytest extract)
  - stok: `fct_stock_daily` di hari terakhir = `stock_batch.qty_on_hand` terbaru
  - ledger: jumlah kumulatif `fct_stock_movement` sampai akhir **setiap hari** = `fct_stock_daily` untuk setiap cabang × batch (dua sumber independen: baris transaksi vs riwayat state)
  - SCD2: tidak ada interval yang tumpang tindih atau berlubang, tepat satu `is_current` per kunci natural
  - harga di `fct_sales_line` = harga di versi `dim_product` yang dipilih (bukti join versi benar)
  - tonggak PO konsisten (urut waktu, diterima ≤ dipesan, lunas hanya bila lengkap)
  - setiap baris fakta mendapat tepat satu versi dimensi: `not_null` + `relationships` pada kunci dimensi, dan `unique` pada kunci fakta (fan-out join akan menggandakan baris)
- **SQLFluff** untuk gaya SQL.
- **CI** (GitHub Actions): Postgres sebagai service container, simulasi 60 hari, extract per hari, `dbt build`, pytest, sqlfluff.

### Implementasi CI (fase 7)

Workflow `.github/workflows/ci.yml` berjalan di setiap pull request dan push ke `main`. Satu job `build` menjalankan berurutan:

1. `uv sync --locked`
2. SQLFluff atas model, tes, macro, dan analisis
3. skema OLTP + `oltp/smoke_test.sql` di Postgres 16 (service container)
4. pytest, dengan database `pharmacy_test` terpisah
5. simulasi 60 hari dengan extract harian
6. `dbt build`
7. uji incremental `scripts/check_incremental.py`, yang mengulang uji fase 5 secara otomatis: full refresh s.d. 80% batch, incremental untuk sisanya, lalu dibandingkan baris per baris dengan full refresh
8. analisis 1–10
9. `dbt docs generate --static`

Job `deploy-docs` menerbitkan `static_index.html` ke GitHub Pages, hanya dari push ke `main`.

Keputusan lint ada di `.sqlfluff`: dialek DuckDB, templater jinja dengan builtin dbt (tanpa koneksi warehouse), huruf kecil, `cast()` untuk konversi tipe. Aturan yang dimatikan beserta alasannya dicatat di file itu.

Saat menyiapkan CI ditemukan bahwa `ntile()` dan `order by` atas nilai seri membuat hasil analisis berubah antar run (DuckDB paralel). Semua analisis sekarang punya pemecah seri.

## 10. Kriteria selesai

- [x] `docker compose up` + satu perintah membangun semuanya dari nol: `uv run python scripts/build_all.py` (Docker Compose sendiri belum diuji di laptop pengembangan; CI memakai image `postgres:16` yang sama)
- [x] Simulasi dengan seed yang sama menghasilkan warehouse yang identik (dua build 30 hari dari nol: sidik jari marts sama, `build_all.py --fingerprint`)
- [x] Semua tes dbt dan pytest lulus di CI ([run 2026-12-18](https://github.com/imam-db/pharmacy-warehouse/actions/runs/50306237874))
- [x] ERD OLTP, diagram star schema, bus matrix, dan pernyataan grain ada di dokumen ([erd-oltp](../erd-oltp.md), [star-schema](../star-schema.md), §7)
- [x] 10 analisis di bagian 8 lengkap dengan hasil dan temuan
- [x] dbt docs ter-deploy sebagai situs statis ([imam-db.github.io/pharmacy-warehouse](https://imam-db.github.io/pharmacy-warehouse/))
- [x] README menjelaskan cerita proyek dan keputusan desainnya dalam ≤ 5 menit baca

## 11. Di luar cakupan (untuk sekarang)

- Orkestrator (Airflow/Dagster): Makefile dan GitHub Actions sudah cukup untuk skala ini
- CDC berbasis log (Debezium): dicatat sebagai pengembangan lanjutan
- Dashboard BI interaktif
