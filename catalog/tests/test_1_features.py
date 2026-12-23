"""문제 1 상품 목록 — 지킬 기능(회귀 테스트). 기대값은 docs/rules-1.md로 계산한 값이다."""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)
RATING_CELL = re.compile(r'<td data-col="rating" class="([^"]*)">')

# 4 · 4 · 5 · 4점(평균 4.25) + 숨김 1점
REVIEWS_425 = [4, 4, 5, 4, (1, True)]
# 4점 19개 + 5점 6개 = 106 ÷ 25 = 4.24
REVIEWS_424 = [4] * 19 + [5] * 6


class ListTestCase(TestCase):
    def html(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return response.content.decode("utf-8")

    def rows(self, url="/products/"):
        return read_rows(self.html(url))

    def column(self, col):
        return {name: row[col] for name, row in by_name(self.rows()).items()}

    def detail_rating(self, product):
        found = DETAIL_RATING.search(self.html(f"/products/{product.slug}/"))
        return " ".join(found.group(1).split())


class FeatureTest(ListTestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products(self):
        cake = make_category("케이크", "cake")
        for name in ["가 케이크", "나 케이크", "다 케이크", "라 케이크", "마 케이크"]:
            make_product(name, cake)
        make_product("중지 케이크", cake, is_active=False)

        self.assertEqual(names(self.rows()), ["가 케이크", "나 케이크", "다 케이크", "라 케이크", "마 케이크"])

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("밤 식빵", bread)
        make_product("녹차 롤", cake)

        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "밤 식빵", "우유 식빵"])

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_all_shown(self):
        make_product("롤", make_category(), ingredients=["밀가루", "버터", "설탕"])

        self.assertEqual(self.column("ingredients"), {"롤": "밀가루, 버터, 설탕"})

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_shortened(self):
        make_product("롤", make_category(), ingredients=["달걀", "밀가루", "버터", "설탕"])

        self.assertEqual(self.column("ingredients"), {"롤": "달걀, 밀가루, 버터 외 1개"})

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_sorted_before_cut(self):
        cake = make_category()
        make_product("롤", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        make_product("파운드", cake, ingredients=["설탕", "버터"])

        self.assertEqual(self.column("ingredients"), {"롤": "달걀, 밀가루, 버터 외 2개", "파운드": "버터, 설탕"})

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_or_one(self):
        cake = make_category()
        store = make_store("본점")
        make_product("재고 0", cake, stocks=[(store, 0)])
        make_product("재고 1", cake, stocks=[(store, 1)])
        make_product("재고 행 없음", cake)

        self.assertEqual(self.column("stock"), {"재고 0": "품절", "재고 1": "1개", "재고 행 없음": "품절"})

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_open_stores_only(self):
        cake = make_category()
        main, gangnam = make_store("본점"), make_store("강남점")
        closed = make_store("수원점", is_open=False)
        make_product("영업과 휴업", cake, stocks=[(main, 3), (gangnam, 4), (closed, 10)])
        make_product("휴업에만", cake, stocks=[(closed, 5)])

        self.assertEqual(self.column("stock"), {"영업과 휴업": "7개", "휴업에만": "품절"})

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_half_up_boundary(self):
        cake = make_category()
        make_product("평균 4.25", cake, reviews=REVIEWS_425)
        make_product("평균 4.24", cake, reviews=REVIEWS_424)

        self.assertEqual(self.column("rating"), {"평균 4.25": "4.3 (4)", "평균 4.24": "4.2 (25)"})

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_none_or_one(self):
        cake = make_category()
        make_product("리뷰 0개", cake)
        make_product("숨김만", cake, reviews=[(1, True)])
        make_product("리뷰 1개", cake, reviews=[5])

        self.assertEqual(self.column("rating"), {"리뷰 0개": "리뷰 없음", "숨김만": "리뷰 없음", "리뷰 1개": "5.0 (1)"})

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category()
        make_product("호두 롤", cake, slug="cake-001")
        make_product("녹차 롤", cake, slug="cake-002")

        hrefs = {name: row["href"] for name, row in by_name(self.rows()).items()}

        self.assertEqual(hrefs, {"호두 롤": "/products/cake-001/", "녹차 롤": "/products/cake-002/"})
        for name, href in hrefs.items():
            self.assertIn(f'<h1 id="product-name">{name}</h1>', self.html(href))

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_show_on_next_request(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("롤", make_category(), stocks=[(main, 3), (gangnam, 4)], reviews=[4])
        before = self.rows()[0]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "4.0 (1)"))

        Stock.objects.filter(store=main, product=product).update(quantity=8)
        added = Review.objects.create(product=product, rating=5)
        after = self.rows()[0]
        self.assertEqual((after["stock"], after["rating"]), ("12개", "4.5 (2)"))
        self.assertEqual(self.detail_rating(product), "4.5 (2)")

        added.is_hidden = True
        added.save()
        self.assertEqual(self.rows()[0]["rating"], "4.0 (1)")

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_matches_list(self):
        cake = make_category()
        cases = [("평균 4.25", REVIEWS_425, "4.3 (4)"), ("리뷰 없음", [], "리뷰 없음"), ("리뷰 1개", [5], "5.0 (1)")]
        products = [(make_product(name, cake, reviews=reviews), expected) for name, reviews, expected in cases]
        listed = self.column("rating")

        for product, expected in products:
            self.assertEqual((listed[product.name], self.detail_rating(product)), (expected, expected))

    # 종류를 고르면 그 종류의 판매 중 상품만 보이고, 없는 종류는 404다
    def test_r9_category_filter(self):
        cake = make_category("케이크", "cake", display_order=1)
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        make_product("중지 롤", cake, is_active=False)
        make_product("우유 식빵", bread)

        html = self.html("/products/?category=cake")

        self.assertEqual(names(read_rows(html)), ["녹차 롤", "호두 롤"])
        self.assertIn(">케이크 (2)</a>", html)
        self.assertIn(">식빵 (1)</a>", html)
        self.assertEqual(self.client.get("/products/?category=none").status_code, 404)

    # 제목에 보이는 상품 수를 알려 주고, 상품이 없으면 안내 문구가 보인다
    def test_r10_count_and_empty_message(self):
        empty = self.html()
        self.assertIn('id="row-count">0개</span>', empty)
        self.assertIn("판매 중인 상품이 없습니다.", empty)

        cake = make_category()
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        make_product("중지 롤", cake, is_active=False)
        filled = self.html()

        self.assertIn('id="row-count">2개</span>', filled)
        self.assertNotIn("판매 중인 상품이 없습니다.", filled)

    # 종류 · 정가 칸이 보이고, 골드 회원에게는 회원가 칸이 보인다
    def test_r11_category_price_member_price(self):
        make_product("호두 깜빠뉴", make_category("하드빵", "hard"), price=4350)
        basic = self.rows()[0]
        self.assertEqual((basic["category"], basic["price"]), ("하드빵", "4,350원"))
        self.assertNotIn("member_price", basic)

        self.client.post("/member/tier/", {"tier": "gold"})
        gold = self.rows()[0]

        self.assertEqual((gold["price"], gold["member_price"]), ("4,350원", "3,910원"))

    # 「리뷰 없음」은 흐리게 보인다
    def test_r12_no_review_is_muted(self):
        cake = make_category()
        make_product("가 리뷰 없음", cake)
        make_product("나 리뷰 있음", cake, reviews=[5])

        self.assertEqual(RATING_CELL.findall(self.html()), ["muted", ""])
