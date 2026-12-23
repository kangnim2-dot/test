"""ID 검사(PICKUP). 공통 로직은 catalog/tests/ids.py에 있다."""

from django.test import SimpleTestCase

from catalog.tests import ids


class PickupIdTest(SimpleTestCase):
    # PICKUP 행이 매핑에 아직 없고 ID가 붙은 테스트도 없으면 잡을 것이 없어 통과한다
    def test_map_and_tests_agree(self):
        rows = ids.read_map(ids.MAP_PATH.read_text(encoding="utf-8"))

        issues = ids.find_issues(rows, ids.read_tests(), {"PICKUP"}, {3})

        self.assertEqual(issues, [], "\n" + "\n".join(issues))
