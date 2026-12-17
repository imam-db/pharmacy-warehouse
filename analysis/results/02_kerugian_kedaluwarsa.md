# 02_kerugian_kedaluwarsa

SQL: [`02_kerugian_kedaluwarsa.sql`](../02_kerugian_kedaluwarsa.sql)

## Kerugian kedaluwarsa per supplier, dibandingkan dengan porsi batch berumur pendek yang dikirimnya

| supplier | batch_diterima | batch_umur_pendek_pct | kejadian_kedaluwarsa | qty_dibuang | kerugian_juta | kerugian_per_pembelian_pct |
| --- | --- | --- | --- | --- | --- | --- |
| PBF-04 | 242 | 15,7 | 15 | 113 | 2,39 | 0,27 |
| PBF-01 | 343 | 6,7 | 17 | 97 | 1,76 | 0,18 |
| PBF-02 | 281 | 9,6 | 18 | 110 | 1,75 | 0,18 |
| PBF-03 | 226 | 7,1 | 15 | 82 | 1,11 | 0,12 |
| PBF-05 | 267 | 8,2 | 12 | 56 | 1,08 | 0,09 |
| PBF-06 | 266 | 9,4 | 5 | 25 | 0,4 | 0,03 |

## Peluang sebuah batch berakhir kedaluwarsa: batch umur pendek vs normal saat diterima

| umur_pendek_saat_diterima | batch | batch_kedaluwarsa | peluang_kedaluwarsa_pct |
| --- | --- | --- | --- |
| tidak | 1.474 | 12 | 0,8 |
| ya | 151 | 39 | 25,8 |

## Kerugian kedaluwarsa per kategori dan bentuk sediaan

| kategori | bentuk | kejadian | kerugian_juta |
| --- | --- | --- | --- |
| Kardiovaskular | tablet | 11 | 1,13 |
| Sistem Saraf | tablet | 9 | 0,98 |
| Antialergi | tablet | 6 | 0,9 |
| Kulit | krim | 10 | 0,81 |
| Batuk & Flu | inhaler | 1 | 0,79 |
| Vitamin & Suplemen | kapsul | 1 | 0,65 |
| Saluran Cerna | tablet | 5 | 0,48 |
| Antidiabetes | tablet | 5 | 0,42 |
| Antialergi | sirup | 2 | 0,36 |
| Analgesik & Antipiretik | gel | 2 | 0,27 |
