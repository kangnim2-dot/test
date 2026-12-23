# 문제 2 — 골드 회원 금액이 화면마다 다르다: 원인 분석

## 결론
회원가 계산이 화면마다 따로 적혀 있다. 장바구니만 10원 단위 반올림을 해서 상세(3,910원)와 다른 3,920원이 나온다. 장바구니 · 주문 · 배너는 할인율 설정도 읽지 않는다.

## 되풀이할 명령
`.venv/bin/python harness/measure.py 2 --label diag` (골드 · 호두 깜빠뉴 2개)

- 상세 3,910원 / 장바구니 3,920원 · 7,840원 / 주문 7,820원 — 두 번 실행해 화면 값이 같았다.
- 15% 덮어쓰기: 설정 반영 화면 2/5, 설정 참조 2곳, 하드코딩 3곳.
- 이 명령은 종료 코드로 통과/실패를 가르지 않고, 출력 값으로 판단한다.

## 원인과 계산
정가 4,350원(`catalog/seeding.py:35`), 골드 할인율 10(`bakery/settings.py:69`).

상세 (`catalog/shop_views.py:17-19`)
1. rate = MEMBER_DISCOUNT_RATES["gold"] = 10
2. discounted = 4350 × (100 − 10) // 100 = 3915
3. member_price = 3915 − (3915 % 10 = 5) = **3910**

장바구니 (`catalog/shop_views.py:70`)
1. product.price * 0.9 = 4350 × 0.9 = 3915.0
2. Decimal(3915.0).quantize(Decimal("1E1"), rounding=ROUND_HALF_UP) → 10원 자리에서 반올림 = 3.92E+3
3. int(...) = **3920**, 2개 = 7,840원

주문 (`catalog/shop_views.py:92`)
- int(4350 × 0.9) // 10 * 10 = 3915 // 10 * 10 = 3910, 2개 = 7,820원 (장바구니 합계와 20원 차이)

목록 (`catalog/templatetags/member.py:16-18`): 상세와 같은 식 → 3,910원.

반올림과 버림이 갈리는 것은 할인한 값의 일의 자리가 5 이상일 때다(3,915). 예: 2,691원은 둘 다 2,690원.

## 가설과 판정
| 순위 | 가설 | 예측 | 판정 |
|---|---|---|---|
| 1 | 장바구니가 반올림하는 별도 식을 쓴다 | 위 식이 3,920을 낸다 | 채택: 코드 계산과 측정이 일치 |
| 2 | 0.9의 부동소수점 오차 | 4350 × 0.9가 3915에서 어긋난다 | 기각: 3915.0이고, 같은 곱을 쓰는 주문은 3,910 |
| 3 | 표시 필터 `won`의 반올림 | 같은 값도 화면마다 다르게 보인다 | 기각: `bakery_format.py:12`는 정수에 쉼표만 찍고 모든 화면이 함께 쓴다 |
| 4 | 장바구니 세션에 옛 단가가 남는다 | 세션에 가격이 저장돼 있다 | 기각: slug → 수량만 저장(`shop_views.py:47-49`), 가격은 DB에서 다시 읽음(`:62`) |
| 5 | 화면마다 다른 할인율 설정값을 읽는다 | 지금 설정의 할인율이 서로 다르다 | 기각: 지금은 모두 10%. 다만 장바구니 · 주문 · 배너는 설정을 아예 안 읽어 15%에서 갈린다(G1) |

## 고칠 방법 두 가지
| | A. 계산 모듈 `catalog/pricing.py` (추천) | B. `templatetags/member.py`의 함수를 뷰에서도 호출 |
|---|---|---|
| 내용 | 할인율 읽기 · 회원가 함수를 두고 필터 · 뷰가 호출, 배너 할인율은 context processor가 넘김 | member.py에 할인율 함수와 태그를 더해 뷰와 배너가 사용 |
| 파일 | 5 | 3 (member.py · shop_views.py · header_extra.html) |
| 장점 | 계산이 화면 코드 밖 한 곳에 있다 | 새 파일 · context processor 변경 없음 |
| 단점 | 공용 context processor를 건드린다 | 뷰가 템플릿 태그 모듈에 의존한다 |

추천 A: 설정 참조 1곳(G2), 버림 규칙 1곳(제약 2), 다섯 화면이 설정을 따름(G1).

주의: 지금 뷰 · 필터의 식은 할인율 0(일반)이어도 10원 미만을 버린다. 장바구니 · 주문까지 그대로 합치면 끝자리가 있는 정가가 일반 등급에서 깎여 P1이 깨진다. 회원가 함수는 할인율 0이면 정가를 그대로 돌려줘야 한다.

장바구니 70줄만 버림으로 바꾸는 방법은 C1만 해결하고 G1 · G2가 남아 택하지 않는다.

## 수정 파일
`catalog/pricing.py`(새) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`

## 건드리지 않을 파일
`bakery/settings.py`(제약 3) · `catalog/models.py` · `views.py` · `urls.py` · `templatetags/bakery_format.py` · `templates/base.html` · `templates/catalog/` 전부 · `reservations/` · `templates/reservations/` · seed · `bakery/diagnostics.py` · `harness/*.py` · `docs/`

## 함께 영향받는 화면
상품 목록(골드 회원가 칸), 상품 상세, 장바구니, 주문하기 · 주문 완료, 머리글이 있는 모든 화면(홈 · 픽업 예약 · 예약 완료 포함).
이미 저장된 주문은 저장 값을 보여 주므로 바뀌지 않는다(`order_complete.html:12-19`).

## 영향을 받는 기능
- P1 일반 등급 정가 · P2 골드 회원가 · P3 줄 금액과 합계 · P4 배너 할인율
- C1 · G1 · G2
- 새 기능: 머리글의 회원 등급 선택, 메뉴의 장바구니 수, 회원 등급 이름 표시
- 문제 1의 골드 회원가 칸(F-PRICING-008), 상세 화면을 실행하는 문제 1 테스트

## 할인율을 15%로 바꿀 때 고칠 곳 (지금 코드): 4곳
| # | 곳 | 내용 | 안 고치면 |
|---|---|---|---|
| 1 | `bakery/settings.py:69` | 설정값(운영팀이 바꿈) | 목록 · 상세가 10% 유지 |
| 2 | `catalog/shop_views.py:70` | 장바구니 `0.9` | 장바구니 3,920원 |
| 3 | `catalog/shop_views.py:92` | 주문 `0.9` | 주문 3,910원 |
| 4 | `templates/partials/header_extra.html:11` | 배너 「10%」 | 배너 10% |

설정을 빼면 코드 3곳이다. 주석 `shop_views.py:69` · `:92`의 「10%」는 동작에는 영향이 없다. 수정 뒤에는 1번 한 곳이어야 한다.

## 추측 · 확인하지 않은 것
- 추측: 운영팀이 설정을 15%로 바꾸면 `catalog/tests/test_1_features.py:195`(3,910원 기대, `override_settings` 없음)가 실패할 것이다. 실행해 보지 않았다.
- 수정안은 아직 적용 · 검증하지 않았다.
