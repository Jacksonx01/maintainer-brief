"""Command line interface for maintainer-brief."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

from . import __version__
from .core import build_brief, parse_date, render_json, render_markdown

API_ROOT = "https://api.github.com"


class FetchError(RuntimeError):
    pass


def _get_json(url: str, token: str | None):
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": f"maintainer-brief/{__version__}",
        **({"Authorization": f"Bearer {token}"} if token else {}),
    })
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 429):
            raise FetchError(
                "GitHub API rate limit hit (or access denied). "
                "Set GITHUB_TOKEN to a personal access token to raise the "
                "limit, or use --from-json with previously fetched data."
            ) from exc
        if exc.code == 404:
            raise FetchError(f"not found: {url} "
                             "(check the owner/name spelling)") from exc
        raise FetchError(f"GitHub API error {exc.code} for {url}") from exc
    except urllib.error.URLError as exc:
        raise FetchError(f"network error fetching {url}: {exc.reason}") from exc


def _get_paginated(url: str, token: str | None, max_pages: int = 10) -> list:
    items: list = []
    for page in range(1, max_pages + 1):
        sep = "&" if "?" in url else "?"
        batch = _get_json(f"{url}{sep}per_page=100&page={page}", token)
        if not isinstance(batch, list) or not batch:
            break
        items.extend(batch)
        if len(batch) < 100:
            break
    return items


def fetch_repo(repo: str, token: str | None = None) -> dict:
    """Fetch issues/pulls/releases for ``owner/name`` from the public API."""
    if repo.count("/") != 1 or not all(repo.split("/")):
        raise FetchError(f"expected owner/name, got {repo!r}")
    base = f"{API_ROOT}/repos/{repo}"
    return {
        "repo": repo,
        "issues": _get_paginated(f"{base}/issues?state=all", token),
        "pulls": _get_paginated(f"{base}/pulls?state=all", token),
        "releases": _get_paginated(f"{base}/releases", token),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="maintainer-brief",
        description="Generate a weekly maintainer brief (Markdown) for a "
                    "GitHub repository: stale issues, PRs waiting longest, "
                    "unlabeled issues, and release cadence.")
    parser.add_argument("--version", action="version",
                        version=f"maintainer-brief {__version__}")
    parser.add_argument("repo", nargs="?",
                        help="owner/name to fetch from the public GitHub API")
    parser.add_argument("--from-json", metavar="FILE",
                        help="offline mode: read GitHub-API-shaped JSON "
                             "from FILE (or - for stdin) instead of fetching")
    parser.add_argument("--today", metavar="YYYY-MM-DD",
                        help="reference date (default: today); makes "
                             "output reproducible")
    parser.add_argument("--json", action="store_true",
                        help="output a machine-readable JSON summary")
    parser.add_argument("-o", "--output", help="write to FILE instead of stdout")
    args = parser.parse_args(argv)

    if bool(args.repo) == bool(args.from_json):
        parser.error("give exactly one of: owner/name, or --from-json FILE")

    today = date.today()
    if args.today:
        parsed = parse_date(args.today)
        if parsed is None:
            parser.error(f"invalid --today date: {args.today!r}")
        today = parsed

    try:
        if args.from_json:
            text = (sys.stdin.read() if args.from_json == "-"
                    else Path(args.from_json).read_text(encoding="utf-8-sig"))
            data = json.loads(text)
            if not isinstance(data, dict):
                raise FetchError("input JSON must be an object with "
                                 "repo/issues/pulls/releases keys")
        else:
            data = fetch_repo(args.repo,
                              token=os.environ.get("GITHUB_TOKEN") or None)
    except (FetchError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    brief = build_brief(data, today=today)
    output = render_json(brief) if args.json else render_markdown(brief)
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"wrote brief for {brief.repo} to {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
