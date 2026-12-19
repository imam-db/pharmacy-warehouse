{#
  Generic test: the combination of columns must be unique.
#}
{% test unique_combination(model, columns) %}
    select {{ columns | join(', ') }}, count(*) as n
    from {{ model }}
    group by {{ columns | join(', ') }}
    having count(*) > 1
{% endtest %}


{#
  Generic test for SCD Type 2 dimensions. Per natural key:
    * valid_from < valid_to in every version
    * versions follow each other without gaps or overlaps (valid_to = valid_from of the next version)
    * the last version is valid until the end of time and is the only one that is is_current
  Special member rows (negative natural key, e.g. "Not a member") are excluded.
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
    select nk, valid_from, 'gap or overlap' from versions where next_from is not null and next_from <> valid_to
    union all
    select nk, valid_from, 'last version is not open-ended' from versions
     where next_from is null and (valid_to <> cast('{{ var("scd_end_of_time") }}' as timestamptz) or not is_current)
    union all
    select nk, valid_from, 'is_current on an old version' from versions where next_from is not null and is_current
{% endtest %}
