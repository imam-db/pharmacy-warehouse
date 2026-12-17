# 0004. Lapisan raw append-only, dan SCD2 dibangun dari riwayat raw (bukan dbt snapshot)

- Status: Diterima
- Tanggal: 2026-12-17

## Konteks

SCD2 butuh riwayat versi baris. dbt menyediakan `snapshot`, tapi snapshot menyimpan state di tabel yang hanya terisi saat dijalankan: bila warehouse dihapus dan dibangun ulang, riwayatnya hilang dan tidak bisa direkonstruksi.

## Keputusan

- Extract menambahkan setiap versi baris yang berubah ke `raw.<tabel>` beserta `_extracted_at` dan `_batch_id`. Raw tidak pernah di-update atau di-delete.
- Versi SCD2 dibentuk di model dbt (`int_*_versions`) dari raw dengan window function: `valid_from` = `updated_at` versi itu, `valid_to` = `updated_at` versi berikutnya.
- Soft delete (`deleted_at`) diteruskan sebagai atribut `is_deleted` dan menutup versi terakhir.

## Pilihan lain yang ditimbang

- **dbt snapshot**: idiomatis dan sedikit kode, tapi tidak bisa dibangun ulang dan sulit diuji deterministik di CI.
- **Tabel riwayat di OLTP** (mis. `product_price`): dipakai untuk harga karena memang lazim di aplikasi, tapi tidak bisa diandalkan untuk semua tabel.
- **CDC berbasis log (Debezium)**: menangkap setiap perubahan, termasuk yang terjadi dua kali di antara extract; dicatat sebagai pengembangan lanjutan karena menambah Kafka/infra.

## Akibat

- `dbt build --full-refresh` selalu menghasilkan dimensi SCD2 yang sama.
- Perubahan yang terjadi lebih dari sekali di antara dua extract hanya tertangkap versi terakhirnya. Keterbatasan ini didokumentasikan dan dipakai sebagai alasan menyebut CDC di bagian pengembangan lanjutan.
- Raw tumbuh terus; untuk skala proyek ini tidak masalah.
