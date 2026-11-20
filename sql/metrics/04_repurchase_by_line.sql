-- 브랜드 라인별 재구매율: 그 라인을 처음 산 고객 중 이후 다시 주문한 고객 비율 (라인 무관)
with delivered as (
    select customer_unique_id, brand_line, purchased_at
    from orders
    where order_status = 'delivered'
),
first_in_line as (
    select customer_unique_id, brand_line, min(purchased_at) as first_at
    from delivered
    group by 1, 2
),
last_order as (
    select customer_unique_id, max(purchased_at) as last_at
    from delivered
    group by 1
)
select
    f.brand_line,
    count(*) as customers,
    count(*) filter (where l.last_at > f.first_at) as repurchased,
    round(100.0 * count(*) filter (where l.last_at > f.first_at) / count(*), 2) as repurchase_rate_pct
from first_in_line f
join last_order l using (customer_unique_id)
group by 1
order by repurchase_rate_pct desc;
