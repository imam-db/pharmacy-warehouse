# Architecture Decision Records

Catatan **kenapa** keputusan besar diambil. ADR yang sudah diterima tidak diubah isinya; bila keputusan berubah, tulis ADR baru dan tandai yang lama "Digantikan oleh NNNN". Templat: [templat.md](templat.md).

| No. | Judul | Status | Tanggal |
| --- | --- | --- | --- |
| [0001](0001-stack-postgres-duckdb-dbt.md) | Stack: Postgres sebagai OLTP, DuckDB sebagai warehouse, dbt untuk transformasi | Diterima | 2026-12-17 |
| [0002](0002-pemodelan-dimensional-kimball.md) | Pemodelan dimensional Kimball (star schema) untuk lapisan marts | Diterima | 2026-12-17 |
| [0003](0003-data-sintetis-dengan-jam-simulasi.md) | Data sintetis dari simulator dengan jam simulasi dan seed tetap | Diterima | 2026-12-17 |
| [0004](0004-raw-append-only-dan-scd2-dari-raw.md) | Lapisan raw append-only, dan SCD2 dibangun dari riwayat raw | Diterima | 2026-12-17 |
| [0005](0005-konvensi-kunci-dan-rentang-dimensi.md) | Konvensi kunci dan rentang waktu dimensi | Diterima | 2026-12-17 |
