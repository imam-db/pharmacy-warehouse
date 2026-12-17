-- Supplier (PBF).
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('supplier', 'supplier_id') }}
)

select
    supplier_id,
    code as supplier_code,
    name as supplier_name,
    city_id,
    license_no,
    typical_lead_days,
    deleted_at,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
