-- Kerugian kedaluwarsa per supplier, dibandingkan dengan porsi batch berumur pendek yang dikirimnya
-- Kerugian = penyesuaian stok beralasan 'expired', dinilai dengan harga pokok batch.
with expired as (
    select
        supplier_key,
        batch_key,
        -stock_value as loss,
        -qty as qty
    from marts.fct_stock_movement
    where movement_type = 'adjustment' and adjustment_reason = 'expired'
),

received as (
    select
        m.supplier_key,
        sum(m.stock_value) as received_value,
        count(distinct m.batch_key) as batches,
        count(distinct m.batch_key) filter (where b.is_short_dated) as short_dated_batches
    from marts.fct_stock_movement as m
    inner join marts.dim_batch as b using (batch_key)
    where m.movement_type = 'receipt'
    group by all
),

loss as (
    select
        supplier_key,
        count(*) as events,
        sum(qty) as qty,
        sum(loss) as loss
    from expired
    group by all
)

select
    s.supplier_code as supplier,
    r.batches as batch_diterima,
    round(100.0 * r.short_dated_batches / r.batches, 1) as batch_umur_pendek_pct,
    coalesce(l.events, 0) as kejadian_kedaluwarsa,
    coalesce(l.qty, 0) as qty_dibuang,
    round(coalesce(l.loss, 0) / 1e6, 2) as kerugian_juta,
    round(100 * coalesce(l.loss, 0) / r.received_value, 2) as kerugian_per_pembelian_pct
from marts.dim_supplier as s
inner join received as r using (supplier_key)
left join loss as l using (supplier_key)
order by kerugian_per_pembelian_pct desc, supplier asc;

-- Peluang sebuah batch berakhir kedaluwarsa: batch umur pendek vs normal saat diterima
with expired_batch as (
    select distinct batch_key
    from marts.fct_stock_movement
    where movement_type = 'adjustment' and adjustment_reason = 'expired'
)

select
    b.is_short_dated as umur_pendek_saat_diterima,
    count(*) as batch,
    count(eb.batch_key) as batch_kedaluwarsa,
    round(100.0 * count(eb.batch_key) / count(*), 1) as peluang_kedaluwarsa_pct
from marts.dim_batch as b
left join expired_batch as eb using (batch_key)
group by all
order by umur_pendek_saat_diterima;

-- Kerugian kedaluwarsa per kategori dan bentuk sediaan
select
    p.category_name as kategori,
    p.dosage_form as bentuk,
    count(*) as kejadian,
    round(-sum(m.stock_value) / 1e6, 2) as kerugian_juta
from marts.fct_stock_movement as m
inner join marts.dim_product as p using (product_key)
where m.movement_type = 'adjustment' and m.adjustment_reason = 'expired'
group by all
order by kerugian_juta desc, kategori asc, bentuk asc
limit 10
