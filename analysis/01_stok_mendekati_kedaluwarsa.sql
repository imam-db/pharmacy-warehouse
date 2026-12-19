-- Stock value (at cost) expiring within 30, 60, and 90 days, per branch
-- Position: last-day snapshot in fct_stock_daily. Share = value at risk within 90 days / total branch stock value.
with last_day as (
    select *
    from marts.fct_stock_daily
    where snapshot_date = (select max(sd.snapshot_date) from marts.fct_stock_daily as sd)
)

select
    b.branch_code as cabang,
    b.branch_type as tipe,
    round(sum(s.stock_value) / 1e6, 1) as nilai_stok_juta,
    round(coalesce(sum(s.stock_value) filter (where s.days_to_expiry <= 30), 0) / 1e6, 2) as exp_30_hari_juta,
    round(coalesce(sum(s.stock_value) filter (where s.days_to_expiry <= 60), 0) / 1e6, 2) as exp_60_hari_juta,
    round(coalesce(sum(s.stock_value) filter (where s.days_to_expiry <= 90), 0) / 1e6, 2) as exp_90_hari_juta,
    round(100 * coalesce(sum(s.stock_value) filter (where s.days_to_expiry <= 90), 0) / sum(s.stock_value), 1)
        as porsi_90_hari_pct
from last_day as s
inner join marts.dim_branch as b using (branch_key)
group by all
order by porsi_90_hari_pct desc, cabang asc;

-- Ten products with the largest stock value expiring within 90 days (all branches)
select
    p.sku,
    p.product_name as produk,
    p.dosage_form as bentuk,
    count(distinct s.branch_key) as cabang,
    sum(s.qty_on_hand) as qty,
    min(s.days_to_expiry) as hari_tercepat,
    round(sum(s.stock_value) / 1e6, 2) as nilai_juta
from marts.fct_stock_daily as s
inner join marts.dim_product as p using (product_key)
where s.snapshot_date = (select max(sd.snapshot_date) from marts.fct_stock_daily as sd)
    and s.days_to_expiry <= 90
group by all
order by nilai_juta desc, p.sku asc
limit 10
