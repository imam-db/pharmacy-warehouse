-- Product dimension, SCD Type 2: a new version when price, category, or drug attributes change.
-- Facts reference the version in effect when the transaction happened (not the latest version).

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
