import json

from haiku import book


def test_missing_book_is_empty(tmp_path):
    data = book.load(str(tmp_path))
    assert data == {"version": 1, "poems": {}}
    assert book.count(str(tmp_path)) == 0
    assert book.entries(str(tmp_path)) == []


def test_add_and_get(tmp_path):
    root = str(tmp_path)
    entry = {
        "sha": "a" * 40,
        "lines": ["黄昏落下来", "只动了一个文件", "测试终于绿"],
        "subject": "feat: x",
        "iso": "2026-11-28 21:00:00 +0800",
        "short": "aaaaaaa",
    }
    book.add(root, "a" * 40, entry)
    assert book.get(root, "a" * 40) == entry
    assert book.count(root) == 1
    on_disk = json.loads(open(book.book_path(root), encoding="utf-8").read())
    assert on_disk["poems"]["a" * 40]["subject"] == "feat: x"


def test_ensure_is_idempotent(tmp_path):
    root = str(tmp_path)
    first = book.ensure(root, "b" * 40, "fix: y", "2026-11-28 09:00:00 +0800", 3, 1, 1, ("a.py",))
    second = book.ensure(root, "b" * 40, "fix: z", "2026-11-28 09:00:00 +0800", 3, 1, 1, ("a.py",))
    assert first == second
    assert second["subject"] == "fix: y"
    assert book.count(root) == 1


def test_entries_sorted_by_time(tmp_path):
    root = str(tmp_path)
    book.add(root, "1" * 40, {"lines": ["a", "b", "c"], "subject": "late", "iso": "2026-11-28 21:00:00 +0800", "short": "1111111"})
    book.add(root, "2" * 40, {"lines": ["d", "e", "f"], "subject": "early", "iso": "2026-11-27 09:00:00 +0800", "short": "2222222"})
    subjects = [row["subject"] for row in book.entries(root)]
    assert subjects == ["early", "late"]
