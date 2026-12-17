-- Riwayat harga jual; valid_to NULL = harga aktif.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('product_price', 'price_id') }}
)

select
    price_id,
    product_id,
    unit_price,
    valid_from,
    valid_to,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
