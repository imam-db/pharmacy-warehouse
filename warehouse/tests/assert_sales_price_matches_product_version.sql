-- Proof that SCD2 works: the price paid on every sale line must equal the price
-- in the dim_product version chosen for that sale. If the version join is wrong (e.g. it uses the
-- latest version), sales before a price increase will fail here.

select
    f.sale_line_id,
    f.sold_at,
    f.unit_price,
    p.unit_price as version_price,
    p.valid_from,
    p.valid_to
from {{ ref('fct_sales_line') }} as f
inner join {{ ref('dim_product') }} as p on p.product_key = f.product_key
where f.unit_price <> p.unit_price
