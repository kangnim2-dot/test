"""문제 3 픽업 예약 — 재현 테스트. 고치기 전에는 실패가 정상이다. 기대값은 docs/rules-3.md로 정한 결과다.

지금은 2026-12-01(화) 14:00으로 고정한다.
"""

from reservations.models import DailyCapacity
from reservations.tests.flow import make_pickup_store, product
from reservations.tests.test_3_features import (
    DONE,
    MSG_OVER,
    MSG_QUANTITY,
    NOTHING,
    SAVED,
    SLUG,
    PickupTestCase,
    status_rows,
    submit,
)


class ProblemTest(PickupTestCase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday(self):
        closed_mon = "선택한 날(월요일)은 본점 휴무일입니다."
        closed_sun = "선택한 날(일요일)은 일요 매장 휴무일입니다."
        main = make_pickup_store("본점", closed_weekday=0)  # Given: 월요일 휴무
        sunday_off = make_pickup_store("일요 매장", closed_weekday=6)
        dataset = [
            ("월요일 휴무 매장의 월요일", main, "2026-12-07", "11:00", 2, closed_mon, NOTHING),
            ("월요일 휴무 매장의 일요일", main, "2026-12-06", "11:00", 2, DONE, SAVED),
            ("일요일 휴무 매장의 일요일", sunday_off, "2026-12-06", "11:00", 2, closed_sun, NOTHING),
            ("일요일 휴무 매장의 토요일", sunday_off, "2026-12-05", "11:00", 2, DONE, SAVED),
            ("휴무+영업시간은 휴무 안내", main, "2026-12-07", "07:00", 2, closed_mon, NOTHING),
            ("수량+휴무는 수량 안내", main, "2026-12-07", "11:00", 11, MSG_QUANTITY, NOTHING),
        ]
        for case, store, day, time, quantity, expected, saved in dataset:
            with self.subTest(case=case):
                seen = submit(self.client, store, quantity, day, time)  # When
                self.assertEqual(seen, (expected, saved), case)  # Then

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_across_times(self):
        # (먼저 있던 11:00의 10개 뒤 12:00 수량, 결과, 저장, 「예약 현황」의 그날 합계)
        dataset = [(3, MSG_OVER.format(2), NOTHING, "10개"), (2, DONE, SAVED, "12개")]
        for quantity, expected, saved, total in dataset:
            with self.subTest(quantity=quantity):
                store = make_pickup_store(f"매장 {quantity}")  # Given: 한도 12개, 11:00에 10개
                DailyCapacity.objects.create(store=store, product=product(SLUG), daily_limit=12)
                self.assertEqual(submit(self.client, store, 10, "2026-12-02", "11:00")[0], DONE)
                seen = submit(self.client, store, quantity, "2026-12-02", "12:00")  # When
                self.assertEqual(seen, (expected, saved), f"10 + {quantity}개, 한도 12개")  # Then
                self.assertEqual(status_rows(self.client, store), [("12-02(수)", total, "12개", "정상")])
