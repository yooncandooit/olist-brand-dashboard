-- 배송 결과별 리뷰 점수: 제때 도착 vs 늦게 도착
select
    case when is_late then '예정일보다 늦게 도착' else '예정일 안에 도착' end as delivery_result,
    count(*) as orders,
    round(avg(review_score)::numeric, 2) as avg_score,
    round(100 * avg(case when review_score <= 2 then 1.0 else 0 end), 1) as low_score_pct
from orders
where order_status = 'delivered'
  and delivered_at is not null
  and review_score is not null
group by 1
order by 1;
