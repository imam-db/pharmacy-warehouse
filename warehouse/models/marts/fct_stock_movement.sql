-- Fakta transaksi pergerakan stok. Grain: satu pergerakan stok (penerimaan, penjualan,
-- pengembalian karena void, transfer keluar/masuk, penyesuaian) untuk satu batch di satu cabang.

with movement as (
    select
        m.*,
        b.product_id,
        b.supplier_id,
        b.unit_cost
    from {{ ref('int_stock_movements') }} as m
    inner join {{ ref('stg_batch') }} as b on b.batch_id = m.batch_id and b.is_latest
)

select
    m.movement_id,
    m.movement_type,
    m.adjustment_reason,
    {{ date_key('m.moved_at') }} as date_key,
    md5(cast(m.branch_id as varchar)) as branch_key,
    dp.product_key,
    md5(cast(m.batch_id as varchar)) as batch_key,
    md5(cast(m.supplier_id as varchar)) as supplier_key,
    coalesce(de.employee_key, '-1') as employee_key,
    m.reference_no,
    m.moved_at,
    m.qty,
    m.unit_cost,
    m.qty * m.unit_cost as stock_value
from movement as m
left join {{ ref('dim_product') }} as dp
    on dp.product_id = m.product_id and m.moved_at >= dp.valid_from and m.moved_at < dp.valid_to
left join {{ ref('dim_employee') }} as de
    on de.employee_id = m.employee_id and m.moved_at >= de.valid_from and m.moved_at < de.valid_to
