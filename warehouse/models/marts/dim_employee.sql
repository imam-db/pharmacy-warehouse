-- Dimensi karyawan, SCD Type 2 (cabang penempatan dan peran). Nama memakai nilai terbaru.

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
