# Roadmap

Rincian teknis: [specs/pharmacy-warehouse.md](specs/pharmacy-warehouse.md).

| Fase | Isi | Status |
| --- | --- | --- |
| 0 | Fondasi dokumen: spesifikasi, ADR awal, roadmap | Selesai |
| 1 | OLTP: Docker Compose Postgres, DDL skema `pharmacy`, ERD | Selesai |
| 2 | Simulator: master data, jam simulasi, penjualan, PO, batch/FEFO, data telat, perubahan master; pytest invarian | Selesai |
| 3 | Extract incremental ke `raw` DuckDB (watermark `updated_at`) | Selesai |
| 4 | dbt: staging, intermediate, dimensi (termasuk SCD2 dari raw) | Selesai |
| 5 | dbt: empat tabel fakta, tes generic dan rekonsiliasi | Selesai |
| 6 | Analisis: 10 pertanyaan bisnis, perbandingan OLTP vs. star schema | Selesai |
| 7 | CI GitHub Actions; deploy dbt docs sebagai situs statis | Selesai |
| 8 | README final, diagram, kartu portfolio di vvizh | Selesai (kartu live di vvizh, PR imam-db/vvizh#28) |
| 9 | Ekspor untuk situs warehouse.vvizh.com (kontrak v1, spesifikasi di repo vvizh-warehouse) | Selesai |

## Pengembangan lanjutan (belum dijadwalkan)

- CDC berbasis log (Debezium) sebagai pengganti watermark
- Orkestrator (Dagster) bila pipeline bertambah
- Dashboard ringan di atas marts
