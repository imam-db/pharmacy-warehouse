{#
  Pakai nama schema apa adanya (staging, intermediate, marts, reference),
  bukan gabungan "<target_schema>_<schema>" bawaan dbt.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
