-- Junk dimension: kombinasi flag kecil per transaksi, supaya tidak menjadi banyak dimensi
-- satu kolom. "split" = dibayar dengan lebih dari satu metode. Telat sinkron = tiba di
-- server lebih dari 1 jam setelah transaksi (kasir sempat offline).

with methods as (
    select unnest(['cash', 'qris', 'debit', 'ewallet', 'split']) as payment_method
),

flags as (
    select unnest([true, false]) as flag
)

select
    {{ sale_profile_key('m.payment_method', 'rx.flag', 'mb.flag', 'late.flag') }} as sale_profile_key,
    m.payment_method,
    rx.flag as is_prescription,
    mb.flag as is_member,
    late.flag as is_late_sync,
    case when rx.flag then 'Resep' else 'Non-resep' end as prescription_label,
    case when mb.flag then 'Member' else 'Umum' end as customer_label
from methods as m
cross join flags as rx
cross join flags as mb
cross join flags as late
