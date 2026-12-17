-- Dimensi batch (lot supplier), SCD Type 1. Batch tidak berubah setelah diterima.
-- Umur simpan saat diterima dipakai untuk mendeteksi supplier yang mengirim barang berumur pendek.

with first_receipt as (
    select
        grl.batch_id,
        min(gr.received_at) as received_at
    from {{ ref('stg_goods_receipt_line') }} as grl
    inner join {{ ref('stg_goods_receipt') }} as gr
        on gr.receipt_id = grl.receipt_id and gr.is_latest
    where grl.is_latest
    group by grl.batch_id
)

select
    md5(cast(b.batch_id as varchar)) as batch_key,
    b.batch_id,
    b.batch_no,
    b.product_id,
    p.sku,
    s.supplier_code,
    b.expiry_date,
    b.unit_cost,
    {{ to_local('r.received_at') }}::date as received_date,
    b.expiry_date - {{ to_local('r.received_at') }}::date as shelf_days_at_receipt,
    -- Ambang 7 bulan: di bawah umur simpan normal sediaan apa pun (lihat spesifikasi §5).
    b.expiry_date - {{ to_local('r.received_at') }}::date < 210 as is_short_dated
from {{ ref('stg_batch') }} as b
left join first_receipt as r on r.batch_id = b.batch_id
left join {{ ref('stg_product') }} as p on p.product_id = b.product_id and p.is_latest
left join {{ ref('stg_supplier') }} as s on s.supplier_id = b.supplier_id and s.is_latest
where b.is_latest
