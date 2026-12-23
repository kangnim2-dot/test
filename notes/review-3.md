# 문제 3 — 고친 코드 리뷰 (review-diff)

**결론: 필수 수정 없음.** 바뀐 줄은 `reservations/views.py`의 두 줄이고, 업무 규칙 RP1 · RP6과 같게 판단합니다.

**확인 결과**

| 확인 | 결과 | 근거 |
|---|---|---|
| 범위: 수정 파일 | 통과. 작업 트리에서 바뀐 파일은 `reservations/views.py` 하나이고 새 파일은 없음 | `[범위] 통과 — fixed-2 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 범위: 테스트 · 검증 도구 · 문서 | 그대로 | `git diff --stat baseline-3 -- reservations/tests catalog/tests harness docs` 출력 없음 |
| 기능: 회귀 | 통과 | `[회귀 테스트] 7개 중 7개 통과`, `★ = 이번 수정의 영향을 받는 기능(검증 기준 「영향 범위」 표) — 5개 중 5개 통과` |
| 기능: 영향 범위의 테스트 | 테스트 없는 기능 없음 | `[영향 범위] 바꿀 코드 3곳 → 영향을 받는 기능 7개 · 그중 테스트가 없는 기능 0개` |
| 휴무 요일 판단 (RP1) | 규칙과 같음. `weekday()`는 월=0 … 일=6으로, 매장 설정의 번호 체계와 같음 | `reservations/views.py:51`, `reservations/models.py:14` |
| 하루 한도 판단 (RP6) | 규칙과 같음. `pickup_at__date`는 `TIME_ZONE = "Asia/Seoul"` 기준 날짜로 거르며, 「예약 현황」 표의 날짜 기준과 같음 | `reservations/views.py:66`, `reservations/status.py:25`, `bakery/settings.py:59-61` |
| 완료 조건 1: 요청의 세 경우가 규칙대로 | 충족 | `[재현 테스트] 2개 중 2개 통과`, `규칙과 같은 경우 5/5 (요청의 경우를 화면으로 다시 해 본 결과)` |
| 완료 조건 2: RP2~RP5 · 안내 문구 · 우선순위 · 저장과 알림 그대로 | 충족. 문구, 숫자, 판단 순서, 저장 코드는 바뀌지 않음 | `git diff fixed-2 -- reservations/views.py`의 변경은 51 · 66행뿐, 회귀 7개 통과 |
| 테스트 데이터에 맞춘 분기 · 상수 | 없음 | `reservations/views.py:51`, `:66` |

**지적**

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 참고 | `reservations/tests/test_3_problem.py:485-495` | 시각이 다른 예약의 합산은 11:00과 12:00으로만 확인합니다. 서울 08:00은 UTC로 전날인데, 이 경계에서 한도를 세는 테스트는 없습니다. 지금 코드는 서울 날짜로 거르므로 맞게 동작하는 것으로 읽힙니다. | 지금 고칠 것은 없습니다. 테스트는 베이스라인 뒤에 고치지 않습니다. |
| 참고 (추측) | `reservations/views.py:65-78` | 합계 조회와 저장 사이에 잠금이 없습니다. 두 요청이 동시에 들어오면 둘 다 통과해 하루 한도를 넘길 수 있습니다. 이번에 생긴 문제는 아니고, 재현해 보지는 않았습니다. | 필요하면 별도 요청으로 다룹니다. |
| 참고 | `notes/FEATURE_MAP.md:54` | 매핑은 F-PRICING-004(헤더 배너 할인율)도 `reservation_new`에 연결합니다. 그 테스트는 문제 3 검사에 없고, 저는 `check.py all`을 돌리지 않았습니다. | 마무리 전에 `.venv/bin/python harness/check.py all`을 한 번 실행합니다. |

측정은 커밋하지 않은 상태(`fixed-2-dirty`)에서 했고, 검사 출력은 이 상태의 비교도 유효하다고 알립니다. 결과는 `harness/results/3/measure-after.json`에 저장됐습니다.
