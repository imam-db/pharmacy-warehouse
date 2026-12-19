{#
  Turn a sequence of entity "states" into SCD Type 2 ranges (ADR 0004).

  states        : name of a CTE holding one row per (natural_key, changed_at) with the attributes at that time
  natural_key   : natural key column
  tracked       : attributes whose history is kept; changes to other attributes do not create a new version
  changed_at    : time the state takes effect

  Consecutive states with the same attributes are collapsed into one version, so a
  change to an untracked column (e.g. phone number) does not create a false version.
  Result: the states columns + valid_from, valid_to (last version = var scd_end_of_time), is_current.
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
  Time a version takes effect in staging: the first version applies from when the row
  was created (created_at), later versions from when they were changed (updated_at).
#}
{% macro effective_from(alias) -%}
    case when {{ alias }}.version_no = 1 then {{ alias }}.created_at else {{ alias }}.updated_at end
{%- endmacro %}
