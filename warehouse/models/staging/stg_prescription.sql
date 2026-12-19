-- Redeemed doctor prescriptions.
-- One row per version (key, updated_at); is_latest = latest state.
with versions as (
    {{ raw_versions('prescription', 'prescription_id') }}
)

select
    prescription_id,
    prescription_no,
    branch_id,
    member_id,
    doctor_name,
    issued_on,
    received_at,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
