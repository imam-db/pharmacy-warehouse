# OLTP ERD (`pharmacy` schema)

Source of truth: [`oltp/schema.sql`](../oltp/schema.sql). The `created_at`/`updated_at` columns exist on every table and are not drawn here.

## Overview

```mermaid
erDiagram
    city ||--o{ branch : "located in"
    city ||--o{ supplier : "located in"
    city ||--o{ member : "lives in"
    branch ||--o{ employee : "posted to"
    branch ||--o{ member : "registered at"

    product_category ||--o{ product : "groups"
    product ||--o{ product_price : "price history"

    supplier ||--o{ purchase_order : "receives"
    branch ||--o{ purchase_order : "delivery destination"
    purchase_order ||--|{ purchase_order_line : "contains"
    product ||--o{ purchase_order_line : "ordered as"

    purchase_order ||--o{ goods_receipt : "received through"
    goods_receipt ||--|{ goods_receipt_line : "contains"
    purchase_order_line ||--o{ goods_receipt_line : "fulfilled by"
    product ||--o{ batch : "produced as"
    supplier ||--o{ batch : "supplies"
    batch ||--o{ goods_receipt_line : "arrives via"

    branch ||--o{ stock_batch : "holds"
    batch ||--o{ stock_batch : "spread across"

    stock_transfer ||--|{ stock_transfer_line : "contains"
    batch ||--o{ stock_transfer_line : "moved"
    branch ||--o{ stock_adjustment : "records"
    batch ||--o{ stock_adjustment : "adjusted"

    branch ||--o{ prescription : "receives"
    member |o--o{ prescription : "belongs to"

    branch ||--o{ sale : "happens at"
    employee ||--o{ sale : "cashier"
    member |o--o{ sale : "buyer"
    prescription |o--o{ sale : "redeemed through"
    sale ||--|{ sale_line : "contains"
    batch ||--o{ sale_line : "picked from (FEFO)"
    sale ||--|{ payment : "paid with"
```

## Detail by area

### Products and batches

```mermaid
erDiagram
    product_category {
        int category_id PK
        text name
    }
    product {
        int product_id PK
        text sku UK
        text name
        int category_id FK
        text drug_class "OTC … narcotic"
        bool requires_prescription
        text dosage_form
        text sales_unit
        int reorder_point
        int reorder_qty
        timestamptz deleted_at
    }
    product_price {
        bigint price_id PK
        int product_id FK
        numeric unit_price
        timestamptz valid_from
        timestamptz valid_to "NULL = active"
    }
    batch {
        bigint batch_id PK
        int product_id FK
        int supplier_id FK
        text batch_no
        date expiry_date
        numeric unit_cost
    }
    stock_batch {
        bigint stock_batch_id PK
        int branch_id FK
        bigint batch_id FK
        int qty_on_hand "mutable, >= 0"
    }
    product_category ||--o{ product : ""
    product ||--o{ product_price : ""
    product ||--o{ batch : ""
    batch ||--o{ stock_batch : ""
```

### Sales

```mermaid
erDiagram
    sale {
        bigint sale_id PK
        text sale_no UK
        int branch_id FK
        int cashier_id FK
        bigint member_id FK "NULL = not a member"
        bigint prescription_id FK
        text status "completed | voided"
        timestamptz sold_at
        timestamptz synced_at "late if the till was offline"
        timestamptz voided_at
    }
    sale_line {
        bigint sale_line_id PK
        bigint sale_id FK
        smallint line_no
        bigint batch_id FK
        int qty
        numeric unit_price
        numeric discount_amount
    }
    payment {
        bigint payment_id PK
        bigint sale_id FK
        text method "cash | debit | qris | ewallet"
        numeric amount
    }
    sale ||--|{ sale_line : ""
    sale ||--|{ payment : ""
```

## Design notes

- **`batch` vs. `stock_batch`**: a batch is a lot from a supplier (batch number, expiry, cost), while `stock_batch` is its quantity at one branch. A transfer moves qty between `stock_batch` rows without creating a new batch.
- **`sale_line` does not store `product_id`**: the product is derived from the batch. Storing it again would break 3NF and allow inconsistent data.
- **No total is stored on `sale`**: it is computed from `sale_line`. Whether the payment total matches is tested, not guarded with a derived column.
- **Cross-table rules** (prescription-only medicines need a prescription, FEFO, `payment` total = `sale_line` total) cannot be CHECK constraints. The simulator upholds them, and pytest and dbt tests verify them.
