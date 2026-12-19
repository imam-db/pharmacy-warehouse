-- Stock adjustments: damaged, lost, expired, stock count.
-- One row per version (key, updated_at); is_latest = latest state.
with versions as (
    {{ raw_versions('stock_adjustment', 'adjustment_id') }}
)

select
    adjustment_id,
    branch_id,
    batch_id,
    qty_delta,
    reason as adjustment_reason,
    adjusted_at,
    employee_id,
    note,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
