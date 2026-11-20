# 브랜드 판매·리뷰 데이터 대시보드와 업무 자동화

Olist 공개 이커머스 데이터(주문 약 10만 건)로 데이터 정리 → LLM 리뷰 불만 유형 분류 → Metabase 대시보드 → n8n 자동 알림까지 구현합니다.

## 실행

```bash
cp .env.example .env          # 비밀번호, GEMINI_API_KEY 입력
kaggle datasets download -d olistbr/brazilian-ecommerce -p data/raw --unzip
docker compose up -d
uv run build.py               # 정리 테이블 생성·검증
uv run scripts/classify_reviews.py --all   # 리뷰 4만 건 불만 유형 분류 (중단 후 다시 실행하면 이어서 진행)
uv run build.py --load        # 분류 결과 포함해 PostgreSQL 적재
```

| 서비스 | 주소 |
|---|---|
| Metabase | http://localhost:3000 |
| n8n | http://localhost:5678 |
| PostgreSQL | localhost:5433 / DB `olist` (컨테이너 안에서는 `postgres:5432`) |

## 구조

```
data/raw/                      원본 CSV (커밋하지 않음)
data/brand_lines.csv           카테고리 73개 → 브랜드 라인 6개 기준표
sql/01_clean.sql               주문·주문상품·리뷰 정리 테이블
sql/02_sim_clock.sql           데모용 "오늘" 날짜
sql/metrics/                   Metabase 카드 SQL
sql/n8n/                       n8n 알림 SQL
n8n/                           n8n 워크플로 (가져오기용 JSON)
scripts/sample_for_labeling.py 점수별 층화 표본 추출 (--set sample|holdout|holdout2)
scripts/translate_sample.py    라벨링용 한국어 번역
scripts/classify_reviews.py    Gemini 불만 유형 분류 (--set 표본 / --all 전체)
scripts/evaluate_labels.py     정답 표본 대비 정확도·혼동표
build.py                       SQL 실행, 검증, PostgreSQL 적재
```

## 리뷰 불만 유형 분류

| 평가 데이터 | 정확도 |
|---|---|
| 처음 보는 리뷰 50건 (지시문 v1) | 84.0% |
| 처음 보는 리뷰 30건 (지시문 v2, "만족 + 가벼운 아쉬움 → 불만 없음") | 90.0% |
| 같은 30건, 생각 토큰 끔 (최종 설정) | 90.0%, 93.3% (2회) |

본문 있는 리뷰 40,554건 분류, 누락 0건. 입력 155만 / 출력 59만 토큰.

## n8n 워크플로

| 워크플로 | 내용 |
|---|---|
| 매일 주문 알림 | 어제 주문 중 지연 위험 상위 20건 + 예정일이 지났는데 미배송인 주문 20건을 Gmail로 발송 |
| 매주 브랜드 라인 요약 | 최근 7일 vs 그 전 7일, 지연률·평균 점수·불만 비율이 나빠진 라인만 발송 |

지연 위험 점수 = 판매자 과거 지연률 + 고객 지역 과거 지연률. 2018-01 이전으로 계산해 2018-01~07 주문에 적용하면 점수 상위 5% 주문의 실제 지연 비율 19.7% (전체 9.2%).

공개 데이터라 `sim_clock` 테이블로 "오늘"을 흉내 내고, 매일 알림이 끝나면 하루씩 넘깁니다.

설정: n8n에서 `n8n/*.json`을 가져온 뒤 자격 증명 두 개를 연결합니다.
- `Olist PostgreSQL`: Host `postgres`, Port `5432`, DB `olist`
- `Gmail SMTP`: Host `smtp.gmail.com`, Port `465`, SSL, Gmail 주소와 앱 비밀번호

## 데이터

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0
