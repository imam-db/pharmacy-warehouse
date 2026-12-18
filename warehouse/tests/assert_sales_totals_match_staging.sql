-- Rekonsiliasi penjualan per hari dan per cabang: jumlah baris, qty, dan net di fakta harus
-- sama dengan versi terbaru sale_line + sale di staging (yang sendiri sudah diuji sama
-- dengan OLTP oleh tests/test_extract.py). Menangkap baris yang hilang atau ganda,
-- terutama setelah build incremental.

with fact as (
    select
        date_key,
        branch_key,
        is_voided,
        count(*) as line_count,
        sum(qty) as qty,
        sum(net_amount) as net
    from {{ ref('fct_sales_line') }}
    group by all
),

source as (
    select
        {{ date_key('s.sold_at') }} as date_key,
        md5(cast(s.branch_id as varchar)) as branch_key,
        s.sale_status = 'voided' as is_voided,
        count(*) as line_count,
        sum(sl.qty) as qty,
        sum(sl.net_amount) as net
    from {{ ref('stg_sale_line') }} as sl
    inner join {{ ref('stg_sale') }} as s on s.sale_id = sl.sale_id and s.is_latest
    where sl.is_latest
    group by all
)

select
    coalesce(f.date_key, s.date_key) as date_key,
    coalesce(f.branch_key, s.branch_key) as branch_key,
    coalesce(f.is_voided, s.is_voided) as is_voided,
    f.line_count,
    s.line_count as source_line_count,
    f.net,
    s.net as source_net
from fact as f
full outer join source as s
    on s.date_key = f.date_key and s.branch_key = f.branch_key and s.is_voided = f.is_voided
where f.line_count is distinct from s.line_count
    or f.qty is distinct from s.qty
    or f.net is distinct from s.net
