-- Supplier (PBF) dimension, SCD Type 1.

select
    md5(cast(s.supplier_id as varchar)) as supplier_key,
    s.supplier_id,
    s.supplier_code,
    s.supplier_name,
    c.city_name,
    c.province,
    s.typical_lead_days,
    s.deleted_at is not null as is_inactive
from {{ ref('stg_supplier') }} as s
left join {{ ref('stg_city') }} as c
    on c.city_id = s.city_id and c.is_latest
where s.is_latest
