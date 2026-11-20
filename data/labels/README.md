# 리뷰 불만 유형 정답 데이터

리뷰 본문만 보고 직접 검수해 확정한 정답 라벨입니다. 리뷰 점수는 라벨링 때 보지 않도록 뺐고, `review_id`로 원본에 다시 붙일 수 있습니다.

| 파일 | 건수 | 내용 |
|---|---|---|
| `gold.csv` | 200 | 분류 지시문을 다듬을 때 쓴 표본. "만족 + 가벼운 아쉬움 → 불만 없음" 기준 반영 |
| `gold_v1.csv` | 200 | 위 기준을 바꾸기 전 버전 |
| `holdout_gold.csv` | 50 | 지시문 v1을 만들 때 보지 않은 리뷰 |
| `holdout2_gold.csv` | 30 | 지시문 v2를 만들 때 보지 않은 리뷰 |
| `llm_*.csv` | | 같은 리뷰에 대한 Gemini 분류 결과 |
| `disagreements*.csv` | | 정답과 Gemini 결과가 다른 리뷰 |

열: `title`·`message` 원문(포르투갈어), `translation_ko` Gemini 한국어 번역, `label` 확정 라벨, `draft_label` 검수 전 초벌 라벨, `note` 판단 메모.

유형: `not_delivered` 미배송·누락 · `wrong_item` 오배송·설명과 다름 · `damaged` 파손·불량 · `late` 배송 지연 · `quality` 품질 · `service` 판매자 응대 · `other` 기타 · `none` 불만 없음

원본 리뷰: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
