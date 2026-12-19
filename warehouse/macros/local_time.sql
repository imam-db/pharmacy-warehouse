{# Turn a timestamptz into a local timestamp in the business time zone (WIB), without zone. #}
{% macro to_local(column) -%}
    timezone('{{ var("business_timezone") }}', {{ column }})
{%- endmacro %}

{# Date key yyyymmdd (integer) from a timestamptz, in the business time zone. #}
{% macro date_key(column) -%}
    cast(strftime(timezone('{{ var("business_timezone") }}', {{ column }}), '%Y%m%d') as integer)
{%- endmacro %}

{# Surrogate key of a dimension version: md5 of the natural key and the start of validity. #}
{% macro version_key(natural_key, valid_from) -%}
    md5(concat_ws('|', cast({{ natural_key }} as varchar), cast(epoch_us({{ valid_from }}) as varchar)))
{%- endmacro %}
