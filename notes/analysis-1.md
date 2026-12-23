# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 근거는 `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「문제 기록」 · 코드 · 디버그 바의 「쿼리 패턴별로 보기」(`?sql=1`)다.

## 1. 요청에서 화면까지 따라가기

1. 주소: `bakery/urls.py:4` → `catalog/urls.py:9` (`/products/` → `views.product_list`)
2. 뷰: `catalog/views.py:29-34` 는 판매 중 상품을 종류 순서 · 이름으로 조회한다. 관련 데이터(종류 · 재료 · 재고 · 리뷰)는 미리 읽지 않는다. `catalog/views.py:37` 은 종류 필터를 만든다.
3. 템플릿: `templates/catalog/product_list.html:17` 의 반복문이 상품마다 아래 값을 읽는다.
4. 모델: 읽을 때마다 `catalog/models.py` 의 프로퍼티가 DB에 다시 묻는다.

## 2. 원인 — 상품 1개마다 쿼리 5번 (N+1 쿼리)

| 템플릿 | 읽는 값 | 쿼리를 내는 곳 | 상품당 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | 외래 키 지연 조회 (`views.py:29` 에 `select_related` 없음) | 1 |
| `product_list.html:23` | `product.ingredient_names` | `models.py:54` | 1 |
| `product_list.html:24` | `product.stock_total` | `models.py:62` | 1 |
| `product_list.html:27` | `product.rating_summary` 를 **두 번** (class 판단 + 글자) | `models.py:68` (프로퍼티라 결과를 기억하지 않는다) | 2 |

고정 쿼리: 상품 조회 1 + 종류 필터 1 = 2. 종류를 고르면 종류 확인(`views.py:33`) 1이 더해진다.

### 계산과 측정의 대조

| 화면 | 계산 | 잰 값 |
|---|---|---|
| 케이크 (20개) | 5×20 + 3 = 103 | 103 |
| 식빵·하드빵 (120개) | 5×120 + 3 = 603 | 603 |
| 전체 (600개) | 5×600 + 2 = 3,002 | 3,002 |

패턴별 개수도 맞는다. 전체 목록: 리뷰 1,200 · 종류 600 · 재료 600 · 재고 600 · 상품 1 · 종류 필터 1 (6가지). 케이크: 40 · 20 · 20 · 20 · 1 · 1 · 1 (7가지).

측정은 세션 없는 테스트 클라이언트다. 골드를 고른 브라우저에서는 세션 조회 쿼리가 더해질 수 있다(추측).

## 3. 고칠 방법 두 가지

### 방법 A (추천) — 관련 데이터를 한꺼번에 미리 읽는다

- `catalog/models.py`: 목록용 조회를 만든다(`select_related("category")` + 재료 · 영업 매장 재고 · 숨기지 않은 리뷰를 `prefetch_related`). 세 프로퍼티는 미리 읽은 값이 있으면 그것으로 계산하고, 없으면 지금처럼 조회한다.
- `catalog/views.py`: 목록이 그 조회를 쓴다.
- 템플릿은 그대로다.
- 바꾸는 파일: **2개**
- 쿼리 수(예상, 미검증): 전체 5개, 종류 선택 6개. 상품 수와 무관하다.

### 방법 B — DB가 합계를 내게 한다 (`annotate` + `Subquery`)

- `views.py` 에서 재고 합 · 별점 합 · 리뷰 수를 붙여 조회하고, 템플릿이 그 값을 읽는다. 별점 반올림(R5)은 Python에 남겨야 해서 `models.py` 도 바뀐다.
- 바꾸는 파일: **3개** (`views.py` · `models.py` · `product_list.html`)
- 프로퍼티가 붙인 값을 읽게 하면 2개로 줄일 수 있지만, 조인을 잘못하면 재고가 리뷰 수만큼 부풀려지고(R4), 재료는 여전히 미리 읽기가 필요하다.

| | A 미리 읽기 | B DB 집계 |
|---|---|---|
| 바꾸는 파일 | 2 | 3 |
| 쿼리 수(예상) | 5~6 | 3~5 |
| 메모리 | 리뷰 행을 모두 읽는다 | 적게 쓴다 |
| 값이 달라질 위험 | 낮다(계산식 그대로) | 합계 부풀림 · 반올림 위치 |

**추천: A.** 계산식을 그대로 두어 화면 값이 유지되고, 바꾸는 파일이 적다.

### 방법 A를 구현할 때 지킬 것

- 재료 정렬(R3): 미리 읽는 조회에 `order_by("name")` 이 있어야 한다. 빠지면 넣은 순서로 보인다.
- 검증 도구의 뮤테이션(`harness/problems/p1_product_list.py`)이 `catalog/models.py` 의 `store__is_open=True` · `ROUND_HALF_UP` · `if len(names) <= 3:` 를 찾는다. 이 글자는 `models.py` 에 남기고, 규칙(필터 · 정렬)은 한 곳에만 정의해 목록과 프로퍼티가 함께 쓴다.
- 화면 결과나 값을 요청 사이에 저장하지 않는다(제약 2, R7).

## 4. 한계

쿼리 수는 고정되지만, 600줄을 그리는 시간은 상품 수에 따라 늘어난다. 페이지 나누기는 제약 1이 막는다. 완료 조건 「시간이 함께 늘지 않는다」는 쿼리 수(G1)로 판정하는 것으로 해석했다. 고친 뒤 시간은 재서 확인해야 한다.

## 5. 영향 범위

| 바꿀 코드 | 영향받는 기능 | 쓰는 곳 |
|---|---|---|
| `views.py:product_list` | 판매 중만(R1), 정렬(R2), 상품명 링크(R6), 종류 선택과 없는 종류 404, 상품 수 표시, 빈 목록 문구, 종류 · 정가 칸, 골드 회원가 칸 | `catalog/urls.py:9`, `product_list.html:5,17-31` |
| `Product.ingredient_names` | 목록 주요 재료(R3) | `product_list.html:23` |
| `Product.stock_total` | 목록 재고 · 품절(R4), 변경 즉시 반영(R7) | `product_list.html:24-25` |
| `Product.rating_summary` | 목록 별점(R5 · R7), 「리뷰 없음」 회색 표시, **상품 상세의 리뷰 제목 별점** | `product_list.html:27`, `product_detail.html:21` |

- 상세의 재료 · 재고 · 리뷰 목록은 `shop_views.py:24-26` 이 따로 조회하므로 바뀌지 않는다.
- 홈의 종류별 상품 수는 `category_nav()` 를 함께 쓰지만, 이 함수는 바꾸지 않는다.

## 6. 건드리지 않을 파일

`catalog/shop_views.py` · `catalog/templatetags/` · `templates/` · `catalog/context_processors.py` · `reservations/` · `harness/` · `docs/` · `catalog/seeding.py` · `bakery/diagnostics.py`

회원가 계산이 화면마다 따로 있는 것은 요청 2의 범위라 이번에 손대지 않는다.

## 7. 지킬 기능 후보 (`notes/keep-1.md` 에 아직 없는 것)

`keep-1.md` 에는 「품절」 한 줄(예시)만 있다.

- R1 · R2 · R3 · R5 · R6 · R7
- 종류를 고르면 그 종류만 보인다
- 제목의 상품 수가 줄 수와 같다
- 상품 상세의 리뷰 별점이 목록과 같다
- 골드 회원이면 회원가 칸이 지금처럼 보인다
