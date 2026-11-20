# /// script
# dependencies = ["duckdb>=1.1", "python-dotenv>=1.0"]
# ///
import os
import sys
from pathlib import Path

import duckdb
from dotenv import load_dotenv

ROOT = Path(__file__).parent
TABLES = ["brand_lines", "order_items", "reviews", "orders", "sellers", "sim_clock"]


LABELS = ROOT / "data/review_labels.parquet"


def build(con):
    for sql in sorted((ROOT / "sql").glob("*.sql")):
        con.execute(sql.read_text())
    # LLM 리뷰 분류 결과는 scripts/classify_reviews.py --all 실행 후에만 있다
    if LABELS.exists():
        con.execute(f"create or replace table review_labels as select review_id, llm_label as complaint_type, model from read_parquet('{LABELS}')")
        TABLES.append("review_labels")


def check(con):
    one = lambda q: con.sql(q).fetchall()[0][0]
    assert one("select count(*) - count(distinct order_id) from orders") == 0, "orders: 주문 중복"
    assert one("select count(*) - count(distinct order_id) from reviews") == 0, "reviews: 주문당 리뷰 중복"
    unmapped = con.sql("""
        select distinct category from order_items
        where brand_line = '미분류' and category is not null
    """).fetchall()
    assert not unmapped, f"브랜드 라인 기준표에 없는 카테고리: {unmapped}"
    raw_total = one("select sum(price) from read_csv('data/raw/olist_order_items_dataset.csv')")
    assert abs(one("select sum(items_value) from orders") - raw_total) < 0.01, "orders: 상품 금액 합계 불일치"
    if "review_labels" in TABLES:
        assert one("select count(*) - count(distinct review_id) from review_labels") == 0, "review_labels: 리뷰 중복"
        print(f"분류 누락 {one('select count(*) from review_labels where complaint_type is null'):,}건")
    for t in TABLES:
        print(f"{t:12} {one(f'select count(*) from {t}'):>8,}")


def load_postgres(con):
    load_dotenv(ROOT / ".env")
    con.execute("install postgres; load postgres;")
    dsn = f"host=127.0.0.1 port=5433 dbname=olist user={os.environ['POSTGRES_USER']} password={os.environ['POSTGRES_PASSWORD']}"
    try:
        con.execute("attach $dsn as pg (type postgres)", {"dsn": dsn})
    except duckdb.Error as e:
        # 오류 메시지에 접속 문자열(비밀번호 포함)이 그대로 찍히지 않게 가린다
        raise SystemExit(str(e).replace(os.environ["POSTGRES_PASSWORD"], "***")) from None
    for t in TABLES:
        con.execute(f"create or replace table pg.{t} as select * from {t}")
    print("PostgreSQL 적재 완료")


if __name__ == "__main__":
    os.chdir(ROOT)
    con = duckdb.connect("olist.duckdb")
    build(con)
    check(con)
    if "--load" in sys.argv:
        load_postgres(con)
