# 브랜드 판매·리뷰 데이터 대시보드와 업무 자동화

Olist 공개 이커머스 데이터(주문 약 10만 건)로 데이터 정리 → LLM 리뷰 불만 유형 분류 → Metabase 대시보드 → n8n 자동 알림까지 구현합니다.

## 실행

```bash
cp .env.example .env          # 비밀번호 수정
kaggle datasets download -d olistbr/brazilian-ecommerce -p data/raw --unzip
docker compose up -d
uv run build.py --load        # 정리 테이블 생성·검증 후 PostgreSQL 적재
```

| 서비스 | 주소 |
|---|---|
| Metabase | http://localhost:3000 |
| n8n | http://localhost:5678 |
| PostgreSQL | localhost:5433 / DB `olist` (컨테이너 안에서는 `postgres:5432`) |

## 구조

```
data/raw/              원본 CSV (커밋하지 않음)
data/brand_lines.csv   카테고리 73개 → 브랜드 라인 6개 기준표
sql/01_clean.sql       주문·주문상품·리뷰 정리 테이블
build.py               SQL 실행, 검증, PostgreSQL 적재
```

## 데이터

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0
