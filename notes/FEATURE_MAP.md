# 기능 · 코드 · 테스트 매핑

바뀐 파일이 어느 기능에 닿는지 찾아 그 기능의 테스트만 먼저 돌리는 표다. 선별 · 유지 규칙은 `CLAUDE.md` 「공통 규칙」, ID 형식은 「ID 규칙」에 있다. 어긋난 곳은 `catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`가 잡는다.

- **코드**: 그 기능의 테스트가 실제로 실행하는 곳이다. 「공용」이 붙은 파일(아래 「공용 코드」)이 바뀌면 테스트를 전부 돌린다.
- **테스트**: `테스트 ID → 테스트 이름`. 여러 개면 `<br>`로 나눈다. 테스트를 만들기 전인 기능은 비워 둔다.
- 표는 `## 문제 N` 제목 아래에 둔다. ID 검사가 이 제목으로 어느 문제의 테스트인지 정한다.

## 공용 코드

모든 화면이 실행하거나 여러 요청의 화면이 함께 쓰는 코드다.

| 파일 | 왜 공용인가 |
|---|---|
| `bakery/settings.py` | 앱 전체 설정 |
| `bakery/urls.py` · `catalog/urls.py` · `reservations/urls.py` | 주소 연결. `base.html`의 메뉴가 세 곳의 주소를 쓴다 |
| `bakery/diagnostics.py` | 모든 요청이 거치는 미들웨어 |
| `catalog/context_processors.py` | 모든 화면에 회원 등급 · 할인율 · 장바구니 수를 넘긴다 |
| `catalog/pricing.py` | 회원가 · 할인율 계산. 모든 화면의 context processor와 목록 · 상세 · 장바구니 · 주문이 함께 쓴다 |
| `catalog/models.py` | 홈 · 상품 · 장바구니 · 주문 · 예약 화면이 함께 쓰는 모델 |
| `templates/base.html` · `templates/partials/header_extra.html` · `templates/partials/nav_extra.html` | 모든 화면의 틀 · 머리글 · 메뉴 |

## 문제 1

라벨: `catalog.tests.test_1_features.FeatureTest.<테스트 이름>` (G1만 `catalog.tests.test_1_problem.ProblemTest.<테스트 이름>`)

문제 1의 테스트 파일은 베이스라인 그대로 두어 주석에 ID가 없다. ID는 이 표에만 있다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product.list_queryset`(공용) · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-001-FUNC-001 → `test_r1_only_active_products` | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-002-FUNC-001 → `test_r2_category_order_then_name` | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names`(공용) · `catalog/models.py:Product.list_queryset`(공용) · `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-003-FUNC-001 → `test_r3_three_ingredients_all_shown`<br>T-CATALOG-003-FUNC-002 → `test_r3_four_ingredients_shortened`<br>T-CATALOG-003-FUNC-003 → `test_r3_sorted_before_cut` | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total`(공용) · `catalog/models.py:Product.list_queryset`(공용) · `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-004-FUNC-001 → `test_r4_zero_or_one`<br>T-CATALOG-004-FUNC-002 → `test_r4_open_stores_only` | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary`(공용) · `catalog/models.py:Product.list_queryset`(공용) · `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-005-FUNC-001 → `test_r5_half_up_boundary`<br>T-CATALOG-005-FUNC-002 → `test_r5_none_or_one` | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html` · `catalog/urls.py`(공용) · `catalog/views.py:product_list` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-006-FUNC-001 → `test_r6_name_links_to_detail` | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product.stock_total`(공용) · `catalog/models.py:Product.rating_summary`(공용) · `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-007-FUNC-001 → `test_r7_changes_show_on_next_request` | R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` · `catalog/models.py:Product.rating_summary`(공용) · `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-008-FUNC-001 → `test_r8_detail_rating_matches_list` | R8 |
| F-CATALOG-009 | 종류를 고르면 그 종류의 판매 중 상품만 보이고, 없는 종류는 404다 | `catalog/views.py:product_list` · `catalog/views.py:category_nav` · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-009-FUNC-001 → `test_r9_category_filter` | R9 |
| F-CATALOG-010 | 제목에 보이는 상품 수를 알려 주고, 상품이 없으면 안내 문구가 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-010-FUNC-001 → `test_r10_count_and_empty_message` | R10 |
| F-PRICING-008 | 종류 · 정가 칸이 보이고, 골드 회원에게는 회원가 칸이 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/templatetags/member.py:member_price` · `catalog/pricing.py:member_price`(공용) · `catalog/templatetags/bakery_format.py:won` · `catalog/shop_views.py:set_tier` · `catalog/context_processors.py:member`(공용) · `templates/partials/header_extra.html`(공용) | T-PRICING-008-FUNC-001 → `test_r11_category_price_member_price` | R11 |
| F-CATALOG-011 | 「리뷰 없음」은 흐리게 보인다 | `templates/catalog/product_list.html` · `catalog/models.py:Product.rating_summary`(공용) · `catalog/views.py:product_list` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-011-FUNC-001 → `test_r12_no_review_is_muted` | R12 |
| F-CATALOG-012 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/models.py:Product.list_queryset`(공용) · `catalog/views.py:product_list` · `catalog/views.py:category_nav` · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-012-REG-001 → `test_g1_query_count_does_not_grow` | G1 |

## 문제 2

라벨: `catalog.tests.test_2_features.FeatureTest.<테스트 이름>` (C1 · G1 · G2는 `catalog.tests.test_2_problem.ProblemTest.<테스트 이름>`)

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/pricing.py:member_price`(공용) · `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` · `catalog/shop_views.py:cart_view` · `templates/catalog/cart.html` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `templates/catalog/order_complete.html` · `catalog/templatetags/bakery_format.py:won` | T-PRICING-001-FUNC-001 → `test_p1_basic_sees_list_price` | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/pricing.py:member_price`(공용) · `catalog/templatetags/member.py:member_price` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` · `catalog/shop_views.py:cart_view` · `templates/catalog/cart.html` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `templates/catalog/order_complete.html` · `catalog/shop_views.py:set_tier` · `catalog/templatetags/bakery_format.py:won` · `bakery/settings.py`(공용) · `catalog/context_processors.py:member`(공용) · `templates/partials/header_extra.html`(공용) | T-PRICING-002-FUNC-001 → `test_p2_gold_price`<br>T-PRICING-002-FUNC-002 → `test_p2_tier_choice_and_name` | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/pricing.py:member_price`(공용) · `catalog/shop_views.py:cart_add` · `catalog/shop_views.py:cart_view` · `templates/catalog/cart.html` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `templates/catalog/order_complete.html` · `catalog/templatetags/bakery_format.py:won` · `catalog/models.py:Order`(공용) · `catalog/models.py:OrderLine`(공용) · `catalog/context_processors.py:member`(공용) · `templates/partials/nav_extra.html`(공용) | T-PRICING-003-FUNC-001 → `test_p3_gold_order_lines`<br>T-PRICING-003-FUNC-002 → `test_p3_basic_cart_lines` | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `catalog/pricing.py:discount_rate`(공용) · `templates/partials/header_extra.html`(공용) · `catalog/context_processors.py:member`(공용) · `catalog/shop_views.py:set_tier` · `bakery/settings.py`(공용) · `templates/base.html`(공용) · `catalog/views.py:home` · `catalog/views.py:product_list` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_add` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `reservations/views.py:reservation_new` | T-PRICING-004-FUNC-001 → `test_p4_banner_rate` | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/pricing.py:member_price`(공용) · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` · `catalog/shop_views.py:cart_add` · `catalog/shop_views.py:cart_view` · `templates/catalog/cart.html` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `templates/catalog/order_complete.html` · `catalog/templatetags/bakery_format.py:won` | T-PRICING-005-REG-001 → `test_c1_cart_matches_detail` | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/pricing.py`(공용) · `catalog/context_processors.py:member`(공용) · `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` · `catalog/shop_views.py:cart_view` · `templates/catalog/cart.html` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `templates/catalog/order_complete.html` · `templates/partials/header_extra.html`(공용) · `catalog/templatetags/bakery_format.py:won` · `bakery/settings.py`(공용) | T-PRICING-006-REG-001 → `test_g1_screens_follow_rate_setting` | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/pricing.py`(공용) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py`(공용) · `templates/partials/header_extra.html`(공용) | T-PRICING-007-REG-001 → `test_g2_rate_read_in_one_place` | G2 |

## 문제 3

라벨: `reservations.tests.test_3_features.FeatureTest.<테스트 이름>` (C1 · C2는 `reservations.tests.test_3_problem.ProblemTest.<테스트 이름>`)

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` · `reservations/models.py:PickupSetting` · `reservations/status.py:daily_status` · `templates/reservations/done.html` · `templates/reservations/_status.html` | T-PICKUP-001-FUNC-001 → `test_ok_saves_one_reservation_and_one_notification` | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` · `reservations/status.py:daily_status` · `templates/reservations/new.html` · `templates/reservations/done.html` · `templates/reservations/_status.html` | T-PICKUP-002-FUNC-001 → `test_rp2_opening_hours_and_last_pickup` | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` · `reservations/status.py:daily_status` · `templates/reservations/new.html` · `templates/reservations/done.html` · `templates/reservations/_status.html` | T-PICKUP-003-FUNC-001 → `test_rp3_two_hours_from_now` | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` · `reservations/status.py:daily_status` · `templates/reservations/new.html` · `templates/reservations/done.html` · `templates/reservations/_status.html` | T-PICKUP-004-FUNC-001 → `test_rp4_within_seven_days` | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` · `reservations/status.py:daily_status` · `templates/reservations/new.html` · `templates/reservations/done.html` · `templates/reservations/_status.html` | T-PICKUP-005-FUNC-001 → `test_rp5_one_to_ten` | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` · `reservations/models.py:PickupSetting` · `reservations/status.py:daily_status` · `templates/reservations/new.html` · `templates/reservations/done.html` · `templates/reservations/_status.html` | T-PICKUP-006-FUNC-001 → `test_rp6_daily_limit_at_the_same_time` | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` · `reservations/status.py:daily_status` · `templates/reservations/new.html` · `templates/reservations/_status.html` | T-PICKUP-007-FUNC-001 → `test_prio_shows_only_the_first_message` | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` · `reservations/status.py:daily_status` · `templates/reservations/new.html` · `templates/reservations/done.html` · `templates/reservations/_status.html` | T-PICKUP-008-REG-001 → `test_c1_closed_weekday` | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` · `reservations/models.py:PickupSetting` · `reservations/status.py:daily_status` · `templates/reservations/new.html` · `templates/reservations/done.html` · `templates/reservations/_status.html` | T-PICKUP-009-REG-001 → `test_c2_daily_limit_across_times` | C2 |
