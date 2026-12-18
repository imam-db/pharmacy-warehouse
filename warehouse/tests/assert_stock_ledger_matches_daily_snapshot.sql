-- Rekonsiliasi dua sumber independen: jumlah kumulatif ledger pergerakan stok sampai akhir
-- setiap hari harus sama dengan snapshot stok harian, untuk setiap cabang × batch × hari.
-- fct_stock_movement dibangun dari baris transaksi; fct_stock_daily dari riwayat state
-- stock_batch. Bila keduanya cocok, ledger dan snapshot sama-sama lengkap.

with horizon as (
    select
        min(snapshot_date) as first_day,
        max(snapshot_date) as last_day
    from {{ ref('fct_stock_daily') }}
),

ledger_by_day as (
    select
        branch_key,
        batch_key,
        {{ to_local('moved_at') }}::date as movement_date,
        sum(qty) as qty
    from {{ ref('fct_stock_movement') }}
    group by all
),

ledger_running as (
    select
        l.branch_key,
        l.batch_key,
        l.movement_date,
        sum(l.qty) over (partition by l.branch_key, l.batch_key order by l.movement_date) as qty_end_of_day,
        coalesce(
            lead(l.movement_date) over (partition by l.branch_key, l.batch_key order by l.movement_date),
            h.last_day + 1
        ) as next_date
    from ledger_by_day as l
    cross join horizon as h
),

ledger_daily as (
    select
        r.branch_key,
        r.batch_key,
        d.date_day,
        r.qty_end_of_day
    from ledger_running as r
    inner join {{ ref('dim_date') }} as d
        on d.date_day >= r.movement_date and d.date_day < r.next_date
    where r.qty_end_of_day <> 0
)

select
    coalesce(l.branch_key, s.branch_key) as branch_key,
    coalesce(l.batch_key, s.batch_key) as batch_key,
    coalesce(l.date_day, s.snapshot_date) as day,
    l.qty_end_of_day as ledger_qty,
    s.qty_on_hand as snapshot_qty
from ledger_daily as l
full outer join {{ ref('fct_stock_daily') }} as s
    on s.branch_key = l.branch_key and s.batch_key = l.batch_key and s.snapshot_date = l.date_day
cross join horizon as h
where coalesce(l.date_day, s.snapshot_date) between h.first_day and h.last_day
    and coalesce(l.qty_end_of_day, 0) <> coalesce(s.qty_on_hand, 0)
