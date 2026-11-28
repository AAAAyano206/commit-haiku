"""很薄的一层 git 封装，只做这个项目用得到的事。"""

from __future__ import annotations

import subprocess
from typing import List, Optional, Tuple


class GitError(RuntimeError):
    """git 命令失败时抛出。"""


def _run(args: List[str], cwd: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        message = proc.stderr.strip() or "git %s 失败" % " ".join(args)
        raise GitError(message)
    return proc.stdout


def repo_root(cwd: str = ".") -> str:
    try:
        root = _run(["rev-parse", "--show-toplevel"], cwd).strip()
    except GitError:
        raise GitError("这里不是 git 仓库：%s" % cwd)
    if not root:
        raise GitError("这里不是 git 仓库：%s" % cwd)
    return root


def head_sha(cwd: str = ".") -> str:
    try:
        return _run(["rev-parse", "--verify", "HEAD"], cwd).strip()
    except GitError:
        raise GitError("还没有任何提交，先 git commit 一次吧")


def commit_meta(sha: str, cwd: str = ".") -> Tuple[str, str, str]:
    """返回 (完整 sha, 一行标题, "YYYY-MM-DD HH:MM:SS +0800")。"""
    out = _run(["show", "-s", "--format=%H%x1f%s%x1f%ci", sha], cwd).strip()
    parts = out.split("\x1f")
    if len(parts) < 3:
        raise GitError("读不出提交信息：%s" % sha)
    return parts[0], parts[1], parts[2]


def commit_stats(sha: str, cwd: str = ".") -> Tuple[int, int, int, List[str]]:
    """返回 (新增行, 删除行, 文件数, 变更文件名列表)。"""
    out = _run(["show", "--numstat", "--format=", sha], cwd)
    insertions = deletions = files = 0
    paths: List[str] = []
    for line in out.splitlines():
        fields = line.split("\t")
        if len(fields) < 3:
            continue
        added, removed, path = fields[0], fields[1], fields[2]
        files += 1
        paths.append(path)
        if added.isdigit():
            insertions += int(added)
        if removed.isdigit():
            deletions += int(removed)
    return insertions, deletions, files, paths


def recent_commits(limit: int = 20, cwd: str = ".") -> List[Tuple[str, str, str]]:
    """按时间正序返回最近的提交 (sha, iso, subject)。"""
    out = _run(["log", "-n", str(limit), "--format=%H%x1f%ci%x1f%s"], cwd)
    rows: List[Tuple[str, str, str]] = []
    for line in out.splitlines():
        parts = line.split("\x1f")
        if len(parts) >= 3:
            rows.append((parts[0], parts[1], parts[2]))
    rows.reverse()
    return rows


NOTE_REF = "haiku"


def add_note(sha: str, message: str, cwd: str = ".") -> None:
    """把诗写进 git notes，`git log --show-notes=haiku` 就能看到。"""
    _run(["notes", "--ref=%s" % NOTE_REF, "add", "-f", "-m", message, sha], cwd)


def hook_path(cwd: str = ".") -> str:
    out = _run(["rev-parse", "--git-path", "hooks/post-commit"], cwd).strip()
    return out


def has_remote(cwd: str = ".") -> bool:
    try:
        return bool(_run(["remote"], cwd).strip())
    except GitError:
        return False
