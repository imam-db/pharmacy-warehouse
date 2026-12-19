{#
  All unique versions of a row from raw (append-only), one row per (key, updated_at).

  Raw can hold the same version more than once if an extract repeats a range
  after a failure; keep the one seen first. Deduplication happens in a subquery
  first, because window functions are evaluated before QUALIFY. Extra columns:
    version_no   — version sequence per key, starting at 1
    is_latest    — latest version per key (= OLTP state at the last extract)
#}
{% macro raw_versions(table_name, key) -%}
    select
        *,
        row_number() over (partition by {{ key }} order by updated_at) as version_no,
        row_number() over (partition by {{ key }} order by updated_at desc) = 1 as is_latest
    from (
        select *
        from {{ source('raw', table_name) }}
        -- max_extract_batch: build the warehouse as if only extracts up to this batch had
        -- run (used to test the incremental model against a full refresh).
        where _batch_id <= {{ var('max_extract_batch', 999999999) }}
        qualify row_number() over (partition by {{ key }}, updated_at order by _batch_id) = 1
    )
{%- endmacro %}
