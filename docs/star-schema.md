# Star schema (`marts`)

Sumber kebenaran: model dbt di [`warehouse/models/marts/`](../warehouse/models/marts/) beserta deskripsi kolomnya di `_dimensions.yml` dan `_facts.yml`. Konvensi kunci dan rentang waktu: [ADR 0005](adr/0005-konvensi-kunci-dan-rentang-dimensi.md).

## Alur data

```mermaid
flowchart LR
    sim["Simulator<br/>jam simulasi, seed"] --> oltp[("Postgres OLTP<br/>21 tabel 3NF")]
    oltp -- "extract harian<br/>watermark updated_at" --> raw[("DuckDB raw<br/>append-only, semua versi")]
    raw --> stg["staging<br/>versi + is_latest"]
    stg --> int["intermediate<br/>versi SCD2, ledger stok"]
    int --> marts["marts<br/>8 dimensi, 4 fakta"]
    stg --> marts
    marts --> ana["analysis/<br/>10 pertanyaan"]
    marts --> docs["dbt docs<br/>GitHub Pages"]
```

## Fakta dan dimensinya

Setiap fakta dijoin ke dimensi lewat surrogate key. Dimensi SCD2 (produk, member, karyawan) dipilih berdasarkan waktu kejadian, jadi satu produk bisa muncul dengan beberapa `product_key` di fakta yang berbeda waktunya.

```mermaid
erDiagram
    fct_sales_line }o--|| dim_date : "date_key"
    fct_sales_line }o--|| dim_branch : "branch_key"
    fct_sales_line }o--|| dim_product : "product_key (versi saat jual)"
    fct_sales_line }o--|| dim_member : "member_key (versi, -1 = non-member)"
    fct_sales_line }o--|| dim_employee : "cashier_key (versi)"
    fct_sales_line }o--|| dim_batch : "batch_key"
    fct_sales_line }o--|| dim_sale_profile : "sale_profile_key"

    fct_stock_movement }o--|| dim_date : "date_key"
    fct_stock_movement }o--|| dim_branch : "branch_key"
    fct_stock_movement }o--|| dim_product : "product_key"
    fct_stock_movement }o--|| dim_batch : "batch_key"
    fct_stock_movement }o--|| dim_supplier : "supplier_key"
    fct_stock_movement }o--|| dim_employee : "employee_key (-1 = tidak tercatat)"

    fct_stock_daily }o--|| dim_date : "date_key"
    fct_stock_daily }o--|| dim_branch : "branch_key"
    fct_stock_daily }o--|| dim_product : "product_key"
    fct_stock_daily }o--|| dim_batch : "batch_key"
    fct_stock_daily }o--|| dim_supplier : "supplier_key"

    fct_purchase_order_line }o--|| dim_date : "ordered / received / paid (-1 = belum)"
    fct_purchase_order_line }o--|| dim_branch : "branch_key"
    fct_purchase_order_line }o--|| dim_product : "product_key"
    fct_purchase_order_line }o--|| dim_supplier : "supplier_key"

    fct_sales_line {
        bigint sale_line_id PK
        int qty
        decimal net_amount
        decimal cogs_amount
        decimal gross_margin_amount
        boolean is_voided
    }
    fct_stock_movement {
        varchar movement_id PK
        varchar movement_type
        int qty "bertanda: + masuk, - keluar"
        decimal stock_value
    }
    fct_stock_daily {
        int date_key PK
        varchar branch_key PK
        varchar batch_key PK
        int qty_on_hand
        decimal stock_value
        int days_to_expiry
    }
    fct_purchase_order_line {
        bigint po_line_id PK
        int qty_ordered
        int qty_received
        int days_order_to_first_receipt
        boolean is_late
        boolean is_short_shipped
    }
    dim_product {
        varchar product_key PK "md5(id, valid_from)"
        int product_id
        varchar category_name
        decimal unit_price
        timestamptz valid_from
        timestamptz valid_to "9999-12-31 bila aktif"
        boolean is_current
    }
    dim_member {
        varchar member_key PK
        bigint member_id
        varchar city_name
        varchar member_tier
        date cohort_month
        timestamptz valid_from
        timestamptz valid_to
    }
    dim_employee {
        varchar employee_key PK
        int employee_id
        varchar employee_role
        varchar branch_code
        timestamptz valid_from
        timestamptz valid_to
    }
    dim_date {
        int date_key PK "yyyymmdd, -1 = belum terjadi"
        date date_day
        boolean is_public_holiday
        boolean is_rainy_season
    }
    dim_branch {
        varchar branch_key PK
        varchar branch_code
        varchar city_name
    }
    dim_supplier {
        varchar supplier_key PK
        varchar supplier_code
        int typical_lead_days
    }
    dim_batch {
        varchar batch_key PK
        date expiry_date
        decimal unit_cost
        boolean is_short_dated
    }
    dim_sale_profile {
        varchar sale_profile_key PK
        varchar payment_method
        boolean is_prescription
        boolean is_member
        boolean is_late_sync
    }
```

## Grain

| Fakta | Jenis | Satu baris = | Dibangun dari |
| --- | --- | --- | --- |
| `fct_sales_line` | transaction, incremental | satu item di satu transaksi kasir | versi terbaru `sale_line` + `sale` |
| `fct_stock_movement` | transaction | satu pergerakan stok satu batch di satu cabang | ledger `int_stock_movements` (terima, jual, void, transfer, penyesuaian) |
| `fct_stock_daily` | periodic snapshot | satu batch di satu cabang di akhir satu hari | riwayat versi `stock_batch` di raw |
| `fct_purchase_order_line` | accumulating snapshot | satu baris purchase order | PO + penerimaan barang |

Bus matrix dan rincian implementasinya ada di [spesifikasi §7](specs/pharmacy-warehouse.md#7-warehouse-dbt).
