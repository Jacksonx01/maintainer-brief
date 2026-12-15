# maintainer-brief

**Generate a weekly maintainer brief (Markdown) for a GitHub repository:
stale issues, pull requests waiting longest, unlabeled issues, and release
cadence — so a maintainer can see in one page what needs attention first.**

**为 GitHub 仓库生成一份每周维护者简报（Markdown）：积压最久的 issue、
等 review 最久的 PR、没打标签的 issue、发版节奏——一页看清这周先处理什么。**

[中文说明](README.zh-CN.md) · [English](#quick-start)

Maintaining a project means the important things are rarely the newest
things. An issue nobody has touched in 48 days, a contributor's PR waiting
four weeks for a first review, a release cadence quietly slipping —
maintainer-brief surfaces exactly those, in a Markdown file you can paste
into an issue, a discussion, or your notes.

- Zero dependencies. Python 3.9+, standard library only.
- Offline mode from a JSON file shaped like GitHub API responses, or fetch
  a public repository directly (optional `GITHUB_TOKEN` for higher limits).
- Reproducible: `--today` pins the reference date, `--json` for automation.

## Quick start

```bash
pip install maintainer-brief   # once published to PyPI
# or from source:
git clone https://github.com/Jacksonx01/maintainer-brief.git
cd maintainer-brief && pip install -e .
```

```bash
# Fetch a public repository
maintainer-brief Jacksonx01/koubo-cues -o brief.md

# Offline, from previously fetched / exported JSON
maintainer-brief --from-json examples/repo.json --today 2026-12-15

# Machine-readable summary for scripts or CI
maintainer-brief Jacksonx01/koubo-cues --json
```

Example output (from `examples/repo.json`, reference date 2026-12-15):

```markdown
# Maintainer brief — Jacksonx01/koubo-cues

## Headline

- Open issues: **4** (2 new in the last 7 days)
- Open pull requests: **3** (1 draft, 2 new in the last 7 days)
- Last release: **v0.1.0** on 2026-12-15 (0 days ago); 2 release(s) in the last 90 days

## Stale issues (no update in >30 days)

- #3 Cue breaks inside a quoted phrase — @mei-dev, idle 48d, opened 56d ago [bug]

## Pull requests waiting longest

- #9 Add --keep protected phrases — @contributor-a, waiting 27d, last update 14d ago [enhancement]
```

## What it reports

| Section | Rule |
|---|---|
| Headline | Open issue/PR counts, drafts, new items in the last 7 days |
| Stale issues | Open, no update in >30 days, oldest first, top 10 |
| PRs waiting longest | Open non-draft PRs by age, top 10 |
| Unlabeled issues | Open issues with no labels, oldest first, top 10 |
| Release cadence | Days since last release, releases in the last 90 days |

## Offline JSON format

`--from-json` accepts the shape of GitHub API responses:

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

PRs returned by the issues endpoint (with a `pull_request` key) are
recognized and not double-counted as issues.

## Limits, plainly

- Fetch mode reads the public API (first 1,000 items per list). Private
  repositories need a token with access; rate limits apply without one.
- "Stale" and "waiting" are date heuristics, not judgments about importance.
- It reports; it never comments, labels, or closes anything.

## Library use

```python
from maintainer_brief import build_brief, render_markdown

brief = build_brief(data_dict)          # GitHub-API-shaped dict
print(render_markdown(brief))
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Real briefs from real repositories
(anonymized as needed) make the best bug reports.

## License

MIT — see [LICENSE](LICENSE).
