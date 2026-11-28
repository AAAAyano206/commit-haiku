import json
import os
import subprocess
from pathlib import Path

import pytest

from haiku import book
from haiku.cli import HOOK_MARKER, main


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        env=dict(os.environ, GIT_CONFIG_NOSYSTEM="1"),
    )
    if check and proc.returncode != 0:
        raise AssertionError("git %s 失败：%s" % (" ".join(args), proc.stderr))
    return proc


def make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "tester")
    (repo / "a.txt").write_text("hello\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "feat: 第一行代码")
    return repo


def test_init_creates_book_and_hook(tmp_path, capsys):
    repo = make_repo(tmp_path)
    assert main(["--repo", str(repo), "init"]) == 0
    out = capsys.readouterr().out
    assert "钩子装好了" in out
    assert book.book_path(str(repo)).endswith(".haiku/book.json")
    assert os.path.exists(book.book_path(str(repo)))

    hook = repo / ".git" / "hooks" / "post-commit"
    assert hook.exists()
    assert HOOK_MARKER in hook.read_text(encoding="utf-8")
    assert os.access(str(hook), os.X_OK)


def test_init_no_hook(tmp_path, capsys):
    repo = make_repo(tmp_path)
    assert main(["--repo", str(repo), "init", "--no-hook"]) == 0
    assert not (repo / ".git" / "hooks" / "post-commit").exists()


def test_init_backfills_head(tmp_path, capsys):
    repo = make_repo(tmp_path)
    assert main(["--repo", str(repo), "init", "--no-hook"]) == 0
    assert "先给 HEAD 补了一首" in capsys.readouterr().out
    assert book.count(str(repo)) == 1


def test_note_writes_a_poem(tmp_path, capsys):
    repo = make_repo(tmp_path)
    main(["--repo", str(repo), "init", "--no-hook"])
    capsys.readouterr()

    assert main(["--repo", str(repo), "note"]) == 0
    out = capsys.readouterr().out
    entry = book.entries(str(repo))[0]
    for line in entry["lines"]:
        assert line in out
    assert [len(line) for line in entry["lines"]] == [5, 7, 5]


def test_show_is_the_default_command(tmp_path, capsys):
    repo = make_repo(tmp_path)
    capsys.readouterr()
    assert main(["--repo", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "commit-haiku" in out
    assert book.count(str(repo)) == 1


def test_book_lists_every_commit(tmp_path, capsys):
    repo = make_repo(tmp_path)
    main(["--repo", str(repo), "init", "--no-hook"])
    assert main(["--repo", str(repo), "note"]) == 0
    (repo / "b.txt").write_text("world\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "fix: 改了第二处")
    assert main(["--repo", str(repo), "note"]) == 0
    capsys.readouterr()

    assert main(["--repo", str(repo), "book"]) == 0
    out = capsys.readouterr().out
    assert "共 2 首" in out
    assert "第一行代码" in out
    assert "改了第二处" in out


def test_book_export_markdown(tmp_path, capsys):
    repo = make_repo(tmp_path)
    main(["--repo", str(repo), "note"])
    target = tmp_path / "book.md"
    assert main(["--repo", str(repo), "book", "-o", str(target)]) == 0
    text = target.read_text(encoding="utf-8")
    assert text.startswith("# commit-haiku 诗集")
    assert book.entries(str(repo))[0]["lines"][0] in text


def test_card_writes_svg(tmp_path, capsys):
    repo = make_repo(tmp_path)
    target = tmp_path / "haiku.svg"
    assert main(["--repo", str(repo), "card", "-o", str(target)]) == 0
    svg = target.read_text(encoding="utf-8")
    assert svg.startswith("<svg")
    assert 'width="760"' in svg and 'height="340"' in svg
    entry = book.entries(str(repo))[0]
    for line in entry["lines"]:
        assert line in svg


def test_json_output(tmp_path, capsys):
    repo = make_repo(tmp_path)
    main(["--repo", str(repo), "note"])
    capsys.readouterr()
    assert main(["--repo", str(repo), "json", "--pretty"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["version"] == 1
    assert len(data["poems"]) == 1


def test_foreign_hook_is_backed_up_and_restored(tmp_path, capsys):
    repo = make_repo(tmp_path)
    hook = repo / ".git" / "hooks" / "post-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    original = "#!/bin/sh\necho 别人的钩子\n"
    hook.write_text(original, encoding="utf-8")
    os.chmod(str(hook), 0o755)

    assert main(["--repo", str(repo), "init"]) == 0
    assert (repo / ".git" / "hooks" / "post-commit.bak").exists()
    assert HOOK_MARKER in hook.read_text(encoding="utf-8")

    assert main(["--repo", str(repo), "uninstall"]) == 0
    assert hook.read_text(encoding="utf-8") == original


def test_uninstall_keeps_foreign_hook(tmp_path, capsys):
    repo = make_repo(tmp_path)
    hook = repo / ".git" / "hooks" / "post-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")

    assert main(["--repo", str(repo), "uninstall"]) == 0
    assert "没动它" in capsys.readouterr().out
    assert hook.exists()


def test_not_a_repository(tmp_path, capsys):
    plain = tmp_path / "plain"
    plain.mkdir()
    assert main(["--repo", str(plain), "show"]) == 2
    assert "git 仓库" in capsys.readouterr().err


def test_version(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert "commit-haiku 0.1.0" in capsys.readouterr().out
