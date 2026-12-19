# Star schema (`marts`)

Source of truth: the dbt models in [`warehouse/models/marts/`](../warehouse/models/marts/) and their column descriptions in `_dimensions.yml` and `_facts.yml`. Key and time-range conventions: [ADR 0005](adr/0005-key-and-dimension-range-conventions.md).

## Data flow

```mermaid
flowchart LR
    sim["Simulator<br/>simulated clock, seed"] --> oltp[("Postgres OLTP<br/>21 3NF tables")]
    oltp -- "daily extract<br/>updated_at watermark" --> raw[("DuckDB raw<br/>append-only, all versions")]
    raw --> stg["staging<br/>versions + is_latest"]
    stg --> int["intermediate<br/>SCD2 versions, stock ledger"]
    int --> marts["marts<br/>8 dimensions, 4 facts"]
    stg --> marts
    marts --> ana["analysis/<br/>10 questions"]
    marts --> docs["dbt docs<br/>GitHub Pages"]
```

## Facts and their dimensions

Every fact is joined to dimensions through surrogate keys. SCD2 dimensions (product, member, employee) are chosen by event time, so one product can appear with several `product_key` values in facts from different times.

```mermaid
erDiagram
    fct_sales_line }o--|| dim_date : "date_key"
    fct_sales_line }o--|| dim_branch : "branch_key"
    fct_sales_line }o--|| dim_product : "product_key (version at time of sale)"
    fct_sales_line }o--|| dim_member : "member_key (version, -1 = non-member)"
    fct_sales_line }o--|| dim_employee : "cashier_key (version)"
    fct_sales_line }o--|| dim_batch : "batch_key"
    fct_sales_line }o--|| dim_sale_profile : "sale_profile_key"

    fct_stock_movement }o--|| dim_date : "date_key"
    fct_stock_movement }o--|| dim_branch : "branch_key"
    fct_stock_movement }o--|| dim_product : "product_key"
    fct_stock_movement }o--|| dim_batch : "batch_key"
    fct_stock_movement }o--|| dim_supplier : "supplier_key"
    fct_stock_movement }o--|| dim_employee : "employee_key (-1 = not recorded)"

    fct_stock_daily }o--|| dim_date : "date_key"
    fct_stock_daily }o--|| dim_branch : "branch_key"
    fct_stock_daily }o--|| dim_product : "product_key"
    fct_stock_daily }o--|| dim_batch : "batch_key"
    fct_stock_daily }o--|| dim_supplier : "supplier_key"

    fct_purchase_order_line }o--|| dim_date : "ordered / received / paid (-1 = not yet)"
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
        int qty "signed: + in, - out"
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
        timestamptz valid_to "9999-12-31 if current"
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
        int date_key PK "yyyymmdd, -1 = has not happened"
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

| Fact | Kind | One row = | Built from |
| --- | --- | --- | --- |
| `fct_sales_line` | transaction, incremental | one item in one till transaction | latest version of `sale_line` + `sale` |
| `fct_stock_movement` | transaction | one stock movement of one batch at one branch | the `int_stock_movements` ledger (receipt, sale, void, transfer, adjustment) |
| `fct_stock_daily` | periodic snapshot | one batch at one branch at the end of one day | version history of `stock_batch` in raw |
| `fct_purchase_order_line` | accumulating snapshot | one purchase order line | PO + goods receipts |

The bus matrix and implementation details are in [spec §7](specs/pharmacy-warehouse.md#7-warehouse-dbt).
