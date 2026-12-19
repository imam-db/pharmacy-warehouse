-- Periodic snapshot fact of stock. Grain: one batch at one branch at the end of one day (WIB),
-- only for positions with stock > 0.
--
-- The source is the stock_batch version history in raw: the daily extract captures the end-of-day
-- state of every stock row that changed. That state holds until the next version, so
-- days without changes are filled from the previous version. The snapshot stops at the
-- last complete day (the day before the last extract, which runs at 00:30).

with horizon as (
    select {{ to_local('max(extracted_at)') }}::date - 1 as last_day
    from {{ source('raw', '_extract_run') }}
    where batch_id <= {{ var('max_extract_batch', 999999999) }}
),

end_of_day as (
    select
        branch_id,
        batch_id,
        qty_on_hand,
        {{ to_local('updated_at') }}::date as as_of_date
    from {{ ref('stg_stock_batch') }}
    qualify row_number() over (
            partition by branch_id, batch_id, {{ to_local('updated_at') }}::date order by updated_at desc
        ) = 1
),

ranges as (
    select
        e.*,
        coalesce(
            lead(e.as_of_date) over (partition by e.branch_id, e.batch_id order by e.as_of_date),
            h.last_day + 1
        ) as next_date
    from end_of_day as e
    cross join horizon as h
    where e.as_of_date <= h.last_day
),

daily as (
    select
        d.date_key,
        d.date_day as snapshot_date,
        r.branch_id,
        r.batch_id,
        r.qty_on_hand
    from ranges as r
    inner join {{ ref('dim_date') }} as d
        on d.date_day >= r.as_of_date and d.date_day < r.next_date
    where r.qty_on_hand > 0
)

select
    daily.date_key,
    daily.snapshot_date,
    md5(cast(daily.branch_id as varchar)) as branch_key,
    dp.product_key,
    md5(cast(daily.batch_id as varchar)) as batch_key,
    md5(cast(b.supplier_id as varchar)) as supplier_key,
    daily.qty_on_hand,
    b.unit_cost,
    daily.qty_on_hand * b.unit_cost as stock_value,
    b.expiry_date,
    b.expiry_date - daily.snapshot_date as days_to_expiry,
    case
        when b.expiry_date - daily.snapshot_date <= 30 then '≤ 30 hari'
        when b.expiry_date - daily.snapshot_date <= 90 then '31–90 hari'
        when b.expiry_date - daily.snapshot_date <= 180 then '91–180 hari'
        else '> 180 hari'
    end as expiry_bucket
from daily
inner join {{ ref('stg_batch') }} as b on b.batch_id = daily.batch_id and b.is_latest
-- Product version in effect at the end of the snapshot day (just before midnight WIB).
left join {{ ref('dim_product') }} as dp
    on dp.product_id = b.product_id
        and timezone('{{ var("business_timezone") }}', cast((daily.snapshot_date + 1) as timestamp)) > dp.valid_from
        and timezone('{{ var("business_timezone") }}', cast((daily.snapshot_date + 1) as timestamp)) <= dp.valid_to
