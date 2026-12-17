{#
  Kunci junk dimension dim_sale_profile. Dipakai di dim_sale_profile dan nanti di
  fct_sales_line, supaya kedua sisi pasti menghasilkan kunci yang sama.
#}
{% macro sale_profile_key(payment_method, is_prescription, is_member, is_late_sync) -%}
    md5(concat_ws('|', {{ payment_method }}, cast({{ is_prescription }} as varchar),
                  cast({{ is_member }} as varchar), cast({{ is_late_sync }} as varchar)))
{%- endmacro %}
