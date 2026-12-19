-- Employee dimension, SCD Type 2 (assigned branch and role). The name uses the latest value.
-- Row employee_id = -1 is for movements without a recorded employee.

select
    {{ version_key('v.employee_id', 'v.valid_from') }} as employee_key,
    v.employee_id,
    e.employee_name,
    v.employee_role,
    v.branch_code,
    v.branch_name,
    e.hired_on,
    v.is_deleted,
    v.valid_from,
    v.valid_to,
    v.is_current
from {{ ref('int_employee_versions') }} as v
inner join {{ ref('stg_employee') }} as e
    on e.employee_id = v.employee_id and e.is_latest

union all

-- Special row for movements without a recorded employee (e.g. transfers between branches).
select
    '-1', -1, 'Tidak tercatat', null, null, null, null, false,
    cast('1900-01-01 00:00:00+00' as timestamptz),
    cast('{{ var("scd_end_of_time") }}' as timestamptz),
    true
