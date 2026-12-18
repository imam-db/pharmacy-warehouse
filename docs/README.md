# Peta dokumen

| Dokumen | Isi |
| --- | --- |
| [../CHANGELOG.md](../CHANGELOG.md) | **Apa** yang berubah, per perubahan atau PR; yang terbaru di atas |
| [adr/](adr/README.md) | **Kenapa** keputusan besar diambil |
| [specs/](specs/) | Rincian teknis fitur, ditulis sebelum implementasi |
| [roadmap.md](roadmap.md) | Rencana per fase dan statusnya |
| [erd-oltp.md](erd-oltp.md) | ERD skema OLTP Postgres |
| [star-schema.md](star-schema.md) | Alur data, diagram star schema, dan grain setiap fakta |
| [architecture.svg](architecture.svg) | Diagram arsitektur untuk README dan kartu portfolio |
| [../analysis/README.md](../analysis/README.md) | Temuan 10 analisis bisnis |

## Alur kerja

1. Fitur menengah ke atas: tulis atau perbarui spesifikasi di `docs/specs/` dulu.
2. Keputusan yang sulit diubah nanti: tulis ADR baru (jangan ubah ADR yang sudah diterima).
3. Kerjakan di branch, perbarui `CHANGELOG.md` di commit yang sama, perbarui status di `roadmap.md`.
