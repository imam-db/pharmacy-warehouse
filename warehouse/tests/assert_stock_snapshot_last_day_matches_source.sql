-- The last day's snapshot must equal the latest stock_batch state in the source.

with last_snapshot as (
    select
        branch_key,
        batch_key,
        qty_on_hand
    from {{ ref('fct_stock_daily') }}
    where snapshot_date = (select max(sd.snapshot_date) from {{ ref('fct_stock_daily') }} as sd)
),

source as (
    select
        md5(cast(branch_id as varchar)) as branch_key,
        md5(cast(batch_id as varchar)) as batch_key,
        qty_on_hand
    from {{ ref('stg_stock_batch') }}
    where is_latest and qty_on_hand > 0
)

select
    coalesce(s.branch_key, l.branch_key) as branch_key,
    coalesce(s.batch_key, l.batch_key) as batch_key,
    s.qty_on_hand as source_qty,
    l.qty_on_hand as snapshot_qty
from source as s
full outer join last_snapshot as l on l.branch_key = s.branch_key and l.batch_key = s.batch_key
where s.qty_on_hand is distinct from l.qty_on_hand
