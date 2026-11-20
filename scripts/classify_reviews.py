# /// script
# dependencies = ["google-genai>=1.0", "pandas>=2", "python-dotenv>=1.0", "pydantic>=2", "duckdb>=1.1", "pyarrow>=15"]
# ///
import argparse
import os
import time
from concurrent.futures import ThreadPoolExecutor
from enum import Enum
from pathlib import Path

import duckdb
import pandas as pd
from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[1]
MODEL = os.getenv("CLASSIFY_MODEL", "gemini-3.5-flash")
THINKING_BUDGET = int(os.getenv("THINKING_BUDGET", "0"))

PROMPT = """브라질 쇼핑몰의 포르투갈어 상품 리뷰를 읽고, 각 리뷰의 주된 불만 유형을 하나만 고르세요.
리뷰 본문(title, message)만 보고 판단하세요.

유형:
- not_delivered: 리뷰를 쓸 때까지 상품 전체 또는 일부를 받지 못했고 그것이 불만임. 추적상 배송 완료인데 못 받은 경우 포함. 아직 기한 안이거나 "받고 나서 평가하겠다"처럼 불만이 없으면 none.
- wrong_item: 받은 상품이 주문·설명과 다름 (다른 상품·색·사이즈·전압, 정품 아님, 용량·표기 다름).
- damaged: 받았을 때 깨졌거나 처음부터 작동하지 않음 (파손, 고장, 부품 빠짐, 봉제 풀림).
- late: 받기는 했지만 늦게 받았거나 너무 오래 걸렸다는 불만.
- quality: 맞는 상품을 받았지만 품질·재질·효과가 기대 이하, 사진보다 못함, 쓰다가 망가짐.
- service: 판매자·플랫폼·배송업체의 응대나 처리 불만 (연락 안 됨, 환불·교환 지연, 주문 자동 취소, 재고 없음 통보, 상담 안내와 다름, 배송원이 방문하지 않고 부재 처리).
- other: 위에 없는 불만 (포장, 가격, 배송비, 직접 수령해야 함, 설명서, 설치, 추적 정보, 사이트 문제).
- none: 칭찬이거나 중립, 불만 없음. 전체적으로 만족을 표현하고 불만이 가벼운 아쉬움뿐이면 none
  (예: "좀 걸렸지만 잘 도착해서 만족", "좋은데 설명서가 아쉬움", "추적 업데이트는 늦었지만 기한 내 도착").
  단, 만족을 표현해도 미배송·오배송·파손이 있으면 해당 유형을 고르세요.

여러 불만이 섞이면 이 순서로 앞선 것을 고르세요:
not_delivered > wrong_item > damaged > late > quality > service > other
"""


class Label(str, Enum):
    not_delivered = "not_delivered"
    wrong_item = "wrong_item"
    damaged = "damaged"
    late = "late"
    quality = "quality"
    service = "service"
    other = "other"
    none = "none"


class Item(BaseModel):
    i: int
    label: Label


TOKENS = {"input": 0, "output": 0}


def classify_chunk(client, chunk):
    # 32자 review_id 대신 묶음 안 번호를 보내 입력·출력 토큰을 줄인다
    payload = pd.DataFrame(chunk)[["title", "message"]].rename_axis("i").reset_index().to_json(orient="records", force_ascii=False)
    for attempt in range(4):
        try:
            resp = client.models.generate_content(
                model=MODEL,
                contents=PROMPT + "\n리뷰 목록(JSON):\n" + payload,
                config={
                    "response_mime_type": "application/json", "response_schema": list[Item], "temperature": 0,
                    # 생각 토큰이 출력의 대부분이라 끈다 (홀드아웃에서 정확도 유지 확인 후 결정)
                    "thinking_config": {"thinking_budget": THINKING_BUDGET},
                },
            )
            usage = resp.usage_metadata
            TOKENS["input"] += usage.prompt_token_count or 0
            TOKENS["output"] += (usage.candidates_token_count or 0) + (getattr(usage, "thoughts_token_count", 0) or 0)
            return {chunk[it.i]["review_id"]: it.label.value for it in (resp.parsed or []) if 0 <= it.i < len(chunk)}
        except Exception as e:  # 일시적 오류만 재시도, 끝내 실패하면 그 묶음은 누락으로 남겨 다음 실행에서 다시 시도
            print(f"  재시도 {attempt + 1}: {type(e).__name__}: {str(e)[:80]}")
            time.sleep(2 ** attempt * 5)
    return {}


def classify(client, rows, batch, workers=1, on_progress=None):
    out = {}
    chunks = [rows[s:s + batch] for s in range(0, len(rows), batch)]
    with ThreadPoolExecutor(workers) as pool:
        for n, labels in enumerate(pool.map(lambda c: classify_chunk(client, c), chunks), 1):
            out.update(labels)
            if n % 20 == 0 or n == len(chunks):
                print(f"{n}/{len(chunks)} 묶음, 토큰 입력 {TOKENS['input']:,} 출력 {TOKENS['output']:,}", flush=True)
                if on_progress:
                    on_progress(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="본문 있는 전체 리뷰 분류 (기본: 정답 표본 200건)")
    ap.add_argument("--set", default="sample", help="정답 표본 이름: sample | holdout | holdout2")
    ap.add_argument("--batch", type=int, default=50)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    load_dotenv(ROOT / ".env")
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    if args.all:
        con = duckdb.connect(str(ROOT / "olist.duckdb"), read_only=True)
        rows = con.sql("""
            select distinct review_id, coalesce(review_comment_title, '') as title, review_comment_message as message
            from reviews where review_comment_message is not null
        """).df().to_dict("records")
        out_path = ROOT / "data/review_labels.parquet"
    else:
        gold = ROOT / f"data/labels/{'gold' if args.set == 'sample' else args.set + '_gold'}.csv"
        rows = pd.read_csv(gold, dtype=str, keep_default_na=False).to_dict("records")
        out_path = ROOT / f"data/labels/llm_{args.set}.csv"

    done = {}
    if args.all and out_path.exists():
        # 이어서 하기: 이미 분류된 리뷰는 건너뛴다
        prev = pd.read_parquet(out_path).dropna(subset=["llm_label"])
        done = dict(zip(prev["review_id"], prev["llm_label"]))
        print(f"이전 결과 {len(done):,}건 재사용")

    def save(labels):
        result = pd.DataFrame({"review_id": [r["review_id"] for r in rows]})
        result["llm_label"] = result["review_id"].map({**done, **labels})
        result["model"] = MODEL
        (result.to_parquet if out_path.suffix == ".parquet" else result.to_csv)(out_path, index=False)
        return result

    todo = [r for r in rows if r["review_id"] not in done]
    labels = classify(client, todo, args.batch, args.workers, on_progress=save if args.all else None)
    result = save(labels)
    missing = result["llm_label"].isna().sum()
    print(f"{len(result) - missing}/{len(result)}건 분류, 누락 {missing}건 → {out_path}")
    print(f"이번 실행 토큰: 입력 {TOKENS['input']:,} / 출력(생각 포함) {TOKENS['output']:,}")


if __name__ == "__main__":
    main()
