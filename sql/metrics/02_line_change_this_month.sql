-- 브랜드 라인별로 이번 달에 무엇이 나빠졌는지 (나빠진 순)
with params as (select date '2018-08-01' as this_month),
monthly as (
    select
        brand_line,
        date_trunc('month', purchased_at)::date as month,
        count(*) as orders,
        sum(items_value) as revenue,
        avg(case when is_late then 1.0 else 0 end) filter (where delivered_at is not null) as late_rate,
        avg(review_score) as avg_score
    from orders
    where order_status not in ('canceled', 'unavailable') and brand_line is not null
    group by 1, 2
)
select
    m.brand_line,
    m.orders,
    round(100 * (m.revenue / p.revenue - 1)::numeric, 1) as revenue_change_pct,
    round(100 * m.late_rate::numeric, 1) as late_rate_pct,
    round(100 * (m.late_rate - p.late_rate)::numeric, 1) as late_rate_change_pp,
    round(m.avg_score::numeric, 2) as avg_score,
    round((m.avg_score - p.avg_score)::numeric, 2) as avg_score_change
from monthly m
join monthly p on p.brand_line = m.brand_line and p.month = (m.month - interval '1 month')::date
where m.month = (select this_month from params)
order by avg_score_change, late_rate_change_pp desc;
