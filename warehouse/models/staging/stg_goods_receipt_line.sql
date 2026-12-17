-- Baris penerimaan barang; setiap baris membawa satu batch.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('goods_receipt_line', 'receipt_line_id') }}
)

select
    receipt_line_id,
    receipt_id,
    po_line_id,
    batch_id,
    qty_received,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
