# 03_kinerja_supplier

SQL: [`03_kinerja_supplier.sql`](../03_kinerja_supplier.sql)

## Lead time, keterlambatan dari janji, dan kurang kirim per supplier

| supplier | lead_janji_hari | baris_po | lead_rata2_hari | lead_p90_hari | terlambat_pct | rata2_hari_telat | kurang_kirim_pct | hari_menunggu_sisa | hari_sampai_bayar |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PBF-04 | 4 | 186 | 4,5 | 7 | 24,7 | 2,8 | 10,2 | 4,3 | 30 |
| PBF-02 | 3 | 225 | 3,2 | 4 | 13,8 | 2,6 | 4,4 | 2,7 | 30 |
| PBF-03 | 3 | 168 | 3,1 | 3 | 8,9 | 3,6 | 10,7 | 3,9 | 30 |
| PBF-01 | 2 | 280 | 2 | 2 | 6,4 | 2,8 | 3,6 | 3,9 | 30 |
| PBF-06 | 2 | 215 | 2 | 2 | 5,6 | 2,7 | 3,3 | 4,1 | 30 |
| PBF-05 | 4 | 205 | 4 | 4 | 4,9 | 3,3 | 7,8 | 4,2 | 30 |

## Lead time dan keterlambatan per bulan pemesanan (musim hujan November–Maret)

| bulan | nama_bulan | musim_hujan | baris_po | lead_rata2_hari | terlambat_pct |
| --- | --- | --- | --- | --- | --- |
| 1 | Januari | ya | 137 | 2,69 | 2,9 |
| 2 | Februari | ya | 99 | 2,98 | 5,1 |
| 3 | Maret | ya | 105 | 3,11 | 9,5 |
| 4 | April | tidak | 100 | 2,9 | 6 |
| 5 | Mei | tidak | 111 | 3,04 | 10,8 |
| 6 | Juni | tidak | 98 | 3,02 | 8,2 |
| 7 | Juli | tidak | 104 | 3,24 | 17,3 |
| 8 | Agustus | tidak | 110 | 2,75 | 2,7 |
| 9 | September | tidak | 107 | 3,24 | 15,9 |
| 10 | Oktober | tidak | 108 | 3,02 | 12 |
| 11 | November | ya | 105 | 3,31 | 17,1 |
| 12 | Desember | ya | 95 | 3,27 | 18,9 |
