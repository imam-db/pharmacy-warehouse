-- Member dimension, SCD Type 2 (city, tier, deleted status). Identity attributes use the
-- latest value (SCD Type 1). Special row member_id = -1 for non-member customers.

with latest as (
    select
        m.member_id,
        m.member_no,
        m.member_name,
        m.gender,
        m.birth_year,
        m.registered_at,
        b.branch_code as registered_branch_code
    from {{ ref('stg_member') }} as m
    left join {{ ref('stg_branch') }} as b
        on b.branch_id = m.registered_branch_id and b.is_latest
    where m.is_latest
)

select
    {{ version_key('v.member_id', 'v.valid_from') }} as member_key,
    v.member_id,
    l.member_no,
    l.member_name,
    l.gender,
    l.birth_year,
    l.registered_at,
    {{ to_local('l.registered_at') }}::date as registered_date,
    date_trunc('month', {{ to_local('l.registered_at') }})::date as cohort_month,
    l.registered_branch_code,
    v.city_name,
    v.province,
    v.member_tier,
    v.is_deleted,
    true as is_member,
    v.valid_from,
    v.valid_to,
    v.is_current
from {{ ref('int_member_versions') }} as v
inner join latest as l on l.member_id = v.member_id

union all

select
    '-1' as member_key,
    -1 as member_id,
    null as member_no,
    'Bukan member' as member_name,
    null as gender,
    null as birth_year,
    null as registered_at,
    null as registered_date,
    null as cohort_month,
    null as registered_branch_code,
    null as city_name,
    null as province,
    null as member_tier,
    false as is_deleted,
    false as is_member,
    cast('1900-01-01 00:00:00+00' as timestamptz) as valid_from,
    cast('{{ var("scd_end_of_time") }}' as timestamptz) as valid_to,
    true as is_current
