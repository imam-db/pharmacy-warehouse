# 04_margin_kenaikan_harga

SQL: [`04_margin_kenaikan_harga.sql`](../04_margin_kenaikan_harga.sql)

## Margin and volume per category before vs after the first price increase

| kategori | produk_naik_harga | margin_sebelum_pct | margin_sesudah_pct | qty_per_hari_sebelum | qty_per_hari_sesudah | perubahan_volume_pct |
| --- | --- | --- | --- | --- | --- | --- |
| Vitamin & Suplemen | 8 | 30.2 | 31.4 | 112.6 | 110.8 | -1.6 |
| Analgesik & Antipiretik | 7 | 28.4 | 34.7 | 90.7 | 86.4 | -4.7 |
| Antibiotik | 7 | 30.7 | 36 | 18.8 | 16.9 | -10.1 |
| Batuk & Flu | 7 | 33.7 | 36.8 | 182.1 | 190 | 4.3 |
| Saluran Cerna | 7 | 33.2 | 36.6 | 49 | 49.4 | 0.9 |
| Kulit | 6 | 29.9 | 37 | 23.3 | 23.7 | 1.4 |
| Sistem Saraf | 6 | 28.2 | 33.8 | 7.7 | 7.9 | 1.8 |
| Antidiabetes | 5 | 27.6 | 33.5 | 16.5 | 16.2 | -1.6 |
| Obat Luar & P3K | 5 | 28 | 31.5 | 106.7 | 116 | 8.7 |
| Antialergi | 3 | 35.9 | 36.7 | 14.7 | 15 | 2 |
| Kardiovaskular | 2 | 26.5 | 27.7 | 8.4 | 8.8 | 4.6 |
| Mata & THT | 2 | 24.3 | 28.9 | 16.5 | 16.1 | -2.4 |
| Imunomodulator | 1 | 32.7 | 35.8 | 12.1 | 12.1 | -0.4 |

## Why SCD2 matters: yearly revenue computed with the latest price (SCD1) vs the price in effect at the time of the sale

| pendapatan_aktual_miliar | pendapatan_harga_terbaru_miliar | selisih_pct |
| --- | --- | --- |
| 7.92 | 8.18 | 3.34 |
