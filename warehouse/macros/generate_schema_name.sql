{#
  Use the schema name as is (staging, intermediate, marts, reference),
  not dbt's default "<target_schema>_<schema>" combination.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
