-- Baris purchase order.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('purchase_order_line', 'po_line_id') }}
)

select
    po_line_id,
    po_id,
    product_id,
    qty_ordered,
    unit_cost,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
