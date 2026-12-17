-- Karyawan; branch_id berubah saat mutasi.
-- Satu baris per versi (kunci, updated_at); is_latest = state terbaru.
with versions as (
    {{ raw_versions('employee', 'employee_id') }}
)

select
    employee_id,
    branch_id,
    full_name as employee_name,
    role as employee_role,
    license_no,
    hired_on,
    deleted_at,
    created_at,
    updated_at,
    _extracted_at as extracted_at,
    _batch_id as extract_batch_id,
    version_no,
    is_latest
from versions
