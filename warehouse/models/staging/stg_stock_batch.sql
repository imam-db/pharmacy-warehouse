-- Stock per branch per batch (state; history is in the raw versions).
-- One row per version (key, updated_at); is_latest = latest state.
with versions as (
    {{ raw_versions('stock_batch', 'stock_batch_id') }}
)

select
    stock_batch_id,
    branch_id,
    batch_id,
    qty_on_hand,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
