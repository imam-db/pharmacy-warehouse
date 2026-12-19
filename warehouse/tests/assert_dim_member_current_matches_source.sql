-- The member version in effect now must equal the latest state in the source
-- (city, tier, deleted status), and every member in the source has exactly one current version.

with latest as (
    select
        m.member_id,
        c.city_name,
        m.member_tier,
        m.deleted_at is not null as is_deleted
    from {{ ref('stg_member') }} as m
    inner join {{ ref('stg_city') }} as c on c.city_id = m.city_id and c.is_latest
    where m.is_latest
),

current_version as (
    select
        member_id,
        city_name,
        member_tier,
        is_deleted
    from {{ ref('dim_member') }}
    where is_current and member_id >= 0
)

select
    coalesce(l.member_id, cv.member_id) as member_id,
    'differs or missing' as problem
from latest as l
full outer join current_version as cv on cv.member_id = l.member_id
where l.member_id is null
    or cv.member_id is null
    or l.city_name is distinct from cv.city_name
    or l.member_tier is distinct from cv.member_tier
    or l.is_deleted is distinct from cv.is_deleted
