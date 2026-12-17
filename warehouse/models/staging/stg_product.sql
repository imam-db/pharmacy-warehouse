-- Produk (nama generik); category_id bisa berubah.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('product', 'product_id') }}
)

select
    product_id,
    sku,
    name as product_name,
    category_id,
    drug_class,
    requires_prescription,
    dosage_form,
    strength,
    sales_unit,
    reorder_point,
    reorder_qty,
    deleted_at,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
