"""760×340 的纸感小卡，三行诗就在正中间。"""

from __future__ import annotations

import os
import unicodedata
from typing import Dict, List, Sequence

CARD_WIDTH = 760
CARD_HEIGHT = 340
FONT = (
    "PingFang SC, Hiragino Sans GB, Noto Sans CJK SC, "
    "Source Han Sans SC, Microsoft YaHei, sans-serif"
)
MONO = "SFMono-Regular, Menlo, Consolas, DejaVu Sans Mono, monospace"


def _esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _width(text: str) -> int:
    total = 0
    for char in str(text):
        total += 2 if unicodedata.east_asian_width(char) in "WF" else 1
    return total


def _fit(text: str, limit: int) -> str:
    text = " ".join(str(text).split())
    if _width(text) <= limit:
        return text
    out: List[str] = []
    used = 0
    for char in text:
        step = 2 if unicodedata.east_asian_width(char) in "WF" else 1
        if used + step > limit - 1:
            break
        out.append(char)
        used += step
    return "".join(out) + "…"


def build_svg(repo_name: str, entry: Dict[str, object], total: int) -> str:
    lines = [str(line) for line in (entry.get("lines") or [])][:3]
    while len(lines) < 3:
        lines.append("")

    date = str(entry.get("iso", ""))[:10]
    short = str(entry.get("short", ""))
    subject = _fit(str(entry.get("subject", "")), 62)
    name = _fit(repo_name, 26)
    count_text = "第 %d 首" % total if total > 0 else ""

    parts: List[str] = []
    parts.append(
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 %d %d" role="img" aria-label="commit-haiku 诗卡">'
        % (CARD_WIDTH, CARD_HEIGHT, CARD_WIDTH, CARD_HEIGHT)
    )
    parts.append(
        "<defs>"
        '<linearGradient id="paper" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#fbf7ee"/>'
        '<stop offset="0.6" stop-color="#f6efe1"/>'
        '<stop offset="1" stop-color="#efe6d4"/>'
        "</linearGradient>"
        '<radialGradient id="glow" cx="0.5" cy="0.1" r="0.8">'
        '<stop offset="0" stop-color="#ffffff" stop-opacity="0.65"/>'
        '<stop offset="1" stop-color="#ffffff" stop-opacity="0"/>'
        "</radialGradient>"
        "</defs>"
    )
    parts.append('<rect width="760" height="340" fill="url(#paper)"/>')
    parts.append('<rect width="760" height="340" fill="url(#glow)"/>')
    parts.append(
        '<rect x="0.5" y="0.5" width="759" height="339" rx="16" fill="none" '
        'stroke="#e3d7c1" stroke-width="1"/>'
    )

    # 页眉
    parts.append(
        '<text x="56" y="54" font-family="%s" font-size="12" letter-spacing="3" '
        'fill="#a89a7f">commit-haiku</text>' % MONO
    )
    parts.append(
        '<text x="704" y="54" text-anchor="end" font-family="%s" font-size="12" '
        'letter-spacing="1" fill="#a89a7f">%s%s</text>'
        % (MONO, _esc(date), ("  ·  " + count_text) if count_text else "")
    )
    parts.append('<line x1="56" y1="76" x2="704" y2="76" stroke="#e2d6bf" stroke-width="1"/>')

    # 三行诗
    for index, line in enumerate(lines):
        parts.append(
            '<text x="380" y="%d" text-anchor="middle" font-family="%s" '
            'font-size="30" letter-spacing="2" fill="#2b2620">%s</text>'
            % (150 + index * 48, FONT, _esc(line))
        )

    # 印章
    parts.append('<g transform="rotate(-6 683 282)">')
    parts.append(
        '<rect x="660" y="258" width="46" height="46" rx="7" fill="#b23a2e" opacity="0.9"/>'
    )
    parts.append(
        '<text x="683" y="291" text-anchor="middle" font-family="%s" font-size="24" '
        'fill="#f9f3e6">俳</text>' % FONT
    )
    parts.append("</g>")

    # 页脚
    parts.append(
        '<text x="56" y="312" font-family="%s" font-size="12" fill="#8d8068">%s</text>'
        % (MONO, _esc(subject))
    )
    parts.append(
        '<text x="704" y="312" text-anchor="end" font-family="%s" font-size="12" '
        'fill="#8d8068">%s · %s</text>' % (MONO, _esc(name), _esc(short))
    )

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def write_card(path: str, repo_name: str, entry: Dict[str, object], total: int) -> str:
    directory = os.path.dirname(os.path.abspath(path))
    if directory:
        os.makedirs(directory, exist_ok=True)
    svg = build_svg(repo_name, entry, total)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(svg)
    return path
