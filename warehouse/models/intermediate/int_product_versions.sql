-- SCD2 versions of products. Product history comes from two sources on different schedules:
--   * product attributes (e.g. category) from the `product` row versions in raw
--   * selling price from `product_price` (the OLTP's own valid_from/valid_to ranges)
-- Every change point from both sources becomes a candidate version, then the attributes at
-- that time are picked with an ASOF JOIN (the last version in effect at or before that point).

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
