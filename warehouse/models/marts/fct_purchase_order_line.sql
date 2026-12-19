-- Accumulating snapshot fact of purchasing. Grain: one purchase order row.
-- One row follows the whole PO cycle: ordered → first received → fully received → paid.
-- A milestone that has not happened uses date_key = -1 ("Belum terjadi", i.e. not yet happened). Rows are
-- updated on every build, which is the nature of an accumulating snapshot.

with line as (
    select
        pol.po_line_id,
        pol.product_id,
        pol.qty_ordered,
        pol.unit_cost,
        po.po_id,
        po.po_no,
        po.supplier_id,
        po.branch_id,
        po.po_status,
        po.ordered_at,
        po.expected_on,
        po.paid_at,
        po.cancelled_at
    from {{ ref('stg_purchase_order_line') }} as pol
    inner join {{ ref('stg_purchase_order') }} as po on po.po_id = pol.po_id and po.is_latest
    where pol.is_latest
),

receipt as (
    select
        grl.po_line_id,
        gr.received_at,
        sum(grl.qty_received) as qty
    from {{ ref('stg_goods_receipt_line') }} as grl
    inner join {{ ref('stg_goods_receipt') }} as gr on gr.receipt_id = grl.receipt_id and gr.is_latest
    where grl.is_latest
    group by grl.po_line_id, gr.received_at
),

receipt_cumulative as (
    select
        r.*,
        sum(r.qty) over (partition by r.po_line_id order by r.received_at) as cumulative_qty,
        row_number() over (partition by r.po_line_id order by r.received_at) as receipt_no
    from receipt as r
),

milestones as (
    select
        rc.po_line_id,
        count(*) as receipt_count,
        sum(rc.qty) as qty_received,
        min(rc.received_at) as first_received_at,
        max(rc.qty) filter (where rc.receipt_no = 1) as first_receipt_qty,
        min(rc.received_at) filter (where rc.cumulative_qty >= l.qty_ordered) as fully_received_at
    from receipt_cumulative as rc
    inner join line as l on l.po_line_id = rc.po_line_id
    group by rc.po_line_id
),

joined as (
    select
        l.*,
        coalesce(m.receipt_count, 0) as receipt_count,
        coalesce(m.qty_received, 0) as qty_received,
        m.first_receipt_qty,
        m.first_received_at,
        m.fully_received_at,
        {{ to_local('l.ordered_at') }}::date as ordered_date,
        {{ to_local('m.first_received_at') }}::date as first_received_date,
        {{ to_local('m.fully_received_at') }}::date as fully_received_date,
        {{ to_local('l.paid_at') }}::date as paid_date
    from line as l
    left join milestones as m on m.po_line_id = l.po_line_id
)

select
    j.po_line_id,
    j.po_id,
    j.po_no,
    j.po_status,
    -- milestones (role-playing dim_date)
    coalesce({{ date_key('j.ordered_at') }}, -1) as ordered_date_key,
    cast(strftime(j.expected_on, '%Y%m%d') as integer) as expected_date_key,
    coalesce({{ date_key('j.first_received_at') }}, -1) as first_received_date_key,
    coalesce({{ date_key('j.fully_received_at') }}, -1) as fully_received_date_key,
    coalesce({{ date_key('j.paid_at') }}, -1) as paid_date_key,
    md5(cast(j.supplier_id as varchar)) as supplier_key,
    md5(cast(j.branch_id as varchar)) as branch_key,
    dp.product_key,
    j.ordered_at,
    j.first_received_at,
    j.fully_received_at,
    j.paid_at,
    j.cancelled_at,
    -- measures
    j.qty_ordered,
    j.qty_received,
    j.first_receipt_qty,
    j.receipt_count,
    j.unit_cost,
    j.qty_ordered * j.unit_cost as ordered_value,
    j.qty_received * j.unit_cost as received_value,
    j.first_received_date - j.ordered_date as days_order_to_first_receipt,
    j.fully_received_date - j.ordered_date as days_order_to_full_receipt,
    j.paid_date - j.fully_received_date as days_receipt_to_payment,
    greatest(j.first_received_date - j.expected_on, 0) as days_late,
    j.first_received_date > j.expected_on as is_late,
    j.first_receipt_qty < j.qty_ordered as is_short_shipped,
    j.fully_received_at is not null as is_fully_received
from joined as j
left join {{ ref('dim_product') }} as dp
    on dp.product_id = j.product_id and j.ordered_at >= dp.valid_from and j.ordered_at < dp.valid_to
