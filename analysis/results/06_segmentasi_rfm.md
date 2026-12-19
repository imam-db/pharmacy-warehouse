# 06_segmentasi_rfm

SQL: [`06_segmentasi_rfm.sql`](../06_segmentasi_rfm.sql)

## RFM segmentation of members as of 31 December 2025, compared with member tier

| segmen | member | member_pct | pendapatan_pct | recency_median_hari | transaksi_rata2 | belanja_rata2_ribu | silver_gold_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 Champions | 911 | 17.4 | 41.9 | 6 | 31.6 | 1,268.0 | 53.3 |
| 2 Loyal | 1,143 | 21.8 | 22.5 | 35 | 14 | 544 | 15.5 |
| 3 Baru / potensial | 671 | 12.8 | 2.5 | 9 | 2.4 | 104 | 0 |
| 4 Berisiko hilang | 1,088 | 20.8 | 27.4 | 198 | 18 | 694 | 27.9 |
| 5 Tidur | 1,008 | 19.2 | 4 | 221 | 2.7 | 108 | 3.7 |
| 6 Perlu perhatian | 417 | 8 | 1.7 | 54 | 2.6 | 112 | 0 |

## Member tier vs RFM score: does the tier (based on accumulated spend) reflect the member's current value?

| tier | member | skor_r | skor_f | skor_m | tidak_aktif_pct |
| --- | --- | --- | --- | --- | --- |
| silver | 848 | 3.24 | 4.72 | 4.78 | 33.8 |
| gold | 156 | 3.28 | 4.62 | 4.62 | 34.6 |
| basic | 4,234 | 2.94 | 2.59 | 2.58 | 41.5 |
