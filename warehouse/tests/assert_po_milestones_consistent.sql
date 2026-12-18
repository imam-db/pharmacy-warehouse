-- Tonggak accumulating snapshot harus konsisten: urut waktu, jumlah diterima tidak melebihi
-- pesanan, PO lunas hanya bila sudah diterima lengkap, PO batal tidak punya penerimaan.

select
    po_line_id,
    'urutan tonggak' as problem
from {{ ref('fct_purchase_order_line') }}
where first_received_at > fully_received_at
    or fully_received_at > paid_at
    or ordered_at > first_received_at

union all
select
    po_line_id,
    'diterima melebihi pesanan'
from {{ ref('fct_purchase_order_line') }}
where qty_received > qty_ordered

union all
select
    po_line_id,
    'lunas sebelum lengkap'
from {{ ref('fct_purchase_order_line') }}
where po_status = 'paid' and not is_fully_received

union all
select
    po_line_id,
    'batal tapi ada penerimaan'
from {{ ref('fct_purchase_order_line') }}
where po_status = 'cancelled' and receipt_count > 0
