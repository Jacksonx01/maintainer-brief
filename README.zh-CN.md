# maintainer-brief

**为 GitHub 仓库生成一份每周维护者简报（Markdown）：积压最久的 issue、
等 review 最久的 PR、没打标签的 issue、发版节奏——一页看清这周先处理什么。**

**Generate a weekly maintainer brief (Markdown) for a GitHub repository:
stale issues, pull requests waiting longest, unlabeled issues, and release
cadence — so a maintainer can see in one page what needs attention first.**

[English](README.md) · [中文](#快速开始)

维护一个项目，最重要的事往往不是最新的事：一个 48 天没人动的 issue、
一个贡献者的 PR 等了四周还没人 review、发版节奏悄悄变慢——
maintainer-brief 把这些挑出来，生成一份可以贴进 issue、discussion
或自己笔记的 Markdown 简报。

- 零依赖，Python 3.9+，只用标准库
- 离线模式读 GitHub API 形状的 JSON 文件；也可以直接拉公开仓库
  （可选 `GITHUB_TOKEN` 提高限额）
- 可复现：`--today` 固定参考日期，`--json` 给脚本和 CI 用

## 快速开始

```bash
pip install maintainer-brief   # 发布到 PyPI 后
# 或从源码：
git clone https://github.com/Jacksonx01/maintainer-brief.git
cd maintainer-brief && pip install -e .
```

```bash
# 拉一个公开仓库
maintainer-brief Jacksonx01/koubo-cues -o brief.md

# 离线模式：读之前抓取/导出的 JSON
maintainer-brief --from-json examples/repo.json --today 2026-12-15

# 机器可读的 JSON 摘要
maintainer-brief Jacksonx01/koubo-cues --json
```

示例输出（来自 `examples/repo.json`，参考日期 2026-12-15）：

```markdown
# Maintainer brief — Jacksonx01/koubo-cues

## Headline

- Open issues: **4** (2 new in the last 7 days)
- Open pull requests: **3** (1 draft, 2 new in the last 7 days)
- Last release: **v0.1.0** on 2026-12-15 (0 days ago); 2 release(s) in the last 90 days

## Stale issues (no update in >30 days)

- #3 Cue breaks inside a quoted phrase — @mei-dev, idle 48d, opened 56d ago [bug]
```

## 报告内容

| 板块 | 规则 |
|---|---|
| Headline | open 的 issue/PR 数、draft 数、最近 7 天新增 |
| Stale issues | open 且超过 30 天没更新，最久的在前，最多 10 条 |
| PRs waiting longest | open 的非 draft PR 按等待时长排序，最多 10 条 |
| Unlabeled issues | 没打标签的 open issue，最久的在前，最多 10 条 |
| Release cadence | 距上次发版天数、最近 90 天发版次数 |

## 离线 JSON 格式

`--from-json` 接受 GitHub API 响应形状的数据：

```json
{
  "repo": "owner/name",
  "issues": [{"number": 3, "title": "...", "state": "open",
              "created_at": "2026-10-20T09:12:00Z",
              "updated_at": "2026-10-28T14:03:00Z",
              "user": {"login": "mei-dev"},
              "labels": [{"name": "bug"}]}],
  "pulls": [],
  "releases": [{"tag_name": "v0.1.0", "draft": false,
                "published_at": "2026-12-15T08:30:00Z"}]
}
```

issues 接口里混入的 PR（带 `pull_request` 字段）会被识别，不会重复计入 issue。

## 边界，说清楚

- 拉取模式读公开 API（每类最多前 1000 条）。私有仓库需要有权限的 token；
  没 token 时受 GitHub 限流。
- 「积压」「等待」是按日期的启发式，不代表重要程度。
- 它只报告，绝不评论、打标签或关闭任何东西。

## 作为库使用

```python
from maintainer_brief import build_brief, render_markdown

brief = build_brief(data_dict)          # GitHub API 形状的 dict
print(render_markdown(brief))
```

## 贡献与许可证

见 [CONTRIBUTING.md](CONTRIBUTING.md)。MIT 许可证，见 [LICENSE](LICENSE)。
