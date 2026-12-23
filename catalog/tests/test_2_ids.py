"""ID 검사(CATALOG · PRICING · COMMON). PICKUP은 reservations/tests/test_3_ids.py가 본다."""

from django.test import SimpleTestCase

from catalog.tests import ids

DOMAINS = {"CATALOG", "PRICING", "COMMON"}
PROBLEMS = {1, 2}

FEATURE, TEST = "F-PRICING-004", "T-PRICING-004-FUNC-001"
HEADER = "## 문제 2\n\n| 기능 ID | 기능 | 코드 | 테스트 | 번호 |\n|---|---|---|---|---|\n"
COMMENT = f"    # 기능: 배너 (P4) · {FEATURE} · {TEST}\n    def test_p4_banner(self):\n        pass\n"


def row(feature=FEATURE, tests=f"{TEST} → `test_p4_banner`"):
    return f"| {feature} | 배너 | `a.py` | {tests} | P4 |\n"


class RealFilesTest(SimpleTestCase):
    def test_map_and_tests_agree(self):
        rows = ids.read_map(ids.MAP_PATH.read_text(encoding="utf-8"))
        self.assertTrue(rows, "매핑에서 기능 행을 하나도 읽지 못했다")

        issues = ids.find_issues(rows, ids.read_tests(), DOMAINS, PROBLEMS)

        self.assertEqual(issues, [], "\n" + "\n".join(issues))


class CheckLogicTest(SimpleTestCase):
    """틀린 보기를 넣었을 때 검사가 실제로 잡는가."""

    def issues(self, map_rows, source=COMMENT):
        return "\n".join(ids.find_issues(ids.read_map(HEADER + map_rows), ids.read_comments(source, 2), DOMAINS, {2}))

    def test_matching_map_and_comment_pass(self):
        self.assertEqual(self.issues(row()), "")

    def test_bad_format(self):
        self.assertIn("형식이 틀림 F-PRICE-4", self.issues(row(feature="F-PRICE-4", tests="")))
        self.assertIn("형식이 틀림 T-PRICING-004-UNIT-001", self.issues(row(), COMMENT.replace("FUNC", "UNIT")))

    def test_duplicates(self):
        self.assertIn("기능 ID 중복", self.issues(row() + row()))
        self.assertIn("테스트 ID 중복", self.issues(row(), COMMENT + COMMENT.replace("banner", "other")))

    def test_name_mismatch(self):
        self.assertIn("이름이 다름", self.issues(row(tests=f"{TEST} → `test_p4_other`")))

    def test_missing_on_either_side(self):
        self.assertIn("매핑에만 있음", self.issues(row(), ""))
        self.assertIn("주석에만 있음", self.issues(""))
        self.assertIn("모두 있어야 함", self.issues("", "    # 기능: 배너\n    def test_p4_banner(self):\n"))

    def test_empty_test_cell_is_skipped_until_a_test_uses_it(self):
        self.assertEqual(self.issues(row(tests=""), ""), "")
        self.assertIn("테스트 칸이 비어 있음", self.issues(row(tests="")))
