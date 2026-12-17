{#
  Semua versi unik sebuah baris dari raw (append-only), satu baris per (kunci, updated_at).

  Raw bisa berisi versi yang sama lebih dari sekali bila extract mengulang rentang
  setelah gagal; ambil yang pertama kali terlihat. Dedup dilakukan di subquery lebih
  dulu, karena window function dievaluasi sebelum QUALIFY. Kolom tambahan:
    version_no   — urutan versi per kunci, mulai 1
    is_latest    — versi terbaru per kunci (= state OLTP saat extract terakhir)
#}
{% macro raw_versions(table_name, key) -%}
    select
        *,
        row_number() over (partition by {{ key }} order by updated_at) as version_no,
        row_number() over (partition by {{ key }} order by updated_at desc) = 1 as is_latest
    from (
        select *
        from {{ source('raw', table_name) }}
        -- max_extract_batch: bangun warehouse seolah-olah hanya extract s.d. batch ini yang sudah
        -- jalan (dipakai untuk menguji model incremental terhadap full refresh).
        where _batch_id <= {{ var('max_extract_batch', 999999999) }}
        qualify row_number() over (partition by {{ key }}, updated_at order by _batch_id) = 1
    )
{%- endmacro %}
