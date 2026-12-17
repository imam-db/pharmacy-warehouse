-- Transaksi kasir; synced_at > sold_at untuk kasir yang sempat offline.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('sale', 'sale_id') }}
)

select
    sale_id,
    sale_no,
    branch_id,
    cashier_id as cashier_employee_id,
    member_id,
    prescription_id,
    status as sale_status,
    sold_at,
    synced_at,
    voided_at,
    {{ to_local('sold_at') }} as sold_at_local,
    synced_at - sold_at as sync_delay,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
