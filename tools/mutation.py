"""Chạy unittest với các biến thể lỗi do dev cung cấp trong môi trường test cô lập."""

import re
import unittest


class Result(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.killed = set()

    def startTest(self, test):
        self.ids.append(test.id())
        super().startTest(test)

    def addFailure(self, test, err):
        self.killed.add(test.id())
        super().addFailure(test, err)

    def addSubTest(self, test, subtest, err):
        if err and issubclass(err[0], test.failureException):
            self.killed.add(test.id())
        super().addSubTest(test, subtest, err)


def run(suite_for, implementation):
    result = Result()
    suite_for(implementation).run(result)
    return result


def invalid(result, ids):
    return (
        not ids
        or sorted(result.ids) != sorted(ids)
        or len(ids) != len(set(ids))
        or result.errors
        or result.skipped
        or result.expectedFailures
        or result.unexpectedSuccesses
    )


def check_pair(valid, negative, field, in_scope):
    """Kiểm cặp dict phẳng. in_scope kiểm miền đề cho, kể cả ca lỗi được mô tả."""
    if valid.keys() != negative.keys() or field not in valid:
        raise ValueError("Cần cùng cấu trúc và trường được kiểm")
    if not in_scope(valid) or not in_scope(negative):
        raise ValueError("Fixture ngoài hợp đồng")
    changed = {
        key for key, value in valid.items()
        if type(value) is not type(negative[key]) or value != negative[key]
    }
    if changed != {field}:
        raise ValueError("Chỉ đổi trường đang kiểm")


def audit(suite_for, reference, mutants, findings=None, *, candidate=None, controls=None):
    """suite_for(fn) tạo suite mới mỗi lượt. findings là danh sách chuỗi '[id] tác động'."""
    if not mutants or any(not re.fullmatch(r"[a-z][a-z0-9_-]*", name) for name in mutants):
        raise ValueError("Cần biến thể lỗi có mã hợp lệ")
    if findings is not None and (
        not isinstance(findings, list) or not all(isinstance(f, str) for f in findings)
    ):
        raise ValueError("Cần danh sách phát hiện")
    if controls is not None:
        control = run(controls, reference)
        if invalid(control, control.ids) or control.failures:
            return dict(status="NOT_RUN", reason="Bản chuẩn không qua đối chứng độc lập")
        for name, version in mutants.items():
            probe = run(controls, version)
            if invalid(probe, control.ids) or not probe.killed:
                return dict(status="NOT_RUN", reason=f"Chưa chứng minh biến thể {name} bằng assertion")
    base = run(suite_for, reference)
    if invalid(base, base.ids) or base.failures:
        return dict(status="NOT_RUN", reason="Bộ test trên bản chuẩn thiếu, lỗi hoặc skip")
    if candidate is not None:
        actual = run(suite_for, candidate)
        if invalid(actual, base.ids) or actual.failures:
            return dict(status="FAIL", reason="Bộ test chưa đạt trên bản cần duyệt")
    matrix = {}
    for name, version in mutants.items():
        result = run(suite_for, version)
        if invalid(result, base.ids):
            matrix[name] = dict(status="INVALID", tests=[])
        else:
            matrix[name] = dict(
                status="KILLED" if result.killed else "SURVIVED", tests=sorted(result.killed)
            )
    links = []
    for index, finding in enumerate(findings or [], 1):
        ids = re.findall(r"\[([a-z][a-z0-9_-]*)\]", finding)
        for name in ids or [None]:
            hit = matrix.get(name, dict(status="UNMAPPED", tests=[]))
            links.append(dict(finding=index, risk=name, **hit))
    killed = sum(row["status"] == "KILLED" for row in matrix.values())
    status = "PASS"
    if any(row["status"] == "INVALID" for row in matrix.values()):
        status = "NOT_RUN"
    elif killed < len(matrix) or any(link["status"] != "KILLED" for link in links):
        status = "FAIL"
    return dict(
        status=status,
        tests=len(base.ids),
        detected=killed,
        total=len(matrix),
        matrix=matrix,
        findings=links,
    )
