# 09_dampak_kasir_offline

SQL: [`09_dampak_kasir_offline.sql`](../09_dampak_kasir_offline.sql)

## Seberapa banyak penjualan masuk telat karena kasir offline, per cabang

| cabang | transaksi | transaksi_telat | telat_pct | median_jam_telat | maks_jam_telat |
| --- | --- | --- | --- | --- | --- |
| JKT-02 | 25.500 | 986 | 3,87 | 12,7 | 43,2 |
| BDG-01 | 28.080 | 864 | 3,08 | 17,4 | 47 |
| JKT-03 | 20.331 | 552 | 2,72 | 17,7 | 46,1 |
| JKT-01 | 33.435 | 783 | 2,34 | 15,4 | 41,9 |
| BDG-02 | 17.883 | 386 | 2,16 | 17,5 | 39,1 |
| YOG-01 | 23.188 | 447 | 1,93 | 14,3 | 45,3 |
| SBY-02 | 20.469 | 279 | 1,36 | 13,8 | 43 |
| SBY-01 | 31.008 | 201 | 0,65 | 7 | 13 |

## Revisi laporan harian: penjualan bersih yang terlihat di laporan pagi berikutnya vs angka final

| hari | revisi_rata2_pct | revisi_maks_pct | hari_revisi_di_atas_1pct | hari_revisi_naik | hari_revisi_turun | revisi_bersih_setahun_juta |
| --- | --- | --- | --- | --- | --- | --- |
| 364 | 1,97 | 25,94 | 101 | 61 | 283 | 77,7 |

## Lima hari dengan revisi terbesar

| tanggal | laporan_pagi_juta | final_juta | revisi_pct | transaksi_masuk_telat | transaksi_void_besoknya |
| --- | --- | --- | --- | --- | --- |
| 2025-03-22 | 17,61 | 22,18 | 25,94 | 91 | 1 |
| 2025-09-21 | 16,8 | 20,17 | 20,08 | 92 | 3 |
| 2025-04-24 | 17,62 | 21,11 | 19,83 | 94 | 3 |
| 2025-01-23 | 17,8 | 21,21 | 19,15 | 85 | 3 |
| 2025-01-31 | 18,93 | 22,23 | 17,43 | 66 | 4 |
