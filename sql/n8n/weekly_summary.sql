-- 매주 요약: 최근 7일과 그 전 7일을 브랜드 라인별로 비교해 나빠진 라인만 남긴다
with clock as (select today::timestamp as today from sim_clock),
win as (
    select
        o.brand_line,
        case when o.purchased_at >= c.today - interval '7 days' then 'this' else 'prev' end as wk,
        o.is_late,
        o.delivered_at,
        o.review_score,
        l.complaint_type
    from orders o
    cross join clock c
    left join reviews r using (order_id)
    left join review_labels l using (review_id)
    where o.purchased_at >= c.today - interval '14 days'
      and o.purchased_at < c.today
      and o.brand_line is not null
      and o.brand_line <> '미분류'
      and o.order_status not in ('canceled', 'unavailable')
),
agg as (
    select
        brand_line,
        wk,
        count(*) as orders,
        avg(case when is_late then 1.0 else 0 end) filter (where delivered_at is not null) as late_rate,
        avg(review_score) as avg_score,
        avg(case when complaint_type not in ('none') then 1.0 else 0 end) filter (where complaint_type is not null) as complaint_rate
    from win
    group by 1, 2
)
select
    (select today::date from sim_clock) as today,
    t.brand_line,
    t.orders,
    p.orders as prev_orders,
    round(100 * t.late_rate::numeric, 1) as late_pct,
    round(100 * (t.late_rate - p.late_rate)::numeric, 1) as late_change_pp,
    round(t.avg_score::numeric, 2) as avg_score,
    round((t.avg_score - p.avg_score)::numeric, 2) as score_change,
    round(100 * (t.complaint_rate - p.complaint_rate)::numeric, 1) as complaint_change_pp
from agg t
join agg p on p.brand_line = t.brand_line and p.wk = 'prev'
where t.wk = 'this'
  -- 주문이 적으면 비율이 크게 출렁여서 양쪽 주 모두 30건 이상인 라인만 본다
  and t.orders >= 30 and p.orders >= 30
  and (t.late_rate > p.late_rate + 0.02 or t.avg_score < p.avg_score - 0.1 or t.complaint_rate > p.complaint_rate + 0.03)
order by score_change, late_change_pp desc;
