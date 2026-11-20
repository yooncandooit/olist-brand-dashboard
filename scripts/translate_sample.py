# /// script
# dependencies = ["google-genai>=1.0", "pandas>=2", "python-dotenv>=1.0", "pydantic>=2"]
# ///
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / f"data/labels/{sys.argv[sys.argv.index('--set') + 1] if '--set' in sys.argv else 'sample'}.csv"
MODEL = os.getenv("TRANSLATE_MODEL", "gemini-3.5-flash")
BATCH = 25

PROMPT = """다음은 브라질 쇼핑몰의 포르투갈어 상품 리뷰입니다.
각 리뷰를 자연스러운 한국어로 번역하세요.
- 번역만 하고 요약·해석·분류를 덧붙이지 마세요.
- 오타·속어·줄임말은 뜻이 살도록 옮기고, 뜻을 알 수 없으면 원문 단어를 그대로 두세요.
- title이 있으면 "[제목] 본문" 형식으로 함께 번역하세요.
"""


class Item(BaseModel):
    review_id: str
    ko: str


def main():
    load_dotenv(ROOT / ".env")
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    df = pd.read_csv(FILE, dtype=str, keep_default_na=False)
    # 번역은 라벨링 전에만 채운다 (라벨링 결과를 건드리지 않도록)
    assert (df["label"] == "").all(), "이미 라벨이 있는 파일은 번역하지 않음"

    translated = {}
    for start in range(0, len(df), BATCH):
        chunk = df.iloc[start:start + BATCH][["review_id", "title", "message"]].to_dict("records")
        resp = client.models.generate_content(
            model=MODEL,
            contents=PROMPT + "\n" + pd.DataFrame(chunk).to_json(orient="records", force_ascii=False),
            config={"response_mime_type": "application/json", "response_schema": list[Item], "temperature": 0},
        )
        items = resp.parsed or []
        translated.update({i.review_id: i.ko for i in items})
        print(f"{start + len(chunk)}/{len(df)}")

    missing = set(df["review_id"]) - set(translated)
    assert not missing, f"번역 누락 {len(missing)}건: {sorted(missing)[:5]}"
    df.insert(df.columns.get_loc("message") + 1, "translation_ko", df["review_id"].map(translated))
    df.to_csv(FILE, index=False)
    print(f"{len(translated)}건 번역 저장: {FILE} (모델 {MODEL})")


if __name__ == "__main__":
    main()
