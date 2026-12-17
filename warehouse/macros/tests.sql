{#
  Tes generik: kombinasi kolom harus unik.
#}
{% test unique_combination(model, columns) %}
    select {{ columns | join(', ') }}, count(*) as n
    from {{ model }}
    group by {{ columns | join(', ') }}
    having count(*) > 1
{% endtest %}


{#
  Tes generik untuk dimensi SCD Type 2. Per kunci natural:
    * valid_from < valid_to di setiap versi
    * versi berurutan tanpa celah dan tanpa tumpang tindih (valid_to = valid_from versi berikutnya)
    * versi terakhir berlaku sampai akhir zaman dan satu-satunya yang is_current
  Baris anggota khusus (kunci natural negatif, mis. "Bukan member") dikecualikan.
#}
{% test scd2_valid(model, natural_key) %}
    with versions as (
        select
            {{ natural_key }} as nk,
            valid_from,
            valid_to,
            is_current,
            lead(valid_from) over (partition by {{ natural_key }} order by valid_from) as next_from
        from {{ model }}
        where {{ natural_key }} >= 0
    )
    select nk, valid_from, 'valid_from >= valid_to' as problem from versions where valid_from >= valid_to
    union all
    select nk, valid_from, 'celah atau tumpang tindih' from versions where next_from is not null and next_from <> valid_to
    union all
    select nk, valid_from, 'versi terakhir tidak terbuka' from versions
     where next_from is null and (valid_to <> cast('{{ var("scd_end_of_time") }}' as timestamptz) or not is_current)
    union all
    select nk, valid_from, 'is_current di versi lama' from versions where next_from is not null and is_current
{% endtest %}
