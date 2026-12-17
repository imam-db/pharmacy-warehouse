-- Purchase order ke supplier.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('purchase_order', 'po_id') }}
)

select
    po_id,
    po_no,
    supplier_id,
    branch_id,
    status as po_status,
    ordered_at,
    expected_on,
    paid_at,
    cancelled_at,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
