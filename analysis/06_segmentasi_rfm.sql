-- RFM segmentation of members as of 31 December 2025, compared with member tier
-- Recency = days since last purchase, Frequency = number of sales, Monetary = net spend over the year.
-- Score 1–5 per dimension with ntile (5 = best); member_id breaks ties so the result is deterministic.
-- Segments use the simple rules below.
with per_member as (
    select
        m.member_id,
        any_value(m.member_tier order by m.valid_from desc) as tier_terakhir,
        date_diff('day', cast(max(f.sold_at) as date), date '2025-12-31') as recency_days,
        count(distinct f.sale_id) as frequency,
        sum(f.net_amount) as monetary
    from marts.fct_sales_line as f
    inner join marts.dim_member as m using (member_key)
    where m.is_member and not f.is_voided
    group by m.member_id
),

scored as (
    select
        *,
        ntile(5) over (order by recency_days desc, member_id asc) as r,
        ntile(5) over (order by frequency asc, member_id asc) as f,
        ntile(5) over (order by monetary asc, member_id asc) as m
    from per_member
),

segmented as (
    select
        *,
        case
            when r >= 4 and f >= 4 and m >= 4 then '1 Champions'
            when r >= 3 and f >= 3 then '2 Loyal'
            when r >= 4 and f <= 2 then '3 Baru / potensial'
            when r <= 2 and f >= 3 then '4 Berisiko hilang'
            when r <= 2 and f <= 2 then '5 Tidur'
            else '6 Perlu perhatian'
        end as segment
    from scored
)

select
    segment as segmen,
    count(*) as member,
    round(100.0 * count(*) / sum(count(*)) over (), 1) as member_pct,
    round(100 * sum(monetary) / sum(sum(monetary)) over (), 1) as pendapatan_pct,
    round(median(recency_days)) as recency_median_hari,
    round(avg(frequency), 1) as transaksi_rata2,
    round(avg(monetary) / 1e3) as belanja_rata2_ribu,
    round(100.0 * count(*) filter (where tier_terakhir in ('silver', 'gold')) / count(*), 1) as silver_gold_pct
from segmented
group by all
order by segmen;

-- Member tier vs RFM score: does the tier (based on accumulated spend) reflect the member's current value?
with per_member as (
    select
        m.member_id,
        any_value(m.member_tier order by m.valid_from desc) as tier_terakhir,
        date_diff('day', cast(max(f.sold_at) as date), date '2025-12-31') as recency_days,
        count(distinct f.sale_id) as frequency,
        sum(f.net_amount) as monetary
    from marts.fct_sales_line as f
    inner join marts.dim_member as m using (member_key)
    where m.is_member and not f.is_voided
    group by m.member_id
),

scored as (
    select
        *,
        ntile(5) over (order by recency_days desc, member_id asc) as r,
        ntile(5) over (order by frequency asc, member_id asc) as f,
        ntile(5) over (order by monetary asc, member_id asc) as m
    from per_member
)

select
    tier_terakhir as tier,
    count(*) as member,
    round(avg(r), 2) as skor_r,
    round(avg(f), 2) as skor_f,
    round(avg(m), 2) as skor_m,
    round(100.0 * count(*) filter (where r <= 2) / count(*), 1) as tidak_aktif_pct
from scored
group by all
order by skor_m desc, tier asc
