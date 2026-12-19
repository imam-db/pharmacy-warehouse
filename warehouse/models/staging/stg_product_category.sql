-- Therapeutic product categories.
-- One row per version (key, updated_at); is_latest = latest state.
with versions as (
    {{ raw_versions('product_category', 'category_id') }}
)

select
    category_id,
    name as category_name,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
