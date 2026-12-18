-- Lead time, keterlambatan dari janji, dan kurang kirim per supplier
-- Dari accumulating snapshot fct_purchase_order_line; hanya baris PO yang sudah diterima dan dipesan dalam
-- periode simulasi 2025 (PO stok awal 24 Desember 2024 adalah data setup, bukan perilaku supplier).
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

-- Lead time dan keterlambatan per bulan pemesanan (musim hujan November–Maret)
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
