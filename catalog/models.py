"""상품 카탈로그: 종류 · 재료 · 매장 · 상품 · 재고 · 리뷰."""

from decimal import ROUND_HALF_UP, Decimal

from django.db import models

# 목록(미리 읽기)과 상세(상품 하나 조회)가 같은 조건을 쓰도록 한 곳에만 둔다
OPEN_STOCK = models.Q(store__is_open=True)  # 영업 중인 매장의 재고 (R4)
VISIBLE_REVIEW = models.Q(is_hidden=False)  # 숨기지 않은 리뷰 (R5)


class Category(models.Model):
    """상품 종류(케이크, 식빵 ...). display_order 순서로 목록에 나온다."""

    name = models.CharField(max_length=50)
    slug = models.SlugField(unique=True)
    display_order = models.PositiveIntegerField()

    class Meta:
        ordering = ["display_order"]

    def __str__(self):
        return self.name


class Ingredient(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class Store(models.Model):
    """매장. is_open=False는 휴업 중인 매장(재고가 있어도 팔 수 없다)."""

    name = models.CharField(max_length=50, unique=True)
    is_open = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    price = models.PositiveIntegerField(help_text="정가(원)")
    is_active = models.BooleanField(default=True, help_text="False면 판매 중지")
    ingredients = models.ManyToManyField(Ingredient, related_name="products", blank=True)

    def __str__(self):
        return self.name

    @classmethod
    def list_queryset(cls):
        """목록 화면용 조회: 종류 · 재료 · 재고 · 리뷰를 한꺼번에 미리 읽어 상품 수와 쿼리 수를 무관하게 한다."""
        return cls.objects.select_related("category").prefetch_related(
            models.Prefetch("ingredients", queryset=Ingredient.objects.order_by("name"), to_attr="prefetched_ingredients"),
            models.Prefetch("stocks", queryset=Stock.objects.filter(OPEN_STOCK), to_attr="prefetched_stocks"),
            models.Prefetch("reviews", queryset=Review.objects.filter(VISIBLE_REVIEW), to_attr="prefetched_reviews"),
        )

    @property
    def ingredient_names(self):
        """재료 이름을 가나다순으로 최대 3개, 나머지는 '외 N개'로 줄인다. (요구사항 R3)"""
        ingredients = getattr(self, "prefetched_ingredients", None)
        if ingredients is None:
            ingredients = self.ingredients.order_by("name")
        names = [i.name for i in ingredients]
        if len(names) <= 3:
            return ", ".join(names)
        return f"{', '.join(names[:3])} 외 {len(names) - 3}개"

    @property
    def stock_total(self):
        """영업 중인 매장의 재고만 더한다. 휴업 매장 재고는 팔 수 없으므로 빼야 한다. (요구사항 R4)"""
        stocks = getattr(self, "prefetched_stocks", None)
        if stocks is None:
            stocks = self.stocks.filter(OPEN_STOCK)
        return sum(stock.quantity for stock in stocks)

    @property
    def rating_summary(self):
        """숨김 리뷰를 뺀 평균 별점을 소수 첫째 자리까지(둘째 자리에서 반올림) 보여 준다. (요구사항 R5)"""
        reviews = getattr(self, "prefetched_reviews", None)
        if reviews is None:
            reviews = self.reviews.filter(VISIBLE_REVIEW)
        ratings = [review.rating for review in reviews]
        if not ratings:
            return "리뷰 없음"
        average = (Decimal(sum(ratings)) / Decimal(len(ratings))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        return f"{average} ({len(ratings)})"


class Stock(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name="stocks")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="stocks")
    quantity = models.PositiveIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["store", "product"], name="unique_stock_per_store")]


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(help_text="1~5")
    body = models.CharField(max_length=200, blank=True)
    is_hidden = models.BooleanField(default=False, help_text="True면 운영자가 숨긴 리뷰(평균에서 뺀다)")


class Order(models.Model):
    """주문. 회원 등급과 주문 금액(원)을 저장한다."""

    tier = models.CharField(max_length=10, help_text="주문할 때의 회원 등급(basic/gold)")
    total = models.PositiveIntegerField(help_text="주문 금액(원)")
    created_at = models.DateTimeField(auto_now_add=True)


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_lines")
    quantity = models.PositiveIntegerField()
    unit_price = models.PositiveIntegerField(help_text="주문할 때 적용한 단가(원)")
    line_total = models.PositiveIntegerField()
