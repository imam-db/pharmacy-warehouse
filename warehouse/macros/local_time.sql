{# Ubah timestamptz menjadi timestamp lokal zona bisnis (WIB), tanpa zona. #}
{% macro to_local(column) -%}
    timezone('{{ var("business_timezone") }}', {{ column }})
{%- endmacro %}

{# Kunci tanggal yyyymmdd (integer) dari timestamptz, dalam zona bisnis. #}
{% macro date_key(column) -%}
    cast(strftime(timezone('{{ var("business_timezone") }}', {{ column }}), '%Y%m%d') as integer)
{%- endmacro %}

{# Surrogate key versi dimensi: md5 dari kunci natural dan awal masa berlaku. #}
{% macro version_key(natural_key, valid_from) -%}
    md5(concat_ws('|', cast({{ natural_key }} as varchar), cast(epoch_us({{ valid_from }}) as varchar)))
{%- endmacro %}
