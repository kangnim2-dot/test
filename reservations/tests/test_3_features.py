"""문제 3 픽업 예약 — 지킬 기능(회귀 테스트). 기대값은 docs/rules-3.md로 정한 결과다.

지금은 2026-12-01(화) 14:00으로 고정한다. 픽업 날짜는 화~토로 잡는다(월 · 일은 재현 테스트 C1).
RP4의 어제(11-30 월)만 예외다 — 날짜 범위 안내가 휴무 판단보다 먼저라 C1과 상관없다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, product, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
DONE = "예약 완료"
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_OVER = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {}개)."
SAVED = (1, 1)  # 예약 · 알림이 늘어난 수
NOTHING = (0, 0)


def submit(client, store, quantity, day, time, slug=SLUG):
    """화면에 예약을 보내고 (결과 글자, 늘어난 예약 · 알림 수)를 돌려준다. 접수는 확인 번호를 떼고 「예약 완료」."""
    before = saved_counts()
    result = reserve(client, store, slug, quantity, day, time)
    after = saved_counts()
    shown = DONE if result["ok"] else result["message"]
    return shown, (after["reservations"] - before["reservations"], after["notifications"] - before["notifications"])


def status_rows(client, store):
    """「예약 현황」 표에서 그 매장의 행: [(픽업 날짜, 예약 합계, 하루 한도, 상태)] — 화면 글자 그대로."""
    html = client.get("/reservations/new/").content.decode("utf-8")
    table = re.search(r'id="reservation-status">(.*?)</table>', html, flags=re.S).group(1)
    rows = []
    for row in re.findall(r"<tr>(.*?)</tr>", table, flags=re.S):
        cells = {col: " ".join(re.sub(r"<[^>]+>", "", text).split())
                 for col, text in re.findall(r'data-col="(\w+)">(.*?)</td>', row, flags=re.S)}
        if cells.get("store", "").startswith(f"{store.name} ("):
            rows.append((cells["date"], cells["total"], cells["limit"], cells["state"]))
    return rows


class PickupTestCase(TestCase):
    def setUp(self):
        clock = frozen_now(NOW)
        clock.__enter__()
        self.addCleanup(clock.__exit__, None, None, None)
        make_product("호두 깜빠뉴", make_category("식사빵", "bread"), slug=SLUG)


class FeatureTest(PickupTestCase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_saves_one_reservation_and_one_notification(self):
        for day, time, quantity in [("2026-12-02", "11:00", 2)]:
            with self.subTest(day=day, time=time, quantity=quantity):
                store = make_pickup_store("본점")  # Given
                before = saved_counts()
                result = reserve(self.client, store, SLUG, quantity, day, time)  # When
                after = saved_counts()
                self.assertRegex(result["message"], r"^예약 완료: 확인 번호 P\d{5}$")  # Then
                self.assertEqual((after["reservations"] - before["reservations"],
                                  after["notifications"] - before["notifications"]), SAVED)
                self.assertEqual(status_rows(self.client, store), [("12-02(수)", "2개", "20개", "정상")])

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_opening_hours_and_last_pickup(self):
        dataset = [("19:30", DONE, SAVED), ("19:31", MSG_HOURS, NOTHING),
                   ("08:00", DONE, SAVED), ("07:59", MSG_HOURS, NOTHING)]
        for time, expected, saved in dataset:
            with self.subTest(time=time):
                store = make_pickup_store(f"매장 {time}")  # Given
                seen = submit(self.client, store, 2, "2026-12-02", time)  # When
                self.assertEqual(seen, (expected, saved))  # Then

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_two_hours_from_now(self):
        for time, expected, saved in [("16:00", DONE, SAVED), ("15:59", MSG_LEAD, NOTHING)]:
            with self.subTest(time=time):
                store = make_pickup_store(f"매장 {time}")  # Given
                seen = submit(self.client, store, 2, "2026-12-01", time)  # When
                self.assertEqual(seen, (expected, saved))  # Then

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_within_seven_days(self):
        dataset = [("2026-12-01", DONE, SAVED), ("2026-12-08", DONE, SAVED),
                   ("2026-12-09", MSG_DAYS, NOTHING), ("2026-11-30", MSG_DAYS, NOTHING)]
        for day, expected, saved in dataset:
            with self.subTest(day=day):
                store = make_pickup_store(f"매장 {day}")  # Given
                seen = submit(self.client, store, 2, day, "16:00")  # When
                self.assertEqual(seen, (expected, saved))  # Then

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_one_to_ten(self):
        dataset = [(1, DONE, SAVED), (10, DONE, SAVED), (0, MSG_QUANTITY, NOTHING), (11, MSG_QUANTITY, NOTHING)]
        for quantity, expected, saved in dataset:
            with self.subTest(quantity=quantity):
                store = make_pickup_store(f"매장 {quantity}")  # Given
                seen = submit(self.client, store, quantity, "2026-12-02", "11:00")  # When
                self.assertEqual(seen, (expected, saved))  # Then

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_daily_limit_at_the_same_time(self):
        other_product = make_product("밤 식빵", make_category("식빵", "loaf"), slug="chestnut-loaf")
        # (경우, 하루 한도(None = 설정 없음 → 20), 먼저 있던 [(날짜, 수량, 곳)], 이번 수량, 결과, 저장, 표의 그날 합계)
        dataset = [
            ("한도를 딱 채움", 12, [("2026-12-02", 10, "same")], 2, DONE, SAVED, "12개"),
            ("한도를 하나 넘음", 12, [("2026-12-02", 10, "same")], 3, MSG_OVER.format(2), NOTHING, "10개"),
            ("기본 한도를 딱 채움", None, [("2026-12-02", 10, "same"), ("2026-12-02", 9, "same")], 1, DONE, SAVED, "20개"),
            ("기본 한도를 하나 넘음", None, [("2026-12-02", 10, "same"), ("2026-12-02", 9, "same")], 2,
             MSG_OVER.format(1), NOTHING, "19개"),
            ("다른 날은 세지 않음", 12, [("2026-12-03", 10, "same")], 10, DONE, SAVED, "10개"),
            ("다른 매장은 세지 않음", 12, [("2026-12-02", 10, "store")], 10, DONE, SAVED, "10개"),
            ("다른 상품은 세지 않음", 12, [("2026-12-02", 10, "product")], 10, DONE, SAVED, None),
        ]
        for number, (case, limit, prior, quantity, expected, saved, total) in enumerate(dataset):
            with self.subTest(case=case):
                store = make_pickup_store(f"매장 {number}")  # Given
                other_store = make_pickup_store(f"옆 매장 {number}")
                if limit:
                    for each in (store, other_store):
                        DailyCapacity.objects.create(store=each, product=product(SLUG), daily_limit=limit)
                for day, prior_quantity, where in prior:
                    at_store = other_store if where == "store" else store
                    slug = other_product.slug if where == "product" else SLUG
                    self.assertEqual(submit(self.client, at_store, prior_quantity, day, "11:00", slug)[0], DONE)
                seen = submit(self.client, store, quantity, "2026-12-02", "11:00")  # When
                self.assertEqual(seen, (expected, saved))  # Then
                if total:  # 다른 상품 행은 표에 상품별 두 줄이 생겨 합계를 따로 보지 않는다
                    shown = [row for row in status_rows(self.client, store) if row[0] == "12-02(수)"]
                    self.assertEqual(shown, [("12-02(수)", total, f"{limit or 20}개", "정상")])

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_shows_only_the_first_message(self):
        # (어긴 규칙, 하루 한도, 날짜, 시각, 수량, 보여야 할 안내) — 휴무가 섞인 조합은 C1
        dataset = [
            ("수량+날짜+영업시간", 20, "2026-12-09", "07:00", 11, MSG_QUANTITY),
            ("날짜+영업시간", 20, "2026-12-09", "07:00", 2, MSG_DAYS),
            ("영업시간+2시간", 20, "2026-12-01", "07:00", 2, MSG_HOURS),
            ("영업시간+한도", 1, "2026-12-02", "07:59", 2, MSG_HOURS),
            ("2시간+한도", 1, "2026-12-01", "15:00", 2, MSG_LEAD),
        ]
        for number, (broken, limit, day, time, quantity, expected) in enumerate(dataset):
            with self.subTest(broken=broken):
                store = make_pickup_store(f"매장 {number}")  # Given
                DailyCapacity.objects.create(store=store, product=product(SLUG), daily_limit=limit)
                seen = submit(self.client, store, quantity, day, time)  # When
                self.assertEqual(seen, (expected, NOTHING))  # Then
