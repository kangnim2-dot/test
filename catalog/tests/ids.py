"""ID 검사 공통 로직 — 기능 · 테스트 ID의 형식 · 중복, 매핑(notes/FEATURE_MAP.md)과 테스트의 어긋남을 찾는다.

규칙은 CLAUDE.md 「ID 규칙」에 있다. 문제 2 · 3은 테스트 주석의 ID로, 문제 1은 주석에 ID가 없어 테스트 이름으로 대조한다.
"""

import re
from collections import Counter
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_PATH = APP / "notes" / "FEATURE_MAP.md"

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
NUMBER = r"(?!000)\d{3}"
FEATURE_ID = re.compile(rf"F-({'|'.join(DOMAINS)})-{NUMBER}")
TEST_ID = re.compile(rf"T-({'|'.join(DOMAINS)})-{NUMBER}-(FUNC|REG|INT|PERF)-{NUMBER}")
ANY_ID = re.compile(r"\b[FT]-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+")  # 형식이 틀린 것까지 ID처럼 생긴 글
TEST_NAME = re.compile(r"\btest_\w+")
NAMES_ONLY = {1}  # 테스트 주석에 ID가 없는 문제


def read_map(text):
    """매핑의 기능 행: [{problem, feature, tests: [(테스트 ID, 이름)], raw}]. 「## 문제 N」이 문제 번호를 정한다."""
    rows, problem = [], None
    for line in text.splitlines():
        if line.startswith("## "):
            found = re.match(r"## 문제 (\d+)", line)
            problem = int(found.group(1)) if found else None
            continue
        if problem is None or not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 5 or cells[0] == "기능 ID" or set(cells[0]) <= set("-: "):
            continue
        tests = []
        for part in cells[3].split("<br>"):
            if part.strip(" -—"):
                test_id, _, name = part.partition("→")
                found = TEST_NAME.search(name)
                tests.append((test_id.strip(), found.group(0) if found else ""))
        rows.append({"problem": problem, "feature": cells[0], "tests": tests, "raw": line})
    return rows


def read_comments(text, problem):
    """테스트 함수마다 바로 위 주석의 ID: [{problem, name, features, tests, ids}]."""
    lines = text.splitlines()
    found = []
    for index, line in enumerate(lines):
        match = re.match(r"\s*(?:async\s+)?def (test_\w+)", line)
        if not match:
            continue
        above, i = [], index - 1
        while i >= 0 and lines[i].strip().startswith(("#", "@")):
            if lines[i].strip().startswith("#"):
                above.append(lines[i])
            i -= 1
        ids = ANY_ID.findall(" ".join(reversed(above)))
        found.append({
            "problem": problem,
            "name": match.group(1),
            "ids": ids,
            "features": [x for x in ids if x.startswith("F-")],
            "tests": [x for x in ids if x.startswith("T-")],
        })
    return found


def read_tests():
    """저장소의 test_N_features.py · test_N_problem.py에 있는 모든 테스트."""
    found = []
    for file in sorted(APP.glob("*/tests/test_*.py")):
        match = re.fullmatch(r"test_(\d+)_(features|problem)", file.stem)
        if match:
            found += read_comments(file.read_text(encoding="utf-8"), int(match.group(1)))
    return found


def domain_of(identifier):
    parts = identifier.split("-")
    return parts[1] if len(parts) > 1 else ""


def feature_of(test_id):
    """T-PRICING-004-FUNC-001 → F-PRICING-004."""
    return "F-" + "-".join(test_id.split("-")[1:3])


def bad_format(identifier):
    pattern = FEATURE_ID if identifier.startswith("F-") else TEST_ID
    return not pattern.fullmatch(identifier)


def find_issues(rows, tests, domains, problems):
    """어긋난 곳을 사람이 읽을 한 줄씩 돌려준다.

    domains: 검사할 업무 영역. 알 수 없는 영역의 ID는 어느 쪽에서든 잡는다.
    problems: ID가 없는 테스트까지 책임지는 문제 번호.
    """
    def mine(identifier):
        return domain_of(identifier) in domains or domain_of(identifier) not in DOMAINS

    issues = []
    rows = [row for row in rows if mine(row["feature"])]

    # 1) 매핑: 형식 · 중복 · 행의 기능 ID와 테스트 ID가 맞는가
    for row in rows:
        if bad_format(row["feature"]):
            issues.append(f"매핑: 기능 ID 형식이 틀림 {row['feature']}")
        for test_id, name in row["tests"]:
            if bad_format(test_id) or not test_id.startswith("T-"):
                issues.append(f"매핑: 테스트 ID 형식이 틀림 {test_id}")
            elif feature_of(test_id) != row["feature"]:
                issues.append(f"매핑: {test_id}가 다른 기능의 행({row['feature']})에 있음")
            if not name:
                issues.append(f"매핑: {test_id}에 테스트 이름이 없음")
    for feature, count in Counter(row["feature"] for row in rows).items():
        if count > 1:
            issues.append(f"매핑: 기능 ID 중복 {feature}")
    listed = [(test_id, name, row["problem"]) for row in rows for test_id, name in row["tests"]]
    for test_id, count in Counter(test_id for test_id, _, _ in listed).items():
        if count > 1:
            issues.append(f"매핑: 테스트 ID 중복 {test_id}")

    # 2) 주석: 형식 · 중복 · 누락
    commented = {}
    for test in tests:
        ids = [x for x in test["ids"] if mine(x)]
        where = f"문제 {test['problem']} {test['name']}"
        issues += [f"{where}: ID 형식이 틀림 {x}" for x in ids if bad_format(x)]
        if test["problem"] in NAMES_ONLY:
            continue
        if test["problem"] in problems and not (test["features"] and test["tests"]):
            issues.append(f"{where}: 주석에 기능 ID와 테스트 ID가 모두 있어야 함")
        for test_id in (x for x in test["tests"] if mine(x)):
            if feature_of(test_id) not in test["features"]:
                issues.append(f"{where}: {test_id}의 기능 ID {feature_of(test_id)}가 주석에 없음")
            if test_id in commented:
                issues.append(f"{where}: 테스트 ID 중복 {test_id} ({commented[test_id]['name']})")
            commented[test_id] = test

    # 3) 매핑 ↔ 테스트 (테스트 칸이 빈 행은 건너뛴다)
    existing = {(test["problem"], test["name"]) for test in tests}
    for test_id, name, problem in listed:
        if not name:
            continue
        if problem in NAMES_ONLY:
            if (problem, name) not in existing:
                issues.append(f"매핑에만 있음: 문제 {problem} {name} ({test_id})")
        elif test_id not in commented:
            issues.append(f"매핑에만 있음: {test_id} → {name}")
        elif (commented[test_id]["problem"], commented[test_id]["name"]) != (problem, name):
            issues.append(f"이름이 다름: {test_id} 매핑은 {name}, 주석은 {commented[test_id]['name']}")
    mapped_ids = {test_id for test_id, _, _ in listed}
    empty = {row["feature"] for row in rows if not row["tests"]}
    for test_id, test in commented.items():
        if test_id not in mapped_ids:
            reason = "매핑의 테스트 칸이 비어 있음" if feature_of(test_id) in empty else "주석에만 있음"
            issues.append(f"{reason}: {test_id} → {test['name']}")
    mapped_names = {(problem, name) for _, name, problem in listed}
    name_only_rows = {row["problem"] for row in rows}
    for problem, name in sorted(existing):
        if problem in NAMES_ONLY and problem in name_only_rows | problems and (problem, name) not in mapped_names:
            issues.append(f"매핑에 없음: 문제 {problem} {name}")
    return issues
