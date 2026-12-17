-- Pembayaran; satu transaksi bisa dibayar dengan lebih dari satu metode.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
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
