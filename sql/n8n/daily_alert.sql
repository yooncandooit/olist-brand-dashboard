-- 매일 알림: 어제 들어온 주문 중 지연 위험 상위 20건 + 예정일이 지났는데 아직 못 받은 주문
-- 위험 점수 = 판매자 과거 지연률(주문 20건 기준으로 전체 평균에 당김) + 고객 지역 과거 지연률
-- 2018-01 기준 시간 분할 검증: 상위 5% 주문의 실제 지연 19.7% vs 전체 9.2%
with clock as (select today::timestamp as today from sim_clock),
hist as (
    select o.* from orders o, clock c
    where o.delivered_at is not null and o.delivered_at < c.today
),
base as (select avg(case when is_late then 1.0 else 0 end) as r from hist),
seller as (
    select main_seller_id, count(*) as n, avg(case when is_late then 1.0 else 0 end) as r
    from hist group by 1
),
state as (
    select customer_state, avg(case when is_late then 1.0 else 0 end) as r
    from hist group by 1
),
risk as (
    select
        'risk' as alert,
        o.order_id,
        o.brand_line,
        o.customer_state,
        o.purchased_at::date as purchased,
        o.estimated_at::date as estimated,
        round((100 * ((coalesce(s.n, 0) * coalesce(s.r, 0) + 20 * b.r) / (coalesce(s.n, 0) + 20)
                     + coalesce(st.r, b.r)))::numeric, 1) as score
    from orders o
    cross join clock c
    cross join base b
    left join seller s using (main_seller_id)
    left join state st using (customer_state)
    where o.purchased_at >= c.today - interval '1 day'
      and o.purchased_at < c.today
      and o.order_status not in ('canceled', 'unavailable')
    order by score desc
    limit 20
),
overdue as (
    select
        'overdue' as alert,
        o.order_id,
        o.brand_line,
        o.customer_state,
        o.purchased_at::date,
        o.estimated_at::date,
        (c.today::date - o.estimated_at::date)::numeric as score
    from orders o, clock c
    where o.estimated_at < c.today
      and o.purchased_at < c.today
      and (o.delivered_at is null or o.delivered_at >= c.today)
      and o.order_status not in ('canceled', 'unavailable')
    order by score desc
    limit 20
)
select (select today::date from sim_clock) as today, * from risk
union all
select (select today::date from sim_clock), * from overdue;
