-- Member retention per sign-up month cohort: percentage of members who shop in month k after signing up
-- Month 0 = sign-up month. Cohorts January–June 2025, so every cohort has at least 6 months of observation.
with member_sales as (
    select distinct
        m.member_id,
        m.cohort_month,
        date_diff('month', m.cohort_month, d.month_start) as month_no
    from marts.fct_sales_line as f
    inner join marts.dim_member as m using (member_key)
    inner join marts.dim_date as d using (date_key)
    where m.is_member and not f.is_voided
),

cohort_size as (
    select
        cohort_month,
        count(distinct member_id) as members
    from marts.dim_member
    where is_member and cohort_month between date '2025-01-01' and date '2025-06-01'
    group by all
),

active as (
    select
        cohort_month,
        month_no,
        count(*) as active
    from member_sales
    group by all
)

select
    strftime(c.cohort_month, '%Y-%m') as kohort,
    c.members as member_baru,
    round(100.0 * max(a.active) filter (where a.month_no = 0) / c.members, 1) as bulan_0,
    round(100.0 * max(a.active) filter (where a.month_no = 1) / c.members, 1) as bulan_1,
    round(100.0 * max(a.active) filter (where a.month_no = 2) / c.members, 1) as bulan_2,
    round(100.0 * max(a.active) filter (where a.month_no = 3) / c.members, 1) as bulan_3,
    round(100.0 * max(a.active) filter (where a.month_no = 4) / c.members, 1) as bulan_4,
    round(100.0 * max(a.active) filter (where a.month_no = 5) / c.members, 1) as bulan_5,
    round(100.0 * max(a.active) filter (where a.month_no = 6) / c.members, 1) as bulan_6
from cohort_size as c
left join active as a using (cohort_month)
group by c.cohort_month, c.members
order by kohort
