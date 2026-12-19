-- Share of sales with vs without a prescription per branch
-- A sale counts as "with prescription" if it includes a doctor's prescription (dim_sale_profile).
select
    b.branch_code as cabang,
    b.city_name as kota,
    count(distinct f.sale_id) as transaksi,
    round(100.0 * count(distinct f.sale_id) filter (where sp.is_prescription) / count(distinct f.sale_id), 1)
        as transaksi_resep_pct,
    round(100 * sum(f.net_amount) filter (where sp.is_prescription) / sum(f.net_amount), 1) as penjualan_resep_pct,
    round(
        sum(f.net_amount) filter (where sp.is_prescription)
        / count(distinct f.sale_id) filter (where sp.is_prescription) / 1e3
    ) as nilai_transaksi_resep_ribu,
    round(
        sum(f.net_amount) filter (where not sp.is_prescription)
        / count(distinct f.sale_id) filter (where not sp.is_prescription) / 1e3
    ) as nilai_transaksi_bebas_ribu,
    round(100.0 * count(distinct f.sale_id) filter (where sp.is_member) / count(distinct f.sale_id), 1) as member_pct
from marts.fct_sales_line as f
inner join marts.dim_branch as b using (branch_key)
inner join marts.dim_sale_profile as sp using (sale_profile_key)
where not f.is_voided
group by all
order by penjualan_resep_pct desc, cabang asc;

-- Peak hours: share of sales per hour (WIB), weekdays vs weekends, all stores
select
    f.sold_hour as jam,
    round(
        100.0 * count(distinct f.sale_id) filter (where not d.is_weekend)
        / sum(count(distinct f.sale_id) filter (where not d.is_weekend)) over (), 1
    ) as hari_kerja_pct,
    round(
        100.0 * count(distinct f.sale_id) filter (where d.is_weekend)
        / sum(count(distinct f.sale_id) filter (where d.is_weekend)) over (), 1
    ) as akhir_pekan_pct
from marts.fct_sales_line as f
inner join marts.dim_date as d using (date_key)
where not f.is_voided
group by all
order by jam;

-- Busiest hour per branch and the average number of sales in that hour
with hourly as (
    select
        f.branch_key,
        f.sold_hour,
        count(distinct f.sale_id) / count(distinct f.date_key) as transaksi_per_hari
    from marts.fct_sales_line as f
    where not f.is_voided
    group by all
)

select
    b.branch_code as cabang,
    arg_max(h.sold_hour, h.transaksi_per_hari) as jam_tersibuk,
    round(max(h.transaksi_per_hari), 1) as transaksi_di_jam_tersibuk,
    round(sum(h.transaksi_per_hari), 1) as transaksi_per_hari
from hourly as h
inner join marts.dim_branch as b using (branch_key)
group by all
order by transaksi_per_hari desc, cabang asc
