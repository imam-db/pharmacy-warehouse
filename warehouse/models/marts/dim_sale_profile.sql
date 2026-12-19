-- Junk dimension: a combination of small flags per sale, so they do not become many
-- single-column dimensions. "split" = paid with more than one method. Late sync = arrived at the
-- server more than 1 hour after the sale (the cashier went offline).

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
