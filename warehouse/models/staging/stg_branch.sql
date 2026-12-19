-- Pharmacy branches and the central warehouse.
-- One row per version (key, updated_at); is_latest = latest state.
with versions as (
    {{ raw_versions('branch', 'branch_id') }}
)

select
    branch_id,
    code as branch_code,
    name as branch_name,
    branch_type,
    city_id,
    address,
    opened_on,
    deleted_at,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
