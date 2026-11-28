"""把一次提交揉成一首 5 / 7 / 5 的三行诗。

规则刻意做得朴素：不调用任何模型，只从这次提交的时间、规模、文件和
提交信息里挑词，再用 sha 做种子做确定性选择。同一个提交永远得到同一
首诗，所以在任何机器上重新生成都一致。
"""

from __future__ import annotations

import hashlib
import re
from typing import Dict, List, Sequence, Tuple

LINE_LENGTHS = (5, 7, 5)

# 第一行：按提交发生的时间挑一句（都是 5 个字）。
TIME_LINES: Dict[str, Sequence[str]] = {
    "night": ["半夜三点钟", "路灯还亮着", "梦做到一半", "夜里下起雨"],
    "dawn": ["清晨五点半", "鸟叫第一声", "雾气还没散"],
    "morning": ["上午的日光", "咖啡还热着", "窗外的风停"],
    "afternoon": ["下午三点半", "阳光斜进来", "影子变短了"],
    "evening": ["黄昏落下来", "灯开到很晚", "风从窗缝来"],
}

# 第二行：按这次提交的规模挑一句（都是 7 个字）。
SIZE_LINES: Dict[str, Sequence[str]] = {
    "single": ["只动了一个文件", "一行一行又一行", "改了小小的一处"],
    "few": ["改了三两个地方", "改了几个小地方", "把几处都翻新了"],
    "many": ["把整个目录翻过", "一路改到天快亮", "文件堆成了小山"],
    "delete": ["删掉的比写的多", "把旧东西都删了", "删得比写下的多"],
    "add": ["写下的比删的多", "一行一行堆起来", "往里加了新东西"],
    "test": ["把测试一个个跑", "测试跑了一整晚", "又把测试改绿了"],
}

# 第三行：按提交信息里的语气挑一句（都是 5 个字）。
CLOSING_LINES: Dict[str, Sequence[str]] = {
    "fix": ["把洞补上了", "针脚缝好了", "线头藏好了"],
    "feat": ["新东西诞生", "又多一块砖", "森林添一棵"],
    "docs": ["把话说清楚", "字排成了行", "给后来的人"],
    "test": ["测试终于绿", "绿灯一盏盏", "放心睡一觉"],
    "refactor": ["换了个骨架", "屋子重排过", "骨头重新摆"],
    "perf": ["跑得快了些", "风一样地过", "脚步轻下来"],
    "other": ["世界安静了", "就这样也好", "这首诗写完", "然后关灯了"],
}


def hour_of(iso: str) -> int:
    """从 "2026-11-28 18:08:16 +0800" 里取出小时。"""
    match = re.match(r"\d{4}-\d{2}-\d{2}[ T](\d{2}):", iso)
    return int(match.group(1)) if match else 12


def time_bucket(hour: int) -> str:
    if 0 <= hour < 5:
        return "night"
    if 5 <= hour < 8:
        return "dawn"
    if 8 <= hour < 12:
        return "morning"
    if 12 <= hour < 18:
        return "afternoon"
    return "evening"


def classify(subject: str) -> str:
    """把提交信息归到一种语气。"""
    lowered = subject.lower()
    words = set(re.findall(r"[a-z]+", lowered))

    if words & {"test", "tests", "spec", "specs"} or "测试" in subject:
        return "test"
    if words & {"fix", "fixes", "fixed", "bug", "bugs", "hotfix"} or "修" in subject:
        return "fix"
    if words & {"doc", "docs", "readme", "comment"} or any(
        key in subject for key in ("文档", "注释", "说明")
    ):
        return "docs"
    if words & {"perf", "speed", "opt", "optimize"} or any(
        key in subject for key in ("优化", "加速", "性能")
    ):
        return "perf"
    if words & {"refactor", "clean", "cleanup", "rename", "move"} or any(
        key in subject for key in ("重构", "整理", "清理", "重命名")
    ):
        return "refactor"
    if words & {"feat", "feature", "add", "new", "implement"} or any(
        key in subject for key in ("新增", "添加", "实现")
    ):
        return "feat"
    return "other"


def size_bucket(insertions: int, deletions: int, files: int, paths: Sequence[str]) -> str:
    if any(re.search(r"(^|/)tests?/|(^|/)test_|_test\.", str(path)) for path in paths):
        return "test"
    if files <= 1 and deletions > insertions * 2:
        return "delete"
    if insertions > deletions * 3 and files <= 2:
        return "add"
    if files <= 1:
        return "single"
    if files <= 4:
        return "few"
    return "many"


def _pick(options: Sequence[str], seed: str, slot: str) -> str:
    digest = hashlib.sha256(("%s|%s" % (seed, slot)).encode("utf-8")).digest()
    return options[int.from_bytes(digest[:2], "big") % len(options)]


def generate(
    sha: str,
    subject: str,
    iso: str,
    insertions: int = 0,
    deletions: int = 0,
    files: int = 0,
    paths: Sequence[str] = (),
) -> List[str]:
    """生成三行诗，返回 ["5 字", "7 字", "5 字"]。"""
    first = _pick(TIME_LINES[time_bucket(hour_of(iso))], sha, "line-1")
    second = _pick(
        SIZE_LINES[size_bucket(insertions, deletions, files, paths)], sha, "line-2"
    )
    third = _pick(CLOSING_LINES[classify(subject)], sha, "line-3")
    return [first, second, third]


def check(lines: Sequence[str]) -> bool:
    return [len(line) for line in lines] == list(LINE_LENGTHS)
