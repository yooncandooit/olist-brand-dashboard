# /// script
# dependencies = ["pandas>=2"]
# ///
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ORDER = ["not_delivered", "wrong_item", "damaged", "late", "quality", "service", "other", "none"]
NAME = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "sample"

gold = pd.read_csv(ROOT / f"data/labels/{'gold' if NAME == 'sample' else NAME + '_gold'}.csv", dtype=str, keep_default_na=False)
pred = pd.read_csv(ROOT / f"data/labels/llm_{NAME}.csv", dtype=str, keep_default_na=False)
df = gold.merge(pred, on="review_id", validate="one_to_one")
assert len(df) == len(gold), "정답과 예측의 리뷰가 다름"

acc = (df["label"] == df["llm_label"]).mean()
print(f"전체 정확도: {acc:.1%} ({(df['label'] == df['llm_label']).sum()}/{len(df)})")

rows = []
for c in ORDER:
    tp = ((df["label"] == c) & (df["llm_label"] == c)).sum()
    support = (df["label"] == c).sum()
    predicted = (df["llm_label"] == c).sum()
    rows.append({
        "유형": c, "정답 수": support,
        "재현율": tp / support if support else float("nan"),
        "정밀도": tp / predicted if predicted else float("nan"),
    })
print(pd.DataFrame(rows).to_string(index=False, float_format="{:.0%}".format))

print("\n혼동표 (행=정답, 열=LLM)")
print(pd.crosstab(df["label"], df["llm_label"]).reindex(index=ORDER, columns=ORDER, fill_value=0).to_string())

wrong = df[df["label"] != df["llm_label"]]
out = f"data/labels/disagreements{'' if NAME == 'sample' else '_' + NAME}.csv"
wrong[["review_id", "label", "llm_label", "translation_ko"]].to_csv(ROOT / out, index=False)
print(f"\n불일치 {len(wrong)}건 → {out}")
