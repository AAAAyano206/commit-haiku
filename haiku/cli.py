"""haiku 命令行：init / note / show / book / card / json / uninstall。"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Dict, List, Optional

from . import __version__, book, card, git_utils, render

HOOK_MARKER = "commit-haiku post-commit hook"

HOOK_SNIPPET = """#!/bin/sh
# {marker}
# 每次提交之后，给这次提交写一首三行诗，顺便印在终端上。
# 想临时关掉：HAIKU_DISABLE=1 git commit ...
[ -n "$HAIKU_DISABLE" ] && exit 0
command -v haiku >/dev/null 2>&1 || exit 0
haiku note || true
""".format(marker=HOOK_MARKER)


def _common() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument(
        "--repo",
        default=argparse.SUPPRESS,
        help="git 仓库路径（默认当前目录）",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        default=argparse.SUPPRESS,
        help="不要颜色",
    )
    return parser


def build_parser() -> argparse.ArgumentParser:
    common = _common()
    parser = argparse.ArgumentParser(
        prog="haiku",
        description="每次提交，给代码留一首三行诗。",
        parents=[common],
    )
    parser.add_argument(
        "--version", action="version", version="commit-haiku " + __version__
    )
    subparsers = parser.add_subparsers(dest="command")

    init = subparsers.add_parser("init", parents=[common], help="在仓库里初始化（可装钩子）")
    init.add_argument("--no-hook", action="store_true", help="只建诗集，不装钩子")

    subparsers.add_parser("note", parents=[common], help="给 HEAD 写一首诗（钩子用这个）")
    subparsers.add_parser("show", parents=[common], help="看看 HEAD 的那首（默认命令）")

    book_parser = subparsers.add_parser("book", parents=[common], help="打印整本诗集")
    book_parser.add_argument("-o", "--output", help="导出成 markdown 文件")

    card_parser = subparsers.add_parser("card", parents=[common], help="生成一张诗卡 SVG")
    card_parser.add_argument("-o", "--output", default="haiku.svg", help="输出路径")

    json_parser = subparsers.add_parser("json", parents=[common], help="把诗集原样吐成 json")
    json_parser.add_argument("--pretty", action="store_true", help="缩进一下")

    subparsers.add_parser("uninstall", parents=[common], help="把钩子卸掉")
    return parser


def _root(args: argparse.Namespace) -> str:
    return git_utils.repo_root(getattr(args, "repo", "."))


def _relative(path: str) -> str:
    try:
        return os.path.relpath(path)
    except ValueError:
        return path


def _hook_file(root: str) -> str:
    path = git_utils.hook_path(root)
    if not os.path.isabs(path):
        path = os.path.join(root, path)
    return path


def install_hook(root: str) -> str:
    path = _hook_file(root)
    os.makedirs(os.path.dirname(path), exist_ok=True)

    if os.path.exists(path):
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            current = handle.read()
        if HOOK_MARKER in current:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(HOOK_SNIPPET)
            os.chmod(path, 0o755)
            return "钩子已更新：%s" % _relative(path)
        backup = path + ".bak"
        with open(backup, "w", encoding="utf-8") as handle:
            handle.write(current)
        os.chmod(backup, 0o755)

    with open(path, "w", encoding="utf-8") as handle:
        handle.write(HOOK_SNIPPET)
    os.chmod(path, 0o755)
    return "钩子装好了：%s" % _relative(path)


def remove_hook(root: str) -> str:
    path = _hook_file(root)
    if not os.path.exists(path):
        return "没有钩子需要卸"
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        current = handle.read()
    if HOOK_MARKER not in current:
        return "那不是我们的钩子，没动它"
    os.unlink(path)
    backup = path + ".bak"
    if os.path.exists(backup):
        os.replace(backup, path)
        return "钩子卸掉了，原来的钩子放回去了"
    return "钩子卸掉了"


def _head_entry(root: str) -> Dict[str, object]:
    sha = git_utils.head_sha(root)
    full, subject, iso = git_utils.commit_meta(sha, root)
    insertions, deletions, files, paths = git_utils.commit_stats(full, root)
    return book.ensure(root, full, subject, iso, insertions, deletions, files, paths)


def cmd_init(args: argparse.Namespace, color: bool) -> int:
    root = _root(args)
    book.save(root, book.load(root))
    print("诗集建好了：%s" % _relative(book.book_path(root)))
    try:
        entry = _head_entry(root)
        print("先给 HEAD 补了一首：%s" % entry["lines"][0])
    except git_utils.GitError:
        pass
    if not getattr(args, "no_hook", False):
        print(install_hook(root))
        print("以后每次提交，都会在上面印一首诗 (=ↀωↀ=)✧")
    else:
        print("没有装钩子，之后可以手动跑 `haiku note`")
    return 0


def cmd_note(args: argparse.Namespace, color: bool) -> int:
    root = _root(args)
    entry = _head_entry(root)
    try:
        git_utils.add_note(str(entry.get("sha", "")), "\n".join(render.poem_lines(entry)), root)
    except git_utils.GitError:
        pass
    print(render.format_poem(entry, color))
    return 0


def cmd_show(args: argparse.Namespace, color: bool) -> int:
    root = _root(args)
    entry = _head_entry(root)
    print(render.format_poem(entry, color))
    return 0


def cmd_book(args: argparse.Namespace, color: bool) -> int:
    root = _root(args)
    entries = book.entries(root)
    output = getattr(args, "output", None)
    if output:
        text = render.book_markdown(entries)
        directory = os.path.dirname(os.path.abspath(output))
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(output, "w", encoding="utf-8") as handle:
            handle.write(text)
        print("诗集导出到：%s" % _relative(output))
        return 0
    print(render.format_book(entries, color), end="")
    return 0


def cmd_card(args: argparse.Namespace, color: bool) -> int:
    root = _root(args)
    entry = _head_entry(root)
    total = book.count(root)
    name = os.path.basename(os.path.abspath(root))
    path = card.write_card(getattr(args, "output", "haiku.svg"), name, entry, total)
    print("诗卡写好了：%s" % _relative(path))
    return 0


def cmd_json(args: argparse.Namespace, color: bool) -> int:
    root = _root(args)
    data = book.load(root)
    indent = 2 if getattr(args, "pretty", False) else None
    print(json.dumps(data, ensure_ascii=False, indent=indent))
    return 0


def cmd_uninstall(args: argparse.Namespace, color: bool) -> int:
    root = _root(args)
    print(remove_hook(root))
    return 0


COMMANDS = {
    "init": cmd_init,
    "note": cmd_note,
    "show": cmd_show,
    "book": cmd_book,
    "card": cmd_card,
    "json": cmd_json,
    "uninstall": cmd_uninstall,
}


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = getattr(args, "command", None) or "show"
    color = (not getattr(args, "no_color", False)) and render.supports_color()
    try:
        return COMMANDS[command](args, color)
    except git_utils.GitError as exc:
        print("haiku: %s" % exc, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
