# ERD OLTP (skema `pharmacy`)

Sumber kebenaran: [`oltp/schema.sql`](../oltp/schema.sql). Kolom `created_at`/`updated_at` ada di semua tabel dan tidak digambar di sini.

## Gambaran besar

```mermaid
erDiagram
    city ||--o{ branch : "lokasi"
    city ||--o{ supplier : "lokasi"
    city ||--o{ member : "domisili"
    branch ||--o{ employee : "penempatan"
    branch ||--o{ member : "daftar di"

    product_category ||--o{ product : "mengelompokkan"
    product ||--o{ product_price : "riwayat harga"

    supplier ||--o{ purchase_order : "menerima"
    branch ||--o{ purchase_order : "tujuan kirim"
    purchase_order ||--|{ purchase_order_line : "berisi"
    product ||--o{ purchase_order_line : "dipesan"

    purchase_order ||--o{ goods_receipt : "diterima lewat"
    goods_receipt ||--|{ goods_receipt_line : "berisi"
    purchase_order_line ||--o{ goods_receipt_line : "dipenuhi oleh"
    product ||--o{ batch : "diproduksi sebagai"
    supplier ||--o{ batch : "memasok"
    batch ||--o{ goods_receipt_line : "datang lewat"

    branch ||--o{ stock_batch : "menyimpan"
    batch ||--o{ stock_batch : "tersebar di"

    stock_transfer ||--|{ stock_transfer_line : "berisi"
    batch ||--o{ stock_transfer_line : "dipindah"
    branch ||--o{ stock_adjustment : "mencatat"
    batch ||--o{ stock_adjustment : "disesuaikan"

    branch ||--o{ prescription : "menerima"
    member |o--o{ prescription : "milik"

    branch ||--o{ sale : "terjadi di"
    employee ||--o{ sale : "kasir"
    member |o--o{ sale : "pembeli"
    prescription |o--o{ sale : "ditebus lewat"
    sale ||--|{ sale_line : "berisi"
    batch ||--o{ sale_line : "diambil dari (FEFO)"
    sale ||--|{ payment : "dibayar dengan"
```

## Detail per area

### Produk dan batch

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
        text drug_class "bebas … narkotika"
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
        timestamptz valid_to "NULL = aktif"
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

### Penjualan

```mermaid
erDiagram
    sale {
        bigint sale_id PK
        text sale_no UK
        int branch_id FK
        int cashier_id FK
        bigint member_id FK "NULL = bukan member"
        bigint prescription_id FK
        text status "completed | voided"
        timestamptz sold_at
        timestamptz synced_at "telat bila kasir offline"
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

## Catatan desain

- **`batch` vs. `stock_batch`**: batch adalah lot dari supplier (no. batch, expiry, biaya), sedangkan `stock_batch` adalah jumlahnya di satu cabang. Transfer memindahkan qty antar `stock_batch` tanpa membuat batch baru.
- **`sale_line` tidak menyimpan `product_id`**: produk diturunkan dari batch. Menyimpannya lagi akan melanggar 3NF dan membuka peluang data tidak konsisten.
- **Total tidak disimpan di `sale`**: dihitung dari `sale_line`. Kesesuaian total pembayaran diuji, bukan dijaga dengan kolom turunan.
- **Aturan lintas tabel** (obat keras wajib resep, FEFO, total `payment` = total `sale_line`) tidak bisa jadi CHECK constraint. Simulator menjaganya, lalu pytest dan tes dbt memeriksanya.
