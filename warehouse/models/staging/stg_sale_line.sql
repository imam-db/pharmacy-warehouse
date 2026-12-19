-- Sale lines; the product is derived from the batch.
-- One row per version (key, updated_at); is_latest = latest state.
with versions as (
    {{ raw_versions('sale_line', 'sale_line_id') }}
)

select
    sale_line_id,
    sale_id,
    line_no,
    batch_id,
    qty,
    unit_price,
    discount_amount,
    qty * unit_price as gross_amount,
    qty * unit_price - discount_amount as net_amount,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
