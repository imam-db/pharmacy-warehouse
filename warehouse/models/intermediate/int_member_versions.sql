-- SCD2 versions of members. Tracked: home city, tier, and deleted status (a soft delete closes
-- the active version and opens a last version with is_deleted = true). Name and phone
-- are not tracked: the dimension uses the latest value.

with states as (
    select
        m.member_id,
        {{ effective_from('m') }} as changed_at,
        m.city_id,
        c.city_name,
        c.province,
        m.member_tier,
        m.deleted_at is not null as is_deleted
    from {{ ref('stg_member') }} as m
    left join {{ ref('stg_city') }} as c
        on c.city_id = m.city_id and c.is_latest
)

{{ scd2_ranges('states', 'member_id', ['city_id', 'member_tier', 'is_deleted']) }}
