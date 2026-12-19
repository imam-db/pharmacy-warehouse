-- Accumulating snapshot milestones must be consistent: in time order, quantity received not above
-- quantity ordered, a PO is paid only once fully received, a cancelled PO has no receipts.

select
    po_line_id,
    'milestone order' as problem
from {{ ref('fct_purchase_order_line') }}
where first_received_at > fully_received_at
    or fully_received_at > paid_at
    or ordered_at > first_received_at

union all
select
    po_line_id,
    'received more than ordered'
from {{ ref('fct_purchase_order_line') }}
where qty_received > qty_ordered

union all
select
    po_line_id,
    'paid before complete'
from {{ ref('fct_purchase_order_line') }}
where po_status = 'paid' and not is_fully_received

union all
select
    po_line_id,
    'cancelled but has receipts'
from {{ ref('fct_purchase_order_line') }}
where po_status = 'cancelled' and receipt_count > 0
