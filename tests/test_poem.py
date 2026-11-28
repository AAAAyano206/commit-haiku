import pytest

from haiku import poem


def test_all_fragments_have_the_right_length():
    for pool in poem.TIME_LINES.values():
        for line in pool:
            assert len(line) == 5, line
    for pool in poem.SIZE_LINES.values():
        for line in pool:
            assert len(line) == 7, line
    for pool in poem.CLOSING_LINES.values():
        for line in pool:
            assert len(line) == 5, line


def test_generate_is_deterministic():
    first = poem.generate("a" * 40, "feat: 加个东西", "2026-11-28 21:00:00 +0800", 10, 2, 1, ("x.py",))
    second = poem.generate("a" * 40, "feat: 加个东西", "2026-11-28 21:00:00 +0800", 10, 2, 1, ("x.py",))
    assert first == second
    assert poem.check(first)


def test_generate_always_five_seven_five():
    for index in range(50):
        lines = poem.generate(
            "%040x" % index,
            "fix: 修个小问题",
            "2026-11-28 %02d:00:00 +0800" % (index % 24),
            index,
            index // 2,
            index % 7,
            ("tests/test_x.py",) if index % 3 == 0 else ("src/x.py",),
        )
        assert [len(line) for line in lines] == [5, 7, 5], lines


@pytest.mark.parametrize(
    "hour,expected",
    [
        (0, "night"),
        (4, "night"),
        (5, "dawn"),
        (7, "dawn"),
        (8, "morning"),
        (11, "morning"),
        (12, "afternoon"),
        (17, "afternoon"),
        (18, "evening"),
        (23, "evening"),
    ],
)
def test_time_bucket(hour, expected):
    assert poem.time_bucket(hour) == expected


def test_hour_of():
    assert poem.hour_of("2026-11-28 18:08:16 +0800") == 18
    assert poem.hour_of("") == 12


@pytest.mark.parametrize(
    "subject,expected",
    [
        ("fix: 修个 bug", "fix"),
        ("修复登录问题", "fix"),
        ("feat: add new command", "feat"),
        ("docs: 补 README", "docs"),
        ("test: add cases", "test"),
        ("refactor: 拆一下", "refactor"),
        ("perf: 快一点", "perf"),
        ("chore: 随便改改", "other"),
    ],
)
def test_classify(subject, expected):
    assert poem.classify(subject) == expected


def test_size_bucket():
    assert poem.size_bucket(2, 1, 1, ("a.py",)) == "single"
    assert poem.size_bucket(10, 1, 3, ("a.py", "b.py", "c.py")) == "few"
    assert poem.size_bucket(1, 1, 9, tuple("f%d.py" % i for i in range(9))) == "many"
    assert poem.size_bucket(1, 20, 1, ("a.py",)) == "delete"
    assert poem.size_bucket(20, 1, 2, ("a.py", "b.py")) == "add"
    assert poem.size_bucket(5, 5, 3, ("tests/test_a.py", "a.py", "b.py")) == "test"
