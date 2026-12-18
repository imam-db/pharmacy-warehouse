# 01_stok_mendekati_kedaluwarsa

SQL: [`01_stok_mendekati_kedaluwarsa.sql`](../01_stok_mendekati_kedaluwarsa.sql)

## Nilai stok (harga pokok) yang kedaluwarsa dalam 30, 60, dan 90 hari, per cabang

| cabang | tipe | nilai_stok_juta | exp_30_hari_juta | exp_60_hari_juta | exp_90_hari_juta | porsi_90_hari_pct |
| --- | --- | --- | --- | --- | --- | --- |
| YOG-01 | store | 23,8 | 0,28 | 0,64 | 0,64 | 2,7 |
| JKT-02 | store | 27,8 | 0,31 | 0,37 | 0,44 | 1,6 |
| SBY-01 | store | 27 | 0,15 | 0,22 | 0,22 | 0,8 |
| SBY-02 | store | 23,9 | 0,14 | 0,18 | 0,18 | 0,8 |
| BDG-02 | store | 28,5 | 0 | 0,14 | 0,19 | 0,7 |
| GDG-01 | warehouse | 383,8 | 0,39 | 0,39 | 1,48 | 0,4 |
| JKT-01 | store | 35,7 | 0 | 0,11 | 0,11 | 0,3 |
| BDG-01 | store | 37,5 | 0,08 | 0,08 | 0,08 | 0,2 |
| JKT-03 | store | 25,5 | 0 | 0 | 0 | 0 |

## Sepuluh produk dengan nilai stok terbesar yang kedaluwarsa dalam 90 hari (semua cabang)

| sku | produk | bentuk | cabang | qty | hari_tercepat | nilai_juta |
| --- | --- | --- | --- | --- | --- | --- |
| PRD-0107 | Glimepirid 1 mg tablet | tablet | 2 | 144 | 89 | 1,13 |
| PRD-0080 | Ketokonazol 200 mg tablet | tablet | 4 | 55 | 20 | 0,71 |
| PRD-0011 | Natrium Diklofenak 1% gel | gel | 4 | 17 | 30 | 0,41 |
| PRD-0016 | Kodein 20 mg tablet | tablet | 1 | 7 | 15 | 0,18 |
| PRD-0090 | Ofloksasin 0,3% tetes telinga | tetes telinga | 3 | 6 | 38 | 0,18 |
| PRD-0040 | Kotrimoksazol 240 mg/5 ml suspensi | suspensi | 3 | 11 | 56 | 0,15 |
| PRD-0042 | Doksisiklin 100 mg kapsul | kapsul | 3 | 13 | 26 | 0,15 |
| PRD-0032 | Amoksisilin 125 mg/5 ml sirup kering | sirup kering | 1 | 7 | 7 | 0,1 |
| PRD-0113 | Setirizin 5 mg/5 ml sirup | sirup | 1 | 5 | 6 | 0,1 |
| PRD-0014 | Tramadol 50 mg kapsul | kapsul | 1 | 6 | 86 | 0,07 |
