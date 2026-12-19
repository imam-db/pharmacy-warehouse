# 10_oltp_vs_star

SQL: [`oltp.sql`](../10_oltp_vs_star/oltp.sql) (Postgres), [`star.sql`](../10_oltp_vs_star/star.sql) (DuckDB). Execution plans: [`10_plan_oltp_postgres.txt`](10_plan_oltp_postgres.txt), [`10_plan_star_duckdb.txt`](10_plan_star_duckdb.txt).

## Query shape and execution time

| | OLTP (Postgres) | Star schema (DuckDB) |
| --- | --- | --- |
| SQL lines | 15 | 13 |
| Join | 6 | 4 |
| Result rows | 1,248 | 1,216 |
| Time (median of 5 runs) | 964 ms | 34 ms |

## Total net sales

| OLTP | Star | Difference |
| --- | --- | --- |
| 7,919,080,365 | 7,919,080,365 | 0 |

## Categories that differ (current category vs category at transaction time)

| Category | OLTP (million) | Star (million) | Difference (million) |
| --- | --- | --- | --- |
| Imunomodulator | 1,169.48 | 692.56 | -476.92 |
| Vitamin & Suplemen | 2,082.55 | 2,559.47 | +476.92 |
