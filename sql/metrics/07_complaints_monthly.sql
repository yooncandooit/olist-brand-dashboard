-- 월별 불만 유형 건수 추이 (본문 있는 리뷰, 불만 없음 제외)
select
    date_trunc('month', o.purchased_at)::date as month,
    l.complaint_type,
    count(*) as reviews
from orders o
join reviews r using (order_id)
join review_labels l using (review_id)
where l.complaint_type is not null
  and l.complaint_type <> 'none'
  and o.purchased_at >= date '2017-01-01'
  and o.purchased_at < date '2018-09-01'
group by 1, 2
order by 1, 2;
