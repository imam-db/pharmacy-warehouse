-- Versi SCD2 produk. Riwayat produk berasal dari dua sumber dengan jadwal berbeda:
--   * atribut produk (mis. kategori) dari versi baris `product` di raw
--   * harga jual dari `product_price` (rentang valid_from/valid_to milik OLTP)
-- Setiap titik perubahan dari kedua sumber menjadi kandidat versi, lalu atribut saat itu
-- diambil dengan ASOF JOIN (versi terakhir yang berlaku pada atau sebelum titik itu).

with product as (
    select
        p.product_id,
        p.sku,
        p.product_name,
        p.drug_class,
        p.requires_prescription,
        p.dosage_form,
        p.strength,
        p.sales_unit,
        p.deleted_at is not null as is_deleted,
        c.category_name,
        {{ effective_from('p') }} as effective_from
    from {{ ref('stg_product') }} as p
    left join {{ ref('stg_product_category') }} as c
        on c.category_id = p.category_id and c.is_latest
),

price as (
    select
        product_id,
        unit_price,
        valid_from
    from {{ ref('stg_product_price') }}
    where is_latest
),

change_points as (
    select
        product_id,
        effective_from as changed_at
    from product
    union
    select
        product_id,
        valid_from
    from price
),

states as (
    select
        cp.product_id,
        cp.changed_at,
        p.sku,
        p.product_name,
        p.category_name,
        p.drug_class,
        p.requires_prescription,
        p.dosage_form,
        p.strength,
        p.sales_unit,
        p.is_deleted,
        pr.unit_price
    from change_points as cp
    asof left join product as p
        on p.product_id = cp.product_id and cp.changed_at >= p.effective_from
    asof left join price as pr
        on pr.product_id = cp.product_id and cp.changed_at >= pr.valid_from
)

{{ scd2_ranges('states', 'product_id',
               ['product_name', 'category_name', 'drug_class', 'requires_prescription', 'unit_price', 'is_deleted']) }}
