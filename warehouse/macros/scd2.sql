{#
  Ubah deretan "state" sebuah entitas menjadi rentang SCD Type 2 (ADR 0004).

  states        : nama CTE berisi satu baris per (natural_key, changed_at) dengan atribut saat itu
  natural_key   : kolom kunci natural
  tracked       : atribut yang riwayatnya dicatat; perubahan atribut lain tidak membuat versi baru
  changed_at    : waktu state mulai berlaku

  State berurutan dengan atribut yang sama dipadatkan menjadi satu versi, supaya
  perubahan kolom yang tidak dilacak (mis. nomor telepon) tidak membuat versi palsu.
  Hasil: kolom states + valid_from, valid_to (versi terakhir = var scd_end_of_time), is_current.
#}
{% macro scd2_ranges(states, natural_key, tracked, changed_at='changed_at') -%}
    select
        * exclude (_attr_hash),
        {{ changed_at }} as valid_from,
        coalesce(
            lead({{ changed_at }}) over (partition by {{ natural_key }} order by {{ changed_at }}),
            cast('{{ var("scd_end_of_time") }}' as timestamptz)
        ) as valid_to,
        lead({{ changed_at }}) over (partition by {{ natural_key }} order by {{ changed_at }}) is null as is_current
    from (
        select *
        from (
            select
                *,
                md5(concat_ws('|'
                    {%- for col in tracked %}, coalesce(cast({{ col }} as varchar), '<null>'){% endfor %}
                )) as _attr_hash
            from {{ states }}
        )
        qualify coalesce(
            lag(_attr_hash) over (partition by {{ natural_key }} order by {{ changed_at }}) <> _attr_hash,
            true
        )
    )
{%- endmacro %}


{#
  Waktu mulai berlakunya sebuah versi di staging: versi pertama berlaku sejak baris
  dibuat (created_at), versi berikutnya sejak diubah (updated_at).
#}
{% macro effective_from(alias) -%}
    case when {{ alias }}.version_no = 1 then {{ alias }}.created_at else {{ alias }}.updated_at end
{%- endmacro %}
