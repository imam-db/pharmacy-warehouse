-- Net sales per month × category × city × member/non-member, directly on the OLTP (Postgres).
-- Seven tables and six joins. The category obtained is the *current* category: the OLTP does not keep
-- reclassification history, so a product that moved category is counted in its new category for the whole year.
select
    cast(date_trunc('month', s.sold_at at time zone 'Asia/Jakarta') as date) as month,
    pc.name as category,
    c.name as city,
    s.member_id is not null as is_member,
    sum(sl.qty * sl.unit_price - sl.discount_amount) as net_amount
from pharmacy.sale_line as sl
inner join pharmacy.sale as s on s.sale_id = sl.sale_id
inner join pharmacy.branch as b on b.branch_id = s.branch_id
inner join pharmacy.city as c on c.city_id = b.city_id
inner join pharmacy.batch as bt on bt.batch_id = sl.batch_id
inner join pharmacy.product as p on p.product_id = bt.product_id
inner join pharmacy.product_category as pc on pc.category_id = p.category_id
where s.status = 'completed'
group by 1, 2, 3, 4
