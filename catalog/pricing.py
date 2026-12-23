"""회원가 계산. 할인율과 끝자리 처리 규칙은 화면 코드가 아니라 여기에만 둔다."""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(%). 운영 설정에서 읽는다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다. 할인이 없으면 정가 그대로다."""
    rate = discount_rate(tier)
    if rate == 0:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림
