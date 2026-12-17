-- Penjualan bersih per bulan × kategori × kota × member/non-member, langsung di OLTP (Postgres).
-- Tujuh tabel dan enam join. Kategori yang didapat adalah kategori *saat ini*: OLTP tidak menyimpan
-- riwayat reklasifikasi, jadi produk yang pindah kategori dihitung di kategori barunya untuk seluruh tahun.
select
    date_trunc('month', s.sold_at at time zone 'Asia/Jakarta')::date as month,
    pc.name as category,
    c.name as city,
    s.member_id is not null as is_member,
    sum(sl.qty * sl.unit_price - sl.discount_amount) as net_amount
from pharmacy.sale_line as sl
join pharmacy.sale as s on s.sale_id = sl.sale_id
join pharmacy.branch as b on b.branch_id = s.branch_id
join pharmacy.city as c on c.city_id = b.city_id
join pharmacy.batch as bt on bt.batch_id = sl.batch_id
join pharmacy.product as p on p.product_id = bt.product_id
join pharmacy.product_category as pc on pc.category_id = p.category_id
where s.status = 'completed'
group by 1, 2, 3, 4
