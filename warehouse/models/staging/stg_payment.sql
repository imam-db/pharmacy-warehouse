-- Payments; one sale can be paid with more than one method.
-- One row per version (key, updated_at); is_latest = latest state.
with versions as (
    {{ raw_versions('payment', 'payment_id') }}
)

select
    payment_id,
    sale_id,
    method as payment_method,
    amount,
    paid_at,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
