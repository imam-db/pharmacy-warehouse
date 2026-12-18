# Analisis

Sepuluh pertanyaan bisnis Apotek Sehat Bersama, dijawab dari star schema (`marts`) hasil simulasi setahun (seed 42, 2025). Setiap analisis punya file SQL, hasil lengkap di [`results/`](results/), dan temuan di bawah.

```bash
uv run python analysis/run.py                       # analisis 1–9 (DuckDB), tulis results/*.md
PHARMACY_OLTP_DSN=postgresql://... uv run python analysis/10_oltp_vs_star/compare.py   # analisis 10
```

Analisis 10 butuh OLTP Postgres yang diisi simulasi dengan seed yang sama dengan warehouse.

Selain markdown di `results/`, kedua skrip menulis nilai mentahnya ke `../export/results/NN.json` untuk situs warehouse.vvizh.com (format: `jsonout.py`).

Hasil bersifat deterministik: setiap `order by` dan `ntile()` punya pemecah seri (mis. `member_id`), sehingga dua run atas data yang sama menghasilkan file yang identik.

**Catatan tentang data sintetis.** Simulator sengaja memasukkan beberapa pola: satu supplier (PBF-04) lebih sering terlambat dan mengirim batch berumur pendek, sediaan cair lebih cepat kedaluwarsa, kasir kadang offline, dan ada kenaikan harga serta reklasifikasi produk. Bila warehouse menemukan kembali pola itu, berarti pemodelannya benar. Untuk hal yang *tidak* dimodelkan simulator (elastisitas harga, musim pada pengiriman, perbedaan pola antar cabang), temuan di bawah menyebutkannya, alih-alih mengarang penjelasan.

| # | Pertanyaan | Fakta yang dipakai | Hasil |
| --- | --- | --- | --- |
| 1 | [Stok mendekati kedaluwarsa per cabang](01_stok_mendekati_kedaluwarsa.sql) | periodic snapshot | [hasil](results/01_stok_mendekati_kedaluwarsa.md) |
| 2 | [Kerugian kedaluwarsa per supplier](02_kerugian_kedaluwarsa.sql) | pergerakan stok, `dim_batch` | [hasil](results/02_kerugian_kedaluwarsa.md) |
| 3 | [Kinerja supplier](03_kinerja_supplier.sql) | accumulating snapshot | [hasil](results/03_kinerja_supplier.md) |
| 4 | [Margin sebelum/sesudah kenaikan harga](04_margin_kenaikan_harga.sql) | penjualan + SCD2 produk | [hasil](results/04_margin_kenaikan_harga.md) |
| 5 | [Retensi kohort member](05_retensi_kohort_member.sql) | penjualan + SCD2 member | [hasil](results/05_retensi_kohort_member.md) |
| 6 | [Segmentasi RFM](06_segmentasi_rfm.sql) | penjualan + SCD2 member | [hasil](results/06_segmentasi_rfm.md) |
| 7 | [Rekomendasi transfer stok](07_rekomendasi_transfer.sql) | snapshot + penjualan | [hasil](results/07_rekomendasi_transfer.md) |
| 8 | [Resep vs non-resep, jam sibuk](08_resep_dan_jam_sibuk.sql) | penjualan + junk dimension | [hasil](results/08_resep_dan_jam_sibuk.md) |
| 9 | [Dampak kasir offline](09_dampak_kasir_offline.sql) | penjualan + riwayat versi staging | [hasil](results/09_dampak_kasir_offline.md) |
| 10 | [OLTP vs star schema](10_oltp_vs_star/) | OLTP Postgres vs `fct_sales_line` | [hasil](results/10_oltp_vs_star.md) |

## 1. Stok mendekati kedaluwarsa

Dari stok jaringan senilai Rp 613,5 juta (harga pokok) per 31 Desember, hanya Rp 3,3 juta (0,5%) yang kedaluwarsa dalam 90 hari. Hampir separuhnya (44%) ada di gudang pusat. Porsi terbesar ada di YOG-01 (2,7% dari stok cabang). Risikonya terkonsentrasi di produk lambat laku, misalnya Glimepirid 1 mg (144 tablet di dua cabang, 89 hari lagi). FEFO dan aturan "tidak mengirim batch < 30 hari" membuat risiko kedaluwarsa rendah. Dua analisis berikut mencari dari mana kerugian yang tersisa berasal.

## 2. Kerugian kedaluwarsa per supplier

Batch yang sudah berumur pendek saat diterima (sisa < 210 hari) **25,8%** berakhir kedaluwarsa, dibanding **0,8%** untuk batch normal, atau 32 kali lebih mungkin. PBF-04 mengirim batch umur pendek paling banyak (15,7% dari batchnya) dan punya rasio kerugian terhadap pembelian tertinggi (0,27%, tiga kali PBF-05). Total kerugian kedaluwarsa setahun Rp 8,5 juta.

Rekomendasi: tolak atau minta hak retur untuk batch dengan sisa umur < 210 hari, terutama dari PBF-04.

## 3. Kinerja supplier

PBF-04 paling lambat (rata-rata 4,5 hari vs janji 4) dan paling sering terlambat (24,7% baris PO). PBF-03 jarang terlambat, tapi paling sering kurang kirim (10,7%), dengan sisa barang menunggu ±4 hari. Pembayaran selalu 30 hari setelah barang lengkap; itu aturan simulator.

Keterlambatan per bulan bervariasi antara 3% dan 19% tanpa pola musim hujan: Januari–Maret justru termasuk yang terendah. Simulator memang tidak memodelkan musim pada pengiriman. Dengan ±25 PO per bulan (rata-rata 4 baris per PO, terlambat bersama), variasi sebesar itu masih dalam batas kebetulan.

Pelajaran dari analisis ini: versi pertama query menunjukkan 66% PO Desember terlambat. Penyebabnya 6 PO stok awal tanggal 24 Desember 2024 yang tercampur ke Desember 2025 karena pengelompokan memakai bulan tanpa tahun. Query sekarang dibatasi ke periode simulasi 2025.

## 4. Margin sebelum dan sesudah kenaikan harga

Untuk 66 produk yang naik harga, margin kotor naik 1–7 poin di setiap kategori, misalnya Analgesik 28,4% → 34,7% dan Kulit 29,9% → 37,0%. Volume per hari berubah −10% sampai +9% tanpa arah yang konsisten. Simulator tidak memodelkan elastisitas harga, jadi perubahan volume ini adalah noise. Dengan data nyata, query yang sama langsung menjawab apakah kenaikan harga menurunkan penjualan.

Pembelahan "sebelum/sesudah" ini hanya mungkin karena setiap baris penjualan terhubung ke versi produk yang berlaku saat itu. Bila `dim_product` dibuat SCD1 (harga terbaru saja), pendapatan setahun akan tercatat Rp 8,18 M, bukan Rp 7,92 M, atau **3,3% terlalu tinggi**.

## 5. Retensi kohort member

Retensi bulan ke-1 (71–78%) lebih tinggi dari bulan ke-0 (51–66%) karena bulan ke-0 hanya sebagian bulan: member mendaftar di tengah bulan. Setelah itu retensi turun stabil sampai 32–38% di bulan ke-6. Polanya mirip antar kohort, sedikit lebih rendah untuk kohort yang lebih baru. Tidak ada kohort yang menonjol, sehingga program member baru tidak perlu dibedakan per bulan daftar.

## 6. Segmentasi RFM

17% member (**Champions**) menghasilkan 42% pendapatan member. Segmen paling penting untuk ditindaklanjuti adalah **Berisiko hilang**: 21% member yang dulu sering belanja (rata-rata 18 transaksi) dan menyumbang 27% pendapatan, tapi belanja terakhirnya rata-rata 198 hari lalu. Mereka target program win-back.

Tier member tidak mencerminkan keaktifan saat ini: sepertiga member silver dan gold sudah tidak aktif (skor recency ≤ 2), dan skor belanja gold sedikit di bawah silver. Tier dihitung dari akumulasi belanja dan tidak pernah turun, jadi untuk kampanye lebih baik memakai RFM.

## 7. Rekomendasi transfer stok

Setelah gudang dihitung dengan total laju jual semua toko yang dipasoknya, hanya tersisa pemindahan kecil antar toko. Lima belas rekomendasi teratas menyelamatkan ±Rp 0,9 juta, misalnya 10 tube Natrium Diklofenak gel dari YOG-01 ke SBY-01 (46 hari lagi). Versi pertama query menganggap laju jual gudang nol, sehingga menyarankan "transfer" Vitamin D3 dari gudang yang sebenarnya akan habis sendiri lewat FEFO. Kesimpulannya, transfer reaktif memberi hasil kecil. Pengungkit yang lebih besar adalah mencegah batch umur pendek masuk (analisis 2).

## 8. Resep vs non-resep, jam sibuk

Sekitar 18% transaksi di setiap cabang membawa resep (sesuai parameter simulator, sama untuk semua cabang). Transaksi resep menyumbang 21–24% nilai penjualan karena keranjangnya lebih besar: Rp 44–61 ribu vs Rp 31–46 ribu. Pola jam punya dua puncak, 09.00–11.00 dan 17.00–19.00, dengan bentuk yang sama di hari kerja dan akhir pekan. Simulator memakai satu kurva jam untuk semua cabang dan hari; hanya volume Sabtu (+15%) dan Minggu (−10%) yang berbeda. Perbedaan "jam tersibuk" antar cabang (pukul 10 vs 18) adalah kebetulan, karena kedua jam itu berbobot sama.

## 9. Dampak kasir offline

0,7–3,9% transaksi per cabang masuk lebih dari 1 jam setelah terjadi (median 7–18 jam, maksimum 47 jam). Dampaknya ke laporan harian lebih besar dari angka itu:
- Penjualan bersih di laporan pagi (dibuat sesudah extract 00:30) direvisi rata-rata **2,0%**.
- Revisi lebih dari 1% terjadi di 101 dari 364 hari.
- Revisi terbesar **+25,9%**, pada 22 Maret saat 91 transaksi dari kasir offline masuk belakangan.
- Revisi turun lebih sering (283 hari) karena transaksi yang di-void keesokan harinya masih terhitung di laporan pagi. Revisi naik lebih jarang tapi lebih besar.

Rekomendasi: tandai laporan pagi sebagai sementara, dan tampilkan cabang yang kasirnya belum sinkron. Analisis ini hanya bisa dihitung karena lapisan raw menyimpan setiap versi transaksi beserta waktu extract-nya (ADR 0004).

## 10. OLTP vs star schema

Pertanyaannya: penjualan bersih per bulan × kategori × kota × member/non-member.

| | OLTP (Postgres) | Star schema (DuckDB) |
| --- | --- | --- |
| Join | 6 (7 tabel) | 4 (1 fakta + 4 dimensi) |
| Waktu (median 5×, laptop; berubah tiap run) | ±1,2 detik | ±0,05 detik |
| Total penjualan bersih | Rp 7.919.080.365 | Rp 7.919.080.365 |

Totalnya identik. Pembagiannya berbeda: OLTP hanya tahu kategori produk *saat ini*, sehingga **Rp 476,9 juta** penjualan dari 6 produk yang direklasifikasi ke Imunomodulator tercatat sebagai Imunomodulator sepanjang tahun, padahal sebelum reklasifikasi terjual sebagai Vitamin & Suplemen. Star schema menjawabnya dengan benar karena `dim_product` menyimpan versi.

Selisih waktu eksekusi sebagian besar berasal dari mesinnya (DuckDB kolumnar vs Postgres baris), bukan hanya dari modelnya. Rencana Postgres menunjukkan enam hash join atas 335 ribu baris yang tumpah ke disk dengan `work_mem` bawaan. Perbandingan yang adil di sini adalah bentuk query dan kebenaran hasilnya. Rencana eksekusi lengkap ada di `results/10_plan_*.txt`.
