# 0001. Stack: Postgres sebagai OLTP, DuckDB sebagai warehouse, dbt untuk transformasi

- Status: Diterima
- Tanggal: 2026-12-17

## Konteks

Proyek ini adalah showcase. Reviewer (perekrut, engineer lain) harus bisa menjalankannya sendiri tanpa akun cloud dan tanpa biaya, idealnya dengan Docker dan satu perintah. Di saat yang sama stack-nya harus mencerminkan praktik industri.

## Keputusan

- **OLTP**: Postgres 16 di Docker, karena paling umum dipakai sebagai database aplikasi.
- **Warehouse**: DuckDB (satu file), engine kolumnar yang cepat untuk analitik dan tidak perlu server.
- **Transformasi**: dbt-core dengan adapter dbt-duckdb, untuk lapisan model, tes, dokumentasi, dan lineage.
- **Simulator dan extract**: Python 3.12 dengan uv.
- **Kualitas**: pytest, tes dbt, SQLFluff; dijalankan di GitHub Actions.

## Pilihan lain yang ditimbang

- **Snowflake / BigQuery**: paling "industri", tapi butuh akun dan bisa berbayar; reviewer tidak bisa menjalankan ulang.
- **Postgres juga sebagai warehouse**: lebih sederhana (satu engine), tapi tidak menunjukkan perbedaan OLTP baris vs. OLAP kolumnar, yang justru jadi poin cerita proyek.
- **ClickHouse**: kuat, tapi perlu server tambahan dan dialeknya lebih jauh dari SQL standar.

## Akibat

- Seluruh pipeline jalan lokal dan di CI tanpa rahasia (secret).
- Model dbt ditulis dengan SQL yang sebisa mungkin portabel, sehingga pindah ke warehouse cloud nanti cukup ganti adapter dan sedikit penyesuaian dialek.
- DuckDB hanya satu penulis dalam satu waktu; cukup untuk proyek ini, tidak untuk tim besar.
