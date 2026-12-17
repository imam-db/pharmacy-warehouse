# 0003. Data sintetis dari simulator dengan jam simulasi dan seed tetap

- Status: Diterima
- Tanggal: 2026-12-17

## Konteks

Dataset publik (Olist, Northwind, dsb.) bersifat statis: satu potret, tanpa riwayat perubahan. Akibatnya SCD2, incremental load, dan data telat hanya bisa diceritakan, tidak dibuktikan. Data apotek sungguhan juga tidak bisa dipakai karena rahasia dan sensitif.

## Keputusan

Membuat simulator Python yang berperan sebagai "aplikasi apotek":

- menulis ke OLTP lewat INSERT/UPDATE seperti aplikasi sungguhan
- memakai **jam simulasi**: maju per hari, dan semua `created_at`/`updated_at`/`synced_at` diisi dari jam itu
- **deterministik**: seed yang sama menghasilkan data yang sama persis
- extract dijalankan setelah setiap hari simulasi, meniru pipeline harian

## Pilihan lain yang ditimbang

- **Dataset publik**: cepat, tapi tidak ada perubahan data dan sudah sangat pasaran di portfolio.
- **Generator sekali jalan** (semua data dibuat lalu di-load): tidak menghasilkan riwayat versi di raw.
- **Waktu nyata (wall clock)**: butuh berhari-hari untuk mengumpulkan riwayat; tidak bisa diulang.

## Akibat

- Fenomena yang ingin ditunjukkan (kenaikan harga, mutasi, data telat, kedaluwarsa) bisa diatur dan dijamin muncul.
- Warehouse bisa dibangun ulang dari nol secara identik, sehingga tes rekonsiliasi stabil di CI.
- Kualitas cerita bergantung pada realisme simulator; pola musiman dan distribusinya perlu didokumentasikan.
