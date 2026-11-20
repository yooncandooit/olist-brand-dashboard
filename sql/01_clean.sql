create or replace table brand_lines as
select * from read_csv('data/brand_lines.csv', header = true);

create or replace table order_items as
select
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    p.product_category_name as category,
    coalesce(b.brand_line, '미분류') as brand_line,
    i.price,
    i.freight_value,
    p.product_weight_g
from read_csv('data/raw/olist_order_items_dataset.csv') i
join read_csv('data/raw/olist_products_dataset.csv') p using (product_id)
left join brand_lines b on b.category = p.product_category_name;

-- 한 주문에 리뷰가 여러 개면 가장 마지막에 답변된 리뷰만 남긴다
create or replace table reviews as
select order_id, review_id, review_score, review_comment_title, review_comment_message,
       review_creation_date, review_answer_timestamp
from read_csv('data/raw/olist_order_reviews_dataset.csv')
qualify row_number() over (partition by order_id order by review_answer_timestamp desc, review_id) = 1;

create or replace table orders as
with items as (
    select order_id,
           count(*) as n_items,
           sum(price) as items_value,
           sum(freight_value) as freight_value,
           -- 주문의 브랜드 라인은 가장 비싼 상품 기준
           arg_max(brand_line, price) as brand_line,
           arg_max(seller_id, price) as main_seller_id
    from order_items
    group by order_id
),
payments as (
    select order_id, sum(payment_value) as payment_value, arg_max(payment_type, payment_value) as payment_type
    from read_csv('data/raw/olist_order_payments_dataset.csv')
    group by order_id
)
select
    o.order_id,
    c.customer_unique_id,
    c.customer_state,
    o.order_status,
    o.order_purchase_timestamp as purchased_at,
    o.order_approved_at as approved_at,
    o.order_delivered_carrier_date as shipped_at,
    o.order_delivered_customer_date as delivered_at,
    o.order_estimated_delivery_date as estimated_at,
    o.order_delivered_customer_date > o.order_estimated_delivery_date as is_late,
    date_diff('day', o.order_purchase_timestamp, o.order_delivered_customer_date) as delivery_days,
    i.n_items,
    i.items_value,
    i.freight_value,
    p.payment_value,
    p.payment_type,
    i.brand_line,
    i.main_seller_id,
    r.review_score,
    r.review_comment_message is not null as has_review_text
from read_csv('data/raw/olist_orders_dataset.csv') o
join read_csv('data/raw/olist_customers_dataset.csv') c using (customer_id)
left join items i using (order_id)
left join payments p using (order_id)
left join reviews r using (order_id);

create or replace table sellers as
select * from read_csv('data/raw/olist_sellers_dataset.csv');
