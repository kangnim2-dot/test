"""문제 2 회원가 — 지킬 기능(회귀 테스트). 기대값은 docs/rules-2.md로 계산한 값이다.

골드 등급의 장바구니 금액은 지금 알려진 버그라 여기서 확인하지 않는다(test_2_problem.py의 C1).
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


# 정답 데이터셋의 전제: 골드 할인율 10%. 운영 설정이 바뀌어도 기대값이 흔들리지 않게 고정한다.
@override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 10})
class FeatureTest(TestCase):
    def page(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, url)
        return response.content.decode("utf-8")

    def order(self, items):
        """[(slug, 수량), …]을 담아 주문하고 주문 완료 화면을 돌려준다."""
        self.client.post("/cart/clear/")
        for slug, quantity in items:
            self.client.post(f"/cart/add/{slug}/", {"quantity": quantity})
        return self.client.post("/order/", follow=True).content.decode("utf-8")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price(self):
        cake = make_category()
        rows = [
            (4350, "basic", 2, {
                "list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "cart_line": "8,700원",
                "cart_total": "8,700원", "order_unit": "4,350원", "order_total": "8,700원", "banner": "",
            }),
            (4350, "gold", 2, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            (2995, "basic", 3, {
                "list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "cart_line": "8,985원",
                "cart_total": "8,985원", "order_unit": "2,995원", "order_total": "8,985원", "banner": "",
            }),
        ]
        for price, tier, quantity, expected in rows:
            with self.subTest(price=price, tier=tier):
                # Given
                slug = make_product("상품", cake, price=price).slug
                # When
                seen = screen_prices(self.client, slug, quantity=quantity, tier=tier)
                # Then
                self.assertEqual({key: seen[key] for key in expected}, expected)

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price(self):
        cake = make_category()
        for price, expected in [(4350, "3,910원"), (5000, "4,500원")]:
            with self.subTest(price=price):
                # Given
                slug = make_product("상품", cake, price=price).slug
                # When
                seen = screen_prices(self.client, slug, tier="gold")
                # Then
                self.assertEqual([seen["list"], seen["detail"], seen["order_unit"]], [expected] * 3)

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-002
    def test_p2_tier_choice_and_name(self):
        # Given
        slug = make_product("상품", make_category(), price=4350).slug
        for tier, label, has_member_price in [("gold", "골드", True), ("basic", "일반", False)]:
            with self.subTest(tier=tier):
                # When
                set_tier(self.client, tier)
                detail = self.page(f"/products/{slug}/")
                cart = self.page("/cart/")
                # Then
                self.assertIn(f'<option value="{tier}" selected>{label}</option>', detail)
                self.assertIn(f"({label} 회원)", cart)
                self.assertEqual("골드 회원가" in detail, has_member_price)

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_gold_order_lines(self):
        cake = make_category()
        rows = [
            ([(4350, 2)], ["7,820원"], "7,820원"),
            ([(4350, 2), (5000, 1)], ["7,820원", "4,500원"], "12,320원"),
        ]
        for items, line_totals, total in rows:
            with self.subTest(items=items):
                # Given
                cart = [(make_product("상품", cake, price=price).slug, quantity) for price, quantity in items]
                set_tier(self.client, "gold")
                # When
                page = self.order(cart)
                # Then
                self.assertEqual([row["line_total"] for row in _rows(page, "data-line")], line_totals)
                self.assertEqual(_text(page, "order-total"), total)

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    def test_p3_basic_cart_lines(self):
        # Given
        cake = make_category()
        first = make_product("첫 상품", cake, price=4350).slug
        second = make_product("둘째 상품", cake, price=5000).slug
        set_tier(self.client, "basic")
        # When
        self.client.post(f"/cart/add/{first}/", {"quantity": 2})
        self.client.post(f"/cart/add/{second}/", {"quantity": 1})
        cart = self.page("/cart/")
        order = self.client.post("/order/", follow=True).content.decode("utf-8")
        # Then
        self.assertEqual(_text(cart, "nav-cart"), "장바구니 (3)")
        self.assertEqual([row["line_total"] for row in _rows(cart, "data-line")], ["8,700원", "5,000원"])
        self.assertEqual(_text(cart, "cart-total"), "13,700원")
        self.assertEqual(_text(order, "order-total"), "13,700원")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate(self):
        with self.subTest(rate=10):
            # Given
            slug = make_product("상품", make_category(), price=4350).slug
            set_tier(self.client, "gold")
            # When
            order = self.order([(slug, 1)])
            urls = ["/", "/products/", f"/products/{slug}/", "/cart/", "/reservations/new/"]
            pages = [self.page(url) for url in urls] + [order]
            # Then
            self.assertEqual([_text(page, "member-banner") for page in pages], ["골드 회원 10% 할인"] * 6)
