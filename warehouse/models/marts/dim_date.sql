-- Date dimension (WIB calendar) with national public holidays and the rainy season.

with days as (
    select cast(range as date) as date_day
    from range(date '{{ var("date_spine_start") }}', date '{{ var("date_spine_end") }}' + 1, interval 1 day)
)

select
    cast(strftime(d.date_day, '%Y%m%d') as integer) as date_key,
    d.date_day,
    year(d.date_day) as year,
    quarter(d.date_day) as quarter,
    month(d.date_day) as month,
    [
        'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September',
        'Oktober', 'November', 'Desember'
    ][month(d.date_day)
    ] as month_name,
    cast(date_trunc('month', d.date_day) as date) as month_start,
    day(d.date_day) as day_of_month,
    isodow(d.date_day) as iso_day_of_week,
    ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu'][isodow(d.date_day)] as day_name,
    isodow(d.date_day) >= 6 as is_weekend,
    weekofyear(d.date_day) as iso_week,
    h.holiday_name,
    h.holiday_date is not null as is_public_holiday,
    month(d.date_day) in (11, 12, 1, 2, 3) as is_rainy_season
from days as d
left join {{ ref('id_public_holidays') }} as h on h.holiday_date = d.date_day

union all

-- Special row for milestones that have not happened yet (e.g. a PO not yet received), so
-- the date foreign keys in the facts are never NULL (ADR 0005).
select
    -1,
    null,
    null,
    null,
    null,
    'Belum terjadi',
    null,
    null,
    null,
    'Belum terjadi',
    null,
    null,
    null,
    false,
    null
