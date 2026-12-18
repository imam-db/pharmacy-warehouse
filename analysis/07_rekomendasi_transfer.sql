-- Rekomendasi transfer stok mendekati kedaluwarsa ke cabang yang lebih cepat menjualnya
-- Posisi: snapshot hari terakhir. Laju jual = rata-rata qty per hari 30 hari terakhir per cabang × produk;
-- untuk gudang pusat = total laju seluruh toko, karena gudang memasok semua toko (FEFO).
-- Kelebihan di cabang asal = stok ≤ 120 hari menuju kedaluwarsa yang tidak akan habis terjual sebelum
-- kedaluwarsa dengan laju jual cabang itu. Cabang tujuan = toko dengan laju jual tertinggi yang mampu
-- menghabiskan kelebihan itu sebelum kedaluwarsa (sisakan 14 hari untuk pengiriman).
with last_day as (
    select max(snapshot_date) as d from marts.fct_stock_daily
),

store_rate as (
    select
        f.branch_key,
        p.product_id,
        sum(f.qty) / 30.0 as qty_per_day
    from marts.fct_sales_line as f
    inner join marts.dim_product as p using (product_key)
    inner join marts.dim_date as dd using (date_key)
    cross join last_day as l
    where not f.is_voided and dd.date_day > l.d - 30 and dd.date_day <= l.d
    group by all
),

sales_rate as (
    select
        branch_key,
        product_id,
        qty_per_day,
        false as is_warehouse
    from store_rate
    union all
    select
        b.branch_key,
        r.product_id,
        sum(r.qty_per_day),
        true
    from store_rate as r
    cross join marts.dim_branch as b
    where b.branch_type = 'warehouse'
    group by all
),

near_expiry as (
    select
        s.branch_key,
        p.product_id,
        s.batch_key,
        s.qty_on_hand,
        s.days_to_expiry,
        s.unit_cost
    from marts.fct_stock_daily as s
    inner join marts.dim_product as p using (product_key)
    cross join last_day as l
    where s.snapshot_date = l.d and s.days_to_expiry between 15 and 120
),

surplus as (
    -- Batch dijual FEFO, jadi kelebihan dihitung per batch dengan sisa laju setelah batch yang lebih dulu kedaluwarsa.
    select
        n.*,
        greatest(
            n.qty_on_hand - floor(
                coalesce(r.qty_per_day, 0) * n.days_to_expiry
                - coalesce(sum(n.qty_on_hand) over (
                    partition by n.branch_key, n.product_id order by n.days_to_expiry
                    rows between unbounded preceding and 1 preceding
                ), 0)
            ),
            0
        ) as surplus_qty
    from near_expiry as n
    left join sales_rate as r using (branch_key, product_id)
),

candidates as (
    select
        s.*,
        r.branch_key as to_branch_key,
        r.qty_per_day as to_qty_per_day,
        least(s.surplus_qty, floor(r.qty_per_day * (s.days_to_expiry - 14))) as transfer_qty,
        row_number() over (
            partition by s.batch_key, s.branch_key order by r.qty_per_day desc, r.branch_key asc
        ) as rank
    from surplus as s
    inner join sales_rate as r
        on r.product_id = s.product_id and r.branch_key <> s.branch_key and not r.is_warehouse
    where s.surplus_qty > 0
)

select
    fb.branch_code as dari,
    tb.branch_code as ke,
    p.sku,
    p.product_name as produk,
    c.days_to_expiry as hari_ke_kedaluwarsa,
    c.qty_on_hand as stok_asal,
    c.surplus_qty as kelebihan,
    round(c.to_qty_per_day, 2) as laju_jual_tujuan_per_hari,
    c.transfer_qty as qty_transfer,
    round(c.transfer_qty * c.unit_cost / 1e3) as nilai_diselamatkan_ribu
from candidates as c
inner join marts.dim_branch as fb on fb.branch_key = c.branch_key
inner join marts.dim_branch as tb on tb.branch_key = c.to_branch_key
inner join marts.dim_product as p on p.product_id = c.product_id and p.is_current
where c.rank = 1 and c.transfer_qty > 0
order by nilai_diselamatkan_ribu desc, dari asc, ke asc, p.sku asc
limit 15
