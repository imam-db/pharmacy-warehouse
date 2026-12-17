# 10_oltp_vs_star

SQL: [`oltp.sql`](../10_oltp_vs_star/oltp.sql) (Postgres), [`star.sql`](../10_oltp_vs_star/star.sql) (DuckDB). Rencana eksekusi: [`10_plan_oltp_postgres.txt`](10_plan_oltp_postgres.txt), [`10_plan_star_duckdb.txt`](10_plan_star_duckdb.txt).

## Bentuk query dan waktu eksekusi

| | OLTP (Postgres) | Star schema (DuckDB) |
| --- | --- | --- |
| Baris SQL | 15 | 13 |
| Join | 6 | 4 |
| Baris hasil | 1.248 | 1.216 |
| Waktu (median 5×) | 2.138 ms | 74 ms |

## Total penjualan bersih

| OLTP | Star | Selisih |
| --- | --- | --- |
| 7.919.080.365 | 7.919.080.365 | 0 |

## Kategori dengan selisih (kategori saat ini vs kategori saat transaksi)

| Kategori | OLTP (juta) | Star (juta) | Selisih (juta) |
| --- | --- | --- | --- |
| Imunomodulator | 1.169,48 | 692,56 | -476,92 |
| Vitamin & Suplemen | 2.082,55 | 2.559,47 | +476,92 |
