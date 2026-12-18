# 07_rekomendasi_transfer

SQL: [`07_rekomendasi_transfer.sql`](../07_rekomendasi_transfer.sql)

## Rekomendasi transfer stok mendekati kedaluwarsa ke cabang yang lebih cepat menjualnya

| dari | ke | sku | produk | hari_ke_kedaluwarsa | stok_asal | kelebihan | laju_jual_tujuan_per_hari | qty_transfer | nilai_diselamatkan_ribu |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| YOG-01 | SBY-01 | PRD-0011 | Natrium Diklofenak 1% gel | 46 | 10 | 10 | 0,8 | 10 | 242 |
| YOG-01 | JKT-01 | PRD-0090 | Ofloksasin 0,3% tetes telinga | 38 | 4 | 4 | 0,6 | 4 | 118 |
| JKT-01 | SBY-01 | PRD-0011 | Natrium Diklofenak 1% gel | 46 | 3 | 3 | 0,8 | 3 | 73 |
| JKT-02 | SBY-01 | PRD-0014 | Tramadol 50 mg kapsul | 86 | 6 | 6 | 0,37 | 6 | 71 |
| BDG-02 | BDG-01 | PRD-0040 | Kotrimoksazol 240 mg/5 ml suspensi | 56 | 5 | 5 | 0,37 | 5 | 66 |
| JKT-02 | SBY-01 | PRD-0068 | Domperidon 5 mg/5 ml suspensi | 39 | 3 | 3 | 0,4 | 3 | 63 |
| YOG-01 | JKT-01 | PRD-0042 | Doksisiklin 100 mg kapsul | 26 | 6 | 4 | 0,83 | 4 | 47 |
| JKT-02 | JKT-01 | PRD-0042 | Doksisiklin 100 mg kapsul | 26 | 3 | 3 | 0,83 | 3 | 35 |
| SBY-01 | JKT-01 | PRD-0124 | Betahistin 6 mg tablet | 25 | 3 | 3 | 1,6 | 3 | 34 |
| SBY-01 | JKT-01 | PRD-0090 | Ofloksasin 0,3% tetes telinga | 54 | 1 | 1 | 0,6 | 1 | 30 |
| JKT-01 | BDG-01 | PRD-0040 | Kotrimoksazol 240 mg/5 ml suspensi | 56 | 3 | 2 | 0,37 | 2 | 27 |
| SBY-02 | BDG-01 | PRD-0040 | Kotrimoksazol 240 mg/5 ml suspensi | 56 | 3 | 2 | 0,37 | 2 | 27 |
| SBY-01 | JKT-01 | PRD-0088 | Kloramfenikol 1% salep mata | 34 | 2 | 2 | 1,43 | 2 | 19 |
| YOG-01 | JKT-02 | PRD-0022 | Ambroksol 15 mg/5 ml sirup | 120 | 5 | 1 | 1,23 | 1 | 17 |
| GDG-01 | JKT-01 | PRD-0080 | Ketokonazol 200 mg tablet | 20 | 30 | 19 | 0,27 | 1 | 13 |
