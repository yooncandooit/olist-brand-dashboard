-- 브랜드 라인별 월 추이: 주문 수, 매출, 배송 지연률, 평균 리뷰 점수
select
    date_trunc('month', purchased_at)::date as month,
    brand_line,
    count(*) as orders,
    round(sum(items_value)::numeric, 0) as revenue,
    round(100 * avg(case when is_late then 1.0 else 0 end) filter (where delivered_at is not null), 1) as late_rate_pct,
    round(avg(review_score)::numeric, 2) as avg_score
from orders
where order_status not in ('canceled', 'unavailable') and brand_line is not null
  and purchased_at >= date '2017-01-01'
  and purchased_at < date '2018-09-01'
group by 1, 2
order by 1, 2;
