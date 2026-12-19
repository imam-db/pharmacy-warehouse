-- Lead time, lateness against the promise, and short shipments per supplier
-- From the accumulating snapshot fct_purchase_order_line; only PO lines that have been received and were ordered in
-- the 2025 simulation period (the opening-stock POs of 24 December 2024 are setup data, not supplier behaviour).
select
    s.supplier_code as supplier,
    s.typical_lead_days as lead_janji_hari,
    count(*) as baris_po,
    round(avg(f.days_order_to_first_receipt), 1) as lead_rata2_hari,
    quantile_disc(f.days_order_to_first_receipt, 0.9) as lead_p90_hari,
    round(100 * avg(cast(f.is_late as int)), 1) as terlambat_pct,
    round(avg(f.days_late) filter (where f.is_late), 1) as rata2_hari_telat,
    round(100 * avg(cast(f.is_short_shipped as int)), 1) as kurang_kirim_pct,
    round(
        avg(f.days_order_to_full_receipt - f.days_order_to_first_receipt)
        filter (where f.is_short_shipped and f.is_fully_received), 1
    ) as hari_menunggu_sisa,
    round(avg(f.days_receipt_to_payment), 1) as hari_sampai_bayar
from marts.fct_purchase_order_line as f
inner join marts.dim_supplier as s using (supplier_key)
inner join marts.dim_date as d on d.date_key = f.ordered_date_key
where f.first_received_at is not null and d.year = 2025
group by all
order by terlambat_pct desc, supplier asc;

-- Lead time and lateness per order month (rainy season November–March)
select
    d.month as bulan,
    d.month_name as nama_bulan,
    d.is_rainy_season as musim_hujan,
    count(*) as baris_po,
    round(avg(f.days_order_to_first_receipt), 2) as lead_rata2_hari,
    round(100 * avg(cast(f.is_late as int)), 1) as terlambat_pct
from marts.fct_purchase_order_line as f
inner join marts.dim_date as d on d.date_key = f.ordered_date_key
where f.first_received_at is not null and d.year = 2025
group by all
order by bulan
