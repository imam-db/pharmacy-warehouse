-- Bukti SCD2 bekerja: harga yang dibayar di setiap baris penjualan harus sama dengan harga
-- di versi dim_product yang dipilih untuk transaksi itu. Bila join versi salah (mis. memakai
-- versi terbaru), penjualan sebelum kenaikan harga akan gagal di sini.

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
