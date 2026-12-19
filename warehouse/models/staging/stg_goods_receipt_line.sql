-- Goods receipt lines; each line carries one batch.
-- One row per version (key, updated_at); is_latest = latest state.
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
