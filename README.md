# 브랜드 판매·리뷰 데이터 대시보드와 업무 자동화

Olist 공개 이커머스 데이터(주문 약 10만 건)로 데이터 정리 → LLM 리뷰 불만 유형 분류 → Metabase 대시보드 → n8n 자동 알림까지 구현합니다.

## 실행

```bash
cp .env.example .env          # 비밀번호 수정
kaggle datasets download -d olistbr/brazilian-ecommerce -p data/raw --unzip
docker compose up -d
```

| 서비스 | 주소 |
|---|---|
| Metabase | http://localhost:3000 |
| n8n | http://localhost:5678 |
| PostgreSQL | localhost:5432 / DB `olist` |

## 구조

```
data/raw/      원본 CSV (커밋하지 않음)
docs/          판단 기록
```

## 데이터

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0
