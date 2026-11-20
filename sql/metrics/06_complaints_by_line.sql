-- 브랜드 라인별 불만 유형 구성: 불만이 있는 리뷰 중 각 유형이 차지하는 비율
select
    o.brand_line,
    l.complaint_type,
    count(*) as reviews,
    round(100.0 * count(*) / sum(count(*)) over (partition by o.brand_line), 1) as share_pct
from orders o
join reviews r using (order_id)
join review_labels l using (review_id)
where o.brand_line is not null
  and l.complaint_type is not null
  and l.complaint_type <> 'none'
group by 1, 2
order by 1, reviews desc;
