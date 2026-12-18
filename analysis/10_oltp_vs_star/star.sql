-- Pertanyaan yang sama di star schema (DuckDB): satu fakta dan empat dimensi, setiap join satu kunci.
-- Kategori berasal dari versi dim_product yang berlaku saat transaksi (SCD2).
select
    d.month_start as month,
    p.category_name as category,
    b.city_name as city,
    sp.is_member,
    sum(f.net_amount) as net_amount
from marts.fct_sales_line as f
inner join marts.dim_date as d using (date_key)
inner join marts.dim_product as p using (product_key)
inner join marts.dim_branch as b using (branch_key)
inner join marts.dim_sale_profile as sp using (sale_profile_key)
where not f.is_voided
group by all
