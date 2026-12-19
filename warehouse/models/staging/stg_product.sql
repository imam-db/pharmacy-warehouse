-- Products (generic names); category_id can change.
-- One row per version (key, updated_at); is_latest = latest state.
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
