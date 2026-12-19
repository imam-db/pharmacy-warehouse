{#
  Key of the junk dimension dim_sale_profile. Used in dim_sale_profile and later in
  fct_sales_line, so both sides are guaranteed to produce the same key.
#}
{% macro sale_profile_key(payment_method, is_prescription, is_member, is_late_sync) -%}
    md5(concat_ws('|', {{ payment_method }}, cast({{ is_prescription }} as varchar),
                  cast({{ is_member }} as varchar), cast({{ is_late_sync }} as varchar)))
{%- endmacro %}
