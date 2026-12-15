# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-15

### Added

- `maintainer-brief owner/name`: fetch a public repository from the GitHub
  API (optional `GITHUB_TOKEN`) and print a weekly Markdown brief.
- `maintainer-brief --from-json FILE`: offline mode over GitHub-API-shaped
  JSON, with `--today` for reproducible output and `--json` for automation.
- Brief sections: headline counts, stale issues (>30 days idle), PRs waiting
  longest (non-draft), unlabeled open issues, release cadence.
- Library API: `build_brief`, `render_markdown`, `render_json`, `summarize`.
- English and Chinese READMEs, example fixture, zero-dependency test suite.
