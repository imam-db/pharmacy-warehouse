-- Margin dan volume per kategori sebelum vs sesudah kenaikan harga pertama
-- Memakai SCD2: setiap baris penjualan terhubung ke versi produk yang berlaku saat transaksi, sehingga
-- penjualan bisa dibelah tepat di tanggal kenaikan harga. Untuk produk yang pernah naik harga:
-- "sebelum" = awal data s.d. kenaikan pertama, "sesudah" = kenaikan pertama s.d. akhir data. Volume per hari.
with price_versions as (
    select
        product_id,
        valid_from,
        unit_price,
        lag(unit_price) over (partition by product_id order by valid_from) as prev_price
    from marts.dim_product
),

first_increase as (
    select
        product_id,
        min(valid_from) as increased_at
    from price_versions
    where unit_price > prev_price
    group by product_id
),

bounds as (
    select
        min(sold_at) as first_sale,
        max(sold_at) as last_sale
    from marts.fct_sales_line
),

per_product as (
    select
        p.product_id,
        any_value(p.category_name order by p.valid_from desc) as category_name,
        sum(f.qty) filter (where f.sold_at < fi.increased_at)
        / any_value(date_diff('day', b.first_sale, fi.increased_at)) as qty_per_day_before,
        sum(f.qty) filter (where f.sold_at >= fi.increased_at)
        / any_value(date_diff('day', fi.increased_at, b.last_sale)) as qty_per_day_after,
        sum(f.gross_margin_amount) filter (where f.sold_at < fi.increased_at) as margin_before,
        sum(f.net_amount) filter (where f.sold_at < fi.increased_at) as net_before,
        sum(f.gross_margin_amount) filter (where f.sold_at >= fi.increased_at) as margin_after,
        sum(f.net_amount) filter (where f.sold_at >= fi.increased_at) as net_after
    from marts.fct_sales_line as f
    inner join marts.dim_product as p using (product_key)
    inner join first_increase as fi on fi.product_id = p.product_id
    cross join bounds as b
    where not f.is_voided
    group by p.product_id
)

select
    category_name as kategori,
    count(*) as produk_naik_harga,
    round(100 * sum(margin_before) / sum(net_before), 1) as margin_sebelum_pct,
    round(100 * sum(margin_after) / sum(net_after), 1) as margin_sesudah_pct,
    round(sum(qty_per_day_before), 1) as qty_per_hari_sebelum,
    round(sum(qty_per_day_after), 1) as qty_per_hari_sesudah,
    round(100 * (sum(qty_per_day_after) / sum(qty_per_day_before) - 1), 1) as perubahan_volume_pct
from per_product
group by all
order by produk_naik_harga desc, kategori asc;

-- Kenapa SCD2 penting: pendapatan setahun dihitung dengan harga terbaru (SCD1) vs harga yang berlaku saat transaksi
select
    round(sum(f.net_amount) / 1e9, 3) as pendapatan_aktual_miliar,
    round(sum(f.qty * cur.unit_price - f.discount_amount) / 1e9, 3) as pendapatan_harga_terbaru_miliar,
    round(100 * (sum(f.qty * cur.unit_price - f.discount_amount) / sum(f.net_amount) - 1), 2) as selisih_pct
from marts.fct_sales_line as f
inner join marts.dim_product as p using (product_key)
inner join marts.dim_product as cur on cur.product_id = p.product_id and cur.is_current
where not f.is_voided
