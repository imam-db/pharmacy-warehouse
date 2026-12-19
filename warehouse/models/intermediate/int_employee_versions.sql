-- SCD2 versions of employees. Tracked: assigned branch (transfers) and role.

with states as (
    select
        e.employee_id,
        {{ effective_from('e') }} as changed_at,
        e.branch_id,
        b.branch_code,
        b.branch_name,
        e.employee_role,
        e.deleted_at is not null as is_deleted
    from {{ ref('stg_employee') }} as e
    left join {{ ref('stg_branch') }} as b
        on b.branch_id = e.branch_id and b.is_latest
)

{{ scd2_ranges('states', 'employee_id', ['branch_id', 'employee_role', 'is_deleted']) }}
