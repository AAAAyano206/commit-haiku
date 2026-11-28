# commit-haiku 🎋

[![test](https://github.com/AAAAyano206/commit-haiku/actions/workflows/test.yml/badge.svg)](https://github.com/AAAAyano206/commit-haiku/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/AAAAyano206/commit-haiku?label=release&color=ff69b4)](https://github.com/AAAAyano206/commit-haiku/releases)
[![haiku card](https://github.com/AAAAyano206/commit-haiku/actions/workflows/haiku-card.yml/badge.svg)](https://github.com/AAAAyano206/commit-haiku/actions/workflows/haiku-card.yml)

<p align="center"><img src="haiku.svg" alt="最近一次提交写下的三行诗" width="760"></p>

每次 `git commit` 之后，在你的终端里印一首 5 / 7 / 5 的三行诗。

诗不是随机抽的：它看一眼这次提交发生在几点、动了几个文件、加了多少删了多少、
提交信息是什么语气，再从对应的小词库里挑句子。同一个提交永远生成同一首诗，
不需要联网，也不需要模型。

```
🎋 commit-haiku · 2026-11-28 21:12 · 4b8c2d1

   fix: 顺手补了一个洞

   黄昏落下来
   只动了一个文件
   把洞补上了
```

## 安装

```bash
pipx install commit-haiku
# 或者
uv tool install commit-haiku
```

在仓库里跑一次：

```bash
cd 你的仓库
haiku init
```

之后每次提交都会自动写诗。诗集存在 `.haiku/book.json`，建议一起提交进仓库，
这样卡片和诗歌集都能在 GitHub 上看见。

## 命令

| 命令 | 做什么 |
| --- | --- |
| `haiku init` | 建诗集、装 post-commit 钩子（`--no-hook` 只建诗集） |
| `haiku` / `haiku show` | 看 HEAD 的那首诗 |
| `haiku note` | 给 HEAD 补写一首（钩子内部用的就是它） |
| `haiku book` | 打印整本诗集 |
| `haiku book -o POEMS.md` | 导出成 markdown |
| `haiku card -o haiku.svg` | 生成一张 760×340 的诗卡 |
| `haiku json --pretty` | 把诗集原样吐成 json |
| `haiku uninstall` | 卸掉钩子（原来的钩子会放回去） |

全局参数：`--repo PATH` 指定仓库，`--no-color` 关掉颜色。

## 诗是怎么写的

三行分别对应三个问题：

1. **几点了** —— 半夜三点、清晨五点半、下午三点半、黄昏落下来……
2. **改了多少** —— 只动了一个文件 / 改了三两个地方 / 把整个目录翻过 /
   删掉的比写的多 / 写下的比删的多 / 把测试一个个跑……
3. **是什么语气** —— `fix` 会把洞补上，`feat` 让新东西诞生，`docs` 把话说清楚，
   `test` 让测试终于绿，`refactor` 换了个骨架。

选择由提交 sha 决定，所以重跑、换机器、在 CI 里再生成，得到的都是同一首。
`haiku book` 里的每一首都能对上它自己那次提交。

## 诗卡

```bash
haiku card -o haiku.svg
```

760×340 的纸感卡片：日期、第几首、三行诗、红印章。放进 README 就是一张会
随提交慢慢变长的诗集封面：

```markdown
![诗卡](haiku.svg)
```

## GitHub Actions

`.github/workflows/haiku-card.yml` 会在每次 push 后重画诗卡并提交（带 `[skip ci]`，
不会套娃）。因为 `haiku card` 会给还没写诗的 HEAD 补上一首，所以你不需要在 CI 里
装钩子。

## 数据

- `.haiku/book.json`：诗集本体，跟着仓库走。
- 另外会尽力写一条 git note（`git log --show-notes=haiku` 可见），写不进去也不影响。

没有账号、没有网络请求、没有埋点。

## 发版

1. 改 `pyproject.toml` 和包里 `__init__.py` 的版本号，在 `CHANGELOG.md` 顶部补一段 `## v0.2.0`
2. `git tag -a v0.2.0 -m "v0.2.0" && git push origin v0.2.0`
3. `release` 工作流会自动跑测试、构建 wheel/sdist，并按 CHANGELOG 生成中文 Release

要重发已有版本，就在 Actions 里手动跑 `release`、填上 tag——会更新那次 Release 的说明和附件。

## 开发

```bash
git clone git@github.com:AAAAyano206/commit-haiku.git
cd commit-haiku
uv venv --python 3.9 && uv pip install -e . pytest
.venv/bin/python -m pytest -q
```

结构：

```
haiku/
├── git_utils.py   # git 封装：读提交、写 note、找钩子
├── poem.py        # 词库 + 确定性挑选
├── book.py        # 诗集的读写
├── render.py      # 终端排版
├── card.py        # SVG 诗卡
└── cli.py         # 命令行
```

## License

MIT
