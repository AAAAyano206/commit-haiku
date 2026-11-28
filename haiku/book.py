"""诗集：存在 .haiku/book.json，跟着仓库一起提交。"""

from __future__ import annotations

import json
import os
import tempfile
from typing import Dict, List, Optional

from . import poem as poem_mod

BOOK_DIR = ".haiku"
BOOK_NAME = "book.json"


def book_path(root: str) -> str:
    return os.path.join(root, BOOK_DIR, BOOK_NAME)


def empty() -> Dict[str, object]:
    return {"version": 1, "poems": {}}


def load(root: str) -> Dict[str, object]:
    path = book_path(root)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return empty()

    if not isinstance(data, dict):
        return empty()
    data.setdefault("version", 1)
    poems = data.get("poems")
    if not isinstance(poems, dict):
        data["poems"] = {}
    return data


def save(root: str, data: Dict[str, object]) -> str:
    """原子写入，坏掉也不会留下半个 json。"""
    path = book_path(root)
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    handle, tmp = tempfile.mkstemp(dir=directory, prefix=".book-", suffix=".json")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path


def get(root: str, sha: str) -> Optional[Dict[str, object]]:
    poems = load(root).get("poems") or {}
    entry = poems.get(sha)  # type: ignore[union-attr]
    return dict(entry) if isinstance(entry, dict) else None


def add(root: str, sha: str, entry: Dict[str, object]) -> Dict[str, object]:
    data = load(root)
    poems = data["poems"]  # type: ignore[index]
    poems[sha] = dict(entry)  # type: ignore[index]
    save(root, data)
    return data


def entry_for(
    sha: str,
    subject: str,
    iso: str,
    insertions: int = 0,
    deletions: int = 0,
    files: int = 0,
    paths: tuple = (),
) -> Dict[str, object]:
    lines = poem_mod.generate(sha, subject, iso, insertions, deletions, files, paths)
    return {
        "sha": sha,
        "lines": lines,
        "subject": subject,
        "iso": iso,
        "short": sha[:7],
    }


def ensure(
    root: str,
    sha: str,
    subject: str,
    iso: str,
    insertions: int = 0,
    deletions: int = 0,
    files: int = 0,
    paths: tuple = (),
) -> Dict[str, object]:
    existing = get(root, sha)
    if existing is not None:
        return existing
    entry = entry_for(sha, subject, iso, insertions, deletions, files, paths)
    add(root, sha, entry)
    return entry


def entries(root: str) -> List[Dict[str, object]]:
    poems = load(root).get("poems") or {}
    rows = [dict(value) for value in poems.values() if isinstance(value, dict)]  # type: ignore[union-attr]
    rows.sort(key=lambda item: (str(item.get("iso", "")), str(item.get("short", ""))))
    return rows


def count(root: str) -> int:
    return len(load(root).get("poems") or {})
