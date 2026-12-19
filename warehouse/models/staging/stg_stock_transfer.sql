-- Stock transfers from the warehouse to branches.
-- One row per version (key, updated_at); is_latest = latest state.
with versions as (
    {{ raw_versions('stock_transfer', 'transfer_id') }}
)

select
    transfer_id,
    transfer_no,
    from_branch_id,
    to_branch_id,
    status as transfer_status,
    shipped_at,
    received_at,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
