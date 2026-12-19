# 08_resep_dan_jam_sibuk

SQL: [`08_resep_dan_jam_sibuk.sql`](../08_resep_dan_jam_sibuk.sql)

## Share of sales with vs without a prescription per branch

| cabang | kota | transaksi | transaksi_resep_pct | penjualan_resep_pct | nilai_transaksi_resep_ribu | nilai_transaksi_bebas_ribu | member_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| JKT-02 | Jakarta | 25,382 | 18 | 24.1 | 45 | 31 | 35.1 |
| JKT-03 | Jakarta | 20,233 | 17.4 | 23.5 | 51 | 35 | 35 |
| SBY-01 | Surabaya | 30,862 | 17.8 | 23.2 | 44 | 32 | 35.1 |
| JKT-01 | Jakarta | 33,264 | 18.1 | 22.6 | 48 | 36 | 35 |
| BDG-02 | Bandung | 17,789 | 18 | 22.4 | 61 | 46 | 35.4 |
| SBY-02 | Surabaya | 20,359 | 17.9 | 21.9 | 49 | 38 | 34.8 |
| BDG-01 | Bandung | 27,943 | 17.6 | 20.8 | 54 | 44 | 34.9 |
| YOG-01 | Yogyakarta | 23,090 | 17.8 | 20.7 | 50 | 42 | 35.3 |

## Peak hours: share of sales per hour (WIB), weekdays vs weekends, all stores

| jam | hari_kerja_pct | akhir_pekan_pct |
| --- | --- | --- |
| 7 | 1.9 | 1.9 |
| 8 | 4.8 | 4.7 |
| 9 | 8.8 | 8.7 |
| 10 | 9.6 | 9.6 |
| 11 | 8.7 | 8.4 |
| 12 | 6.5 | 6.7 |
| 13 | 5.8 | 5.7 |
| 14 | 5.9 | 5.8 |
| 15 | 5.7 | 5.9 |
| 16 | 6.7 | 6.7 |
| 17 | 8.7 | 8.5 |
| 18 | 9.7 | 9.7 |
| 19 | 8.5 | 8.7 |
| 20 | 5.7 | 5.9 |
| 21 | 2.9 | 2.9 |

## Busiest hour per branch and the average number of sales in that hour

| cabang | jam_tersibuk | transaksi_di_jam_tersibuk | transaksi_per_hari |
| --- | --- | --- | --- |
| JKT-01 | 18 | 8.8 | 91.8 |
| SBY-01 | 10 | 8.1 | 85.5 |
| BDG-01 | 18 | 7.5 | 77.7 |
| JKT-02 | 18 | 6.9 | 70.9 |
| YOG-01 | 10 | 6.2 | 65 |
| SBY-02 | 10 | 5.6 | 57.8 |
| JKT-03 | 18 | 5.4 | 57.5 |
| BDG-02 | 10 | 4.8 | 51.4 |
