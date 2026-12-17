-- Penerimaan barang dari supplier.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('goods_receipt', 'receipt_id') }}
)

select
    receipt_id,
    receipt_no,
    po_id,
    branch_id,
    received_at,
    received_by as received_by_employee_id,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
