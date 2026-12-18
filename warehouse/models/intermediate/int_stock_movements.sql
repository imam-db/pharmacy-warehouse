-- Ledger pergerakan stok fisik: satu baris per pergerakan, qty bertanda (+ masuk, − keluar).
-- Penjualan mengurangi stok saat terjadi (sold_at), dan bila kemudian dibatalkan, barang
-- kembali saat void (void_return). Dengan begitu jumlah kumulatif ledger sampai akhir suatu
-- hari sama dengan stok fisik di akhir hari itu (diuji terhadap fct_stock_daily).

with receipt as (
    select
        'receipt' as movement_type,
        'GRL-' || grl.receipt_line_id as movement_id,
        gr.branch_id,
        grl.batch_id,
        gr.received_at as moved_at,
        grl.qty_received as qty,
        gr.received_by_employee_id as employee_id,
        gr.receipt_no as reference_no,
        null as adjustment_reason
    from {{ ref('stg_goods_receipt_line') }} as grl
    inner join {{ ref('stg_goods_receipt') }} as gr on gr.receipt_id = grl.receipt_id and gr.is_latest
    where grl.is_latest
),

sale_line as (
    select
        sl.sale_line_id,
        sl.batch_id,
        sl.qty,
        s.branch_id,
        s.sold_at,
        s.voided_at,
        s.sale_status,
        s.cashier_employee_id,
        s.sale_no
    from {{ ref('stg_sale_line') }} as sl
    inner join {{ ref('stg_sale') }} as s on s.sale_id = sl.sale_id and s.is_latest
    where sl.is_latest
),

sale as (
    select
        'sale',
        'SL-' || sale_line_id,
        branch_id,
        batch_id,
        sold_at,
        -qty,
        cashier_employee_id,
        sale_no,
        null
    from sale_line
),

void_return as (
    select
        'void_return',
        'VR-' || sale_line_id,
        branch_id,
        batch_id,
        voided_at,
        qty,
        cashier_employee_id,
        sale_no,
        null
    from sale_line
    where sale_status = 'voided'
),

transfer_line as (
    select
        tl.transfer_line_id,
        tl.batch_id,
        tl.qty,
        t.from_branch_id,
        t.to_branch_id,
        t.transfer_status,
        t.shipped_at,
        t.received_at,
        t.transfer_no
    from {{ ref('stg_stock_transfer_line') }} as tl
    inner join {{ ref('stg_stock_transfer') }} as t on t.transfer_id = tl.transfer_id and t.is_latest
    where tl.is_latest
),

transfer_out as (
    select
        'transfer_out',
        'TO-' || transfer_line_id,
        from_branch_id,
        batch_id,
        shipped_at,
        -qty,
        null,
        transfer_no,
        null
    from transfer_line
    where transfer_status <> 'cancelled'
),

transfer_in as (
    select
        'transfer_in',
        'TI-' || transfer_line_id,
        to_branch_id,
        batch_id,
        received_at,
        qty,
        null,
        transfer_no,
        null
    from transfer_line
    where transfer_status = 'received'
),

adjustment as (
    select
        'adjustment',
        'ADJ-' || adjustment_id,
        branch_id,
        batch_id,
        adjusted_at,
        qty_delta,
        employee_id,
        null,
        adjustment_reason
    from {{ ref('stg_stock_adjustment') }}
    where is_latest
)

select * from receipt
union all
select * from sale
union all
select * from void_return
union all
select * from transfer_out
union all
select * from transfer_in
union all
select * from adjustment
