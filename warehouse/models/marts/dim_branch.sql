-- Branch dimension, SCD Type 1 (latest values).

select
    md5(cast(b.branch_id as varchar)) as branch_key,
    b.branch_id,
    b.branch_code,
    b.branch_name,
    b.branch_type,
    c.city_name,
    c.province,
    b.opened_on,
    b.deleted_at is not null as is_closed
from {{ ref('stg_branch') }} as b
left join {{ ref('stg_city') }} as c
    on c.city_id = b.city_id and c.is_latest
where b.is_latest
