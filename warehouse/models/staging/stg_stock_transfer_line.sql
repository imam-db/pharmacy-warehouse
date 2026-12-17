-- Baris transfer stok per batch.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('stock_transfer_line', 'transfer_line_id') }}
)

select
    transfer_line_id,
    transfer_id,
    batch_id,
    qty,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
