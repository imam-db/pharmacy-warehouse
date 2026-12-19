-- How many sales arrive late because the cashier was offline, per branch
-- Late = synced to the server more than 1 hour after the sale (dim_sale_profile.is_late_sync).
select
    b.branch_code as cabang,
    count(distinct f.sale_id) as transaksi,
    count(distinct f.sale_id) filter (where sp.is_late_sync) as transaksi_telat,
    round(100.0 * count(distinct f.sale_id) filter (where sp.is_late_sync) / count(distinct f.sale_id), 2) as telat_pct,
    round(median(date_diff('minute', f.sold_at, f.synced_at)) filter (where sp.is_late_sync) / 60.0, 1)
        as median_jam_telat,
    round(max(date_diff('minute', f.sold_at, f.synced_at)) / 60.0, 1) as maks_jam_telat
from marts.fct_sales_line as f
inner join marts.dim_branch as b using (branch_key)
inner join marts.dim_sale_profile as sp using (sale_profile_key)
group by all
order by telat_pct desc, cabang asc;

-- Daily report revision: net sales visible in the next morning's report vs the final figure
-- "Morning report" = the state already extracted by the 00:30 WIB run after that day. Computed from the version
-- history in staging: offline sales have not arrived yet (revision goes up), sales voided the next day are still
-- counted (revision goes down). This can only be computed because the raw layer keeps every version (ADR 0004).
with sale_versions as (
    select
        sale_id,
        sale_status,
        cast(timezone('Asia/Jakarta', sold_at) as date) as sale_date,
        extracted_at,
        lead(extracted_at) over (partition by sale_id order by updated_at) as next_extracted_at
    from staging.stg_sale
),

line_totals as (
    select
        sale_id,
        sum(net_amount) as net
    from staging.stg_sale_line
    where is_latest
    group by all
),

as_of_report as (
    -- The version visible when the morning report is made (01:00 WIB the next day).
    select
        v.sale_date,
        v.sale_id,
        v.sale_status
    from sale_versions as v
    where v.extracted_at <= timezone('Asia/Jakarta', cast((v.sale_date + 1) as timestamp) + interval 1 hour)
        and (
            v.next_extracted_at is null
            or v.next_extracted_at > timezone('Asia/Jakarta', cast((v.sale_date + 1) as timestamp) + interval 1 hour)
        )
),

daily as (
    select
        f.sale_date,
        sum(t.net) filter (where f.sale_status = 'completed') as final_net,
        sum(t.net) filter (where r.sale_id is not null and r.sale_status = 'completed') as morning_net
    from (
        select
            sale_id,
            sale_date,
            sale_status
        from sale_versions
        qualify row_number() over (partition by sale_id order by extracted_at desc) = 1
    ) as f
    inner join line_totals as t using (sale_id)
    left join as_of_report as r using (sale_id)
    where f.sale_date between date '2025-01-01' and date '2025-12-30'
    group by all
)

select
    count(*) as hari,
    round(avg(abs(final_net - morning_net) / morning_net) * 100, 3) as revisi_rata2_pct,
    round(max(abs(final_net - morning_net) / morning_net) * 100, 2) as revisi_maks_pct,
    count(*) filter (where abs(final_net - morning_net) / morning_net > 0.01) as hari_revisi_di_atas_1pct,
    count(*) filter (where final_net > morning_net) as hari_revisi_naik,
    count(*) filter (where final_net < morning_net) as hari_revisi_turun,
    round(sum(final_net - morning_net) / 1e6, 1) as revisi_bersih_setahun_juta
from daily;

-- Five days with the largest revision
with sale_versions as (
    select
        sale_id,
        sale_status,
        cast(timezone('Asia/Jakarta', sold_at) as date) as sale_date,
        extracted_at,
        lead(extracted_at) over (partition by sale_id order by updated_at) as next_extracted_at
    from staging.stg_sale
),

line_totals as (
    select
        sale_id,
        sum(net_amount) as net
    from staging.stg_sale_line
    where is_latest
    group by all
),

report_cutoff as (
    select
        sale_id,
        sale_status
    from sale_versions
    where extracted_at <= timezone('Asia/Jakarta', cast((sale_date + 1) as timestamp) + interval 1 hour)
        and (
            next_extracted_at is null
            or next_extracted_at > timezone('Asia/Jakarta', cast((sale_date + 1) as timestamp) + interval 1 hour)
        )
),

final as (
    select
        sale_id,
        sale_date,
        sale_status
    from sale_versions
    qualify row_number() over (partition by sale_id order by extracted_at desc) = 1
)

select
    f.sale_date as tanggal,
    round(sum(t.net) filter (where r.sale_id is not null and r.sale_status = 'completed') / 1e6, 2)
        as laporan_pagi_juta,
    round(sum(t.net) filter (where f.sale_status = 'completed') / 1e6, 2) as final_juta,
    round(100 * (
        sum(t.net) filter (where f.sale_status = 'completed')
        / sum(t.net) filter (where r.sale_id is not null and r.sale_status = 'completed') - 1
    ), 2) as revisi_pct,
    count(*) filter (where r.sale_id is null) as transaksi_masuk_telat,
    count(*) filter (where r.sale_status = 'completed' and f.sale_status = 'voided') as transaksi_void_besoknya
from final as f
inner join line_totals as t using (sale_id)
left join report_cutoff as r using (sale_id)
where f.sale_date between date '2025-01-01' and date '2025-12-30'
group by all
order by abs(revisi_pct) desc, tanggal asc
limit 5
