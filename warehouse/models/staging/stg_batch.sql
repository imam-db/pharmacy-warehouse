-- Lot dari supplier: nomor batch, kedaluwarsa, biaya per unit.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('batch', 'batch_id') }}
)

select
    batch_id,
    product_id,
    supplier_id,
    batch_no,
    expiry_date,
    unit_cost,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
