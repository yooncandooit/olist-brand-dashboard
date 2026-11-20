-- shortcut: 공개 데이터라 "오늘"을 테이블로 흉내 낸다. 실제 주문이 들어오는 DB면 now()로 바꾼다
create or replace table sim_clock as select date '2018-06-01' as today;
