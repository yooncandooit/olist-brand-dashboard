# /// script
# dependencies = ["duckdb>=1.1", "pandas>=2"]
# ///
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
HOLDOUT = "--holdout" in sys.argv
# 홀드아웃: 분류 지시문을 만들 때 보지 않은 리뷰로만 정확도를 잰다 (기존 표본과 겹치지 않게)
OUT = ROOT / ("data/labels/holdout.csv" if HOLDOUT else "data/labels/sample.csv")
# 무작위로 뽑으면 5점 칭찬이 대부분이라 불만 유형이 거의 안 나와서 낮은 점수 비중을 높인다
PER_SCORE = {1: 15, 2: 7, 3: 8, 4: 10, 5: 10} if HOLDOUT else {1: 60, 2: 30, 3: 30, 4: 40, 5: 40}
SEED = 0.77 if HOLDOUT else 0.42

con = duckdb.connect(str(ROOT / "olist.duckdb"), read_only=True)
con.execute(f"select setseed({SEED})").fetchall()
exclude = ""
if HOLDOUT:
    exclude = f"and review_id not in (select review_id from read_csv('{ROOT / 'data/labels/sample.csv'}'))"
parts = [
    f"""(select review_id, order_id, review_score, review_comment_title as title, review_comment_message as message
        from reviews where review_comment_message is not null and review_score = {s} {exclude}
        qualify row_number() over (partition by review_id order by order_id) = 1
        order by random() limit {n})"""
    for s, n in PER_SCORE.items()
]
sample = con.sql(" union all ".join(parts) + " order by random()").df()
scores = sample["review_score"].value_counts().sort_index()
# 점수를 보고 라벨을 매기지 않도록 라벨링 파일에서는 뺀다 (review_id로 다시 붙일 수 있음)
sample = sample.drop(columns="review_score")
sample["label"] = ""
sample["note"] = ""

assert len(sample) == sum(PER_SCORE.values()), len(sample)
assert sample["review_id"].is_unique
OUT.parent.mkdir(parents=True, exist_ok=True)
if OUT.exists():
    raise SystemExit(f"{OUT} 이미 있음: 라벨링 결과를 덮어쓰지 않도록 중단")
sample.to_csv(OUT, index=False)
print(f"{len(sample)}건 저장: {OUT}")
print(scores.to_string())
