# 06_segmentasi_rfm

SQL: [`06_segmentasi_rfm.sql`](../06_segmentasi_rfm.sql)

## Segmentasi RFM member per 31 Desember 2025, dibandingkan dengan tier member

| segmen | member | member_pct | pendapatan_pct | recency_median_hari | transaksi_rata2 | belanja_rata2_ribu | silver_gold_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 Champions | 914 | 17,4 | 42,1 | 6 | 31,6 | 1.270,0 | 53,3 |
| 2 Loyal | 1.146 | 21,9 | 22,5 | 36 | 13,8 | 542 | 15,4 |
| 3 Baru / potensial | 676 | 12,9 | 2,5 | 9 | 2,5 | 103 | 0 |
| 4 Berisiko hilang | 1.082 | 20,7 | 27,3 | 198 | 18,1 | 697 | 28,1 |
| 5 Tidur | 1.014 | 19,4 | 4 | 219 | 2,7 | 108 | 3,6 |
| 6 Perlu perhatian | 406 | 7,8 | 1,6 | 53 | 2,5 | 105 | 0 |

## Tier member vs skor RFM: apakah tier (berbasis akumulasi belanja) mencerminkan nilai member saat ini?

| tier | member | skor_r | skor_f | skor_m | tidak_aktif_pct |
| --- | --- | --- | --- | --- | --- |
| silver | 848 | 3,25 | 4,72 | 4,78 | 33,8 |
| gold | 156 | 3,28 | 4,63 | 4,62 | 34,6 |
| basic | 4.234 | 2,94 | 2,59 | 2,58 | 41,5 |
