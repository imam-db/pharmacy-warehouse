# 0002. Pemodelan dimensional Kimball (star schema) untuk lapisan marts

- Status: Diterima
- Tanggal: 2026-12-17

## Konteks

Lapisan akhir warehouse harus mudah di-query analis dan menjawab pertanyaan lintas proses bisnis (penjualan, stok, pembelian) dengan dimensi yang sama.

## Keputusan

Memakai star schema ala Kimball:

- fakta dengan **grain yang dinyatakan tertulis**, satu proses bisnis per fakta
- dimensi bersama (*conformed*) lintas fakta, dirangkum dalam bus matrix
- surrogate key di semua dimensi; SCD Type 2 untuk atribut yang riwayatnya penting dalam analisis (produk, member, karyawan), SCD Type 1 untuk sisanya
- tiga jenis fakta: transaction, periodic snapshot, accumulating snapshot

## Pilihan lain yang ditimbang

- **One Big Table (OBT)**: praktis untuk satu dashboard, tapi duplikasi atribut dimensi di setiap baris dan sulit menangani SCD2 serta banyak proses bisnis.
- **Data Vault**: tepat untuk integrasi banyak sumber yang sering berubah, tapi berlebihan untuk satu sumber OLTP dan kurang mudah dibaca dalam showcase.
- **Langsung query OLTP**: dijadikan pembanding di analisis 10 untuk menunjukkan kenapa warehouse dibuat.

## Akibat

- Analisis memakai pola join yang seragam: fakta → dimensi.
- Join ke dimensi SCD2 harus memakai rentang waktu (`valid_from`/`valid_to`) saat model fakta dibangun, lalu disimpan sebagai surrogate key.
- OBT tetap boleh dibuat di atas star schema bila nanti ada kebutuhan dashboard, sebagai turunan, bukan pengganti.
