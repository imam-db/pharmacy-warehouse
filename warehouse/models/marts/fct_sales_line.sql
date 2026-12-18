{{
    config(
        materialized='incremental',
        unique_key='sale_line_id',
        incremental_strategy='delete+insert',
        on_schema_change='fail'
    )
}}

-- Fakta transaksi penjualan. Grain: satu baris item di satu transaksi kasir (sale_line_id).
--
-- Dimensi SCD2 (produk, member, kasir) dipilih berdasarkan waktu transaksi (sold_at), jadi
-- harga, kategori, tier, dan cabang kasir yang tercatat adalah yang berlaku saat itu.
-- Transaksi yang dibatalkan tetap ada dengan is_voided = true (filter saat analisis penjualan).
--
-- Incremental: baris diproses ulang bila versi sale_line atau sale-nya terambil oleh extract
-- setelah run terakhir (jendela 3 hari sebagai margin keamanan). Karena acuannya waktu
-- extract, bukan sold_at, transaksi dari kasir offline yang telat masuk dan void di hari
-- berikutnya otomatis ikut terproses.

with sale as (
    select * from {{ ref('stg_sale') }}
    where is_latest
),

line as (
    select * from {{ ref('stg_sale_line') }}
    where is_latest
),

payment as (
    select
        sale_id,
        case when count(*) > 1 then 'split' else min(payment_method) end as payment_method
    from {{ ref('stg_payment') }}
    where is_latest
    group by sale_id
),

base as (
    select
        l.sale_line_id,
        l.line_no,
        l.qty,
        l.unit_price,
        l.gross_amount,
        l.discount_amount,
        l.net_amount,
        s.sale_id,
        s.sale_no,
        s.branch_id,
        s.cashier_employee_id,
        s.member_id,
        s.prescription_id,
        s.sale_status,
        s.sold_at,
        s.synced_at,
        s.voided_at,
        s.sync_delay,
        b.batch_id,
        b.product_id,
        b.unit_cost,
        p.payment_method,
        greatest(l.extracted_at, s.extracted_at) as source_extracted_at
    from line as l
    inner join sale as s on s.sale_id = l.sale_id
    inner join {{ ref('stg_batch') }} as b on b.batch_id = l.batch_id and b.is_latest
    left join payment as p on p.sale_id = l.sale_id
    {% if is_incremental() %}
        where greatest(l.extracted_at, s.extracted_at)
            > (select max(prev.source_extracted_at) - interval 3 day from {{ this }} as prev)
    {% endif %}
)

select
    base.sale_line_id,
    {{ date_key('base.sold_at') }} as date_key,
    hour({{ to_local('base.sold_at') }}) as sold_hour,
    md5(cast(base.branch_id as varchar)) as branch_key,
    dp.product_key,
    coalesce(dm.member_key, '-1') as member_key,
    de.employee_key as cashier_key,
    md5(cast(base.batch_id as varchar)) as batch_key,
    {{ sale_profile_key('base.payment_method', 'base.prescription_id is not null',
                        'base.member_id is not null', "base.sync_delay > interval 1 hour") }} as sale_profile_key,
    -- dimensi degeneratif
    base.sale_id,
    base.sale_no,
    base.line_no,
    rx.prescription_no,
    base.sale_status,
    base.sale_status = 'voided' as is_voided,
    base.sold_at,
    base.synced_at,
    base.voided_at,
    -- ukuran
    base.qty,
    base.unit_price,
    base.gross_amount,
    base.discount_amount,
    base.net_amount,
    base.qty * base.unit_cost as cogs_amount,
    base.net_amount - base.qty * base.unit_cost as gross_margin_amount,
    base.source_extracted_at
from base
left join {{ ref('dim_product') }} as dp
    on dp.product_id = base.product_id and base.sold_at >= dp.valid_from and base.sold_at < dp.valid_to
left join {{ ref('dim_member') }} as dm
    on dm.member_id = base.member_id and base.sold_at >= dm.valid_from and base.sold_at < dm.valid_to
left join {{ ref('dim_employee') }} as de
    on de.employee_id = base.cashier_employee_id and base.sold_at >= de.valid_from and base.sold_at < de.valid_to
left join {{ ref('stg_prescription') }} as rx
    on rx.prescription_id = base.prescription_id and rx.is_latest
