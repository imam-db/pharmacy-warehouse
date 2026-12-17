-- Member; kota dan tier bisa berubah, soft delete lewat deleted_at.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('member', 'member_id') }}
)

select
    member_id,
    member_no,
    full_name as member_name,
    phone,
    birth_year,
    gender,
    city_id,
    tier as member_tier,
    registered_branch_id,
    registered_at,
    deleted_at,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
