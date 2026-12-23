"""문제 2 회원가 — 재현 테스트. 고치기 전에는 실패가 정상이다. 기대값은 docs/rules-2.md로 계산한 값이다."""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class ProblemTest(TestCase):
    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    @override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 10})
    def test_c1_cart_matches_detail(self):
        # Given
        slug = make_product("호두 깜빠뉴", make_category(), price=4350).slug
        # When
        seen = screen_prices(self.client, slug, quantity=2, tier="gold")
        # Then
        self.assertEqual([seen["cart_unit"], seen["detail"]], ["3,910원"] * 2)
        self.assertEqual([seen["cart_total"], seen["order_total"]], ["7,820원"] * 2)

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_screens_follow_rate_setting(self):
        # Given
        slug = make_product("호두 깜빠뉴", make_category(), price=4350).slug
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When
            report = follow_report(screen_prices(self.client, slug, quantity=2, tier="gold"))
        # Then
        self.assertEqual(sum(ok for ok, _ in report.values()), 5, describe_follow(report))

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_in_one_place(self):
        # Given: 지금의 앱 코드(데이터 없음)
        # When
        found = source_report()
        # Then
        reads, literals = len(found["setting_reads"]), len(found["literals"])
        self.assertEqual((reads, literals), (1, 0), f"설정 참조 {reads}곳 · 하드코딩 {literals}곳")
