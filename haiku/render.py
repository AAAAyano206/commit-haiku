"""终端里那点颜色和排版。"""

from __future__ import annotations

import os
import sys
from typing import Dict, List, Sequence, TextIO

RESET = "\033[0m"
DIM = "\033[2m"
BOLD = "\033[1m"
ACCENT = "\033[38;5;175m"


def supports_color(stream: TextIO = sys.stdout) -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    try:
        return bool(stream.isatty())
    except Exception:
        return False


def paint(text: str, code: str, enabled: bool) -> str:
    if not enabled:
        return text
    return "%s%s%s" % (code, text, RESET)


def _header(entry: Dict[str, object], color: bool) -> str:
    iso = str(entry.get("iso", ""))[:16]
    short = str(entry.get("short", ""))
    return paint("🎋 commit-haiku · %s · %s" % (iso, short), DIM, color)


def poem_lines(entry: Dict[str, object]) -> List[str]:
    lines = entry.get("lines") or []
    return [str(line) for line in lines][:3]


def format_poem(entry: Dict[str, object], color: bool = False, indent: str = "   ") -> str:
    rows = [_header(entry, color), ""]
    subject = str(entry.get("subject", "")).strip()
    if subject:
        rows.append(indent + paint(subject, DIM, color))
        rows.append("")
    for line in poem_lines(entry):
        rows.append(indent + paint(line, BOLD, color))
    return "\n".join(rows)


def format_book(entries: Sequence[Dict[str, object]], color: bool = False) -> str:
    if not entries:
        return "诗集还是空的，先去提交点什么吧 ฅ(・ω・ฅ)"
    rows = [paint("🎋 诗集 · 共 %d 首" % len(entries), BOLD, color), ""]
    for entry in entries:
        iso = str(entry.get("iso", ""))[:10]
        short = str(entry.get("short", ""))
        subject = str(entry.get("subject", "")).strip()
        rows.append("  " + paint(iso, DIM, color) + "  " + paint(short, ACCENT, color) + "  " + subject)
        for line in poem_lines(entry):
            rows.append("      " + paint(line, BOLD, color))
        rows.append("")
    return "\n".join(rows).rstrip() + "\n"


def book_markdown(entries: Sequence[Dict[str, object]]) -> str:
    rows = ["# commit-haiku 诗集", ""]
    rows.append("共 %d 首。" % len(entries))
    rows.append("")
    for entry in entries:
        iso = str(entry.get("iso", ""))[:10]
        short = str(entry.get("short", ""))
        subject = str(entry.get("subject", "")).strip()
        rows.append("## %s · %s" % (iso, short))
        rows.append("")
        for line in poem_lines(entry):
            rows.append("> " + line + "  ")
        rows.append("")
        if subject:
            rows.append("*%s*" % subject.replace("*", "\\*"))
            rows.append("")
    return "\n".join(rows).rstrip() + "\n"
