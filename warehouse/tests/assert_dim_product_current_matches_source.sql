-- Versi produk yang berlaku sekarang harus sama dengan state terbaru di sumber:
-- harga aktif di product_price dan kategori terbaru di product.
-- Baris yang dikembalikan = pelanggaran.

with active_price as (
    select
        product_id,
        unit_price
    from {{ ref('stg_product_price') }}
    where is_latest and valid_to is null
),

latest_product as (
    select
        p.product_id,
        c.category_name
    from {{ ref('stg_product') }} as p
    inner join {{ ref('stg_product_category') }} as c on c.category_id = p.category_id and c.is_latest
    where p.is_latest
)

select
    d.product_id,
    d.unit_price,
    ap.unit_price as source_price,
    d.category_name,
    lp.category_name as source_category
from {{ ref('dim_product') }} as d
left join active_price as ap on ap.product_id = d.product_id
left join latest_product as lp on lp.product_id = d.product_id
where d.is_current
    and (d.unit_price is distinct from ap.unit_price or d.category_name is distinct from lp.category_name)
