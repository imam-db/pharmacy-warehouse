-- Dimensi produk, SCD Type 2: versi baru saat harga, kategori, atau atribut obat berubah.
-- Fakta merujuk versi yang berlaku saat transaksi terjadi (bukan versi terbaru).

select
    {{ version_key('product_id', 'valid_from') }} as product_key,
    product_id,
    sku,
    product_name,
    category_name,
    drug_class,
    requires_prescription,
    dosage_form,
    strength,
    sales_unit,
    unit_price,
    is_deleted,
    valid_from,
    valid_to,
    is_current
from {{ ref('int_product_versions') }}
