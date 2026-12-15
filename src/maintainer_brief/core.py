"""Core logic for maintainer-brief: turn repo data into a weekly brief.

Input is shaped like GitHub API responses. All computation is pure and
offline; fetching lives in :mod:`maintainer_brief.cli`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, datetime, timezone

__all__ = [
    "Brief",
    "build_brief",
    "parse_date",
    "render_json",
    "render_markdown",
    "summarize",
]

STALE_DAYS = 30
NEW_DAYS = 7
CADENCE_DAYS = 90
TOP_N = 10


def parse_date(value) -> date | None:
    """Parse an ISO date/datetime string (GitHub style) into a date."""
    if not value:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    text = str(value).strip()
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        pass
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc)
    return dt.date()


def _labels(item: dict) -> list[str]:
    out = []
    for lab in item.get("labels") or []:
        if isinstance(lab, dict):
            name = lab.get("name")
            if name:
                out.append(str(name))
        elif lab:
            out.append(str(lab))
    return out


def _login(item: dict) -> str:
    user = item.get("user") or {}
    if isinstance(user, dict):
        return str(user.get("login") or "unknown")
    return str(user or "unknown")


def _is_open(item: dict) -> bool:
    return str(item.get("state") or "open").lower() == "open"


def _is_pull(item: dict) -> bool:
    # GitHub's issues endpoint marks PRs with a "pull_request" key.
    return "pull_request" in item


@dataclass
class Entry:
    number: int | None
    title: str
    author: str
    created: date | None
    updated: date | None
    labels: list[str] = field(default_factory=list)
    draft: bool = False
    age_days: int | None = None        # since created, vs today
    idle_days: int | None = None       # since updated, vs today


def _entry(item: dict, today: date) -> Entry:
    created = parse_date(item.get("created_at"))
    updated = parse_date(item.get("updated_at")) or created
    return Entry(
        number=item.get("number"),
        title=str(item.get("title") or "(untitled)"),
        author=_login(item),
        created=created,
        updated=updated,
        labels=_labels(item),
        draft=bool(item.get("draft")),
        age_days=(today - created).days if created else None,
        idle_days=(today - updated).days if updated else None,
    )


@dataclass
class Brief:
    repo: str
    today: date
    open_issues: int
    open_pulls: int
    draft_pulls: int
    stale_issues: list[Entry]
    waiting_pulls: list[Entry]
    unlabeled_issues: list[Entry]
    new_issues_7d: int
    new_pulls_7d: int
    last_release: dict | None
    days_since_release: int | None
    releases_90d: int


def build_brief(data: dict, today: date | None = None) -> Brief:
    """Compute the brief from GitHub-API-shaped *data*.

    ``data`` keys: ``repo`` (``"owner/name"``), ``issues``, ``pulls``,
    ``releases``. Issues that are actually pull requests (``pull_request``
    key present) are excluded from issue counts.
    """
    today = today or date.today()
    repo = str(data.get("repo") or "unknown/unknown")

    raw_issues = [i for i in (data.get("issues") or []) if not _is_pull(i)]
    raw_pulls = list(data.get("pulls") or [])
    # If pulls were not supplied separately, recover them from issues.
    if not raw_pulls:
        raw_pulls = [i for i in (data.get("issues") or []) if _is_pull(i)]

    open_issues = [_entry(i, today) for i in raw_issues if _is_open(i)]
    open_pulls = [_entry(p, today) for p in raw_pulls if _is_open(p)]

    stale = sorted(
        (e for e in open_issues
         if e.idle_days is not None and e.idle_days > STALE_DAYS),
        key=lambda e: e.updated or today,
    )[:TOP_N]

    waiting = sorted(
        (e for e in open_pulls if not e.draft),
        key=lambda e: e.created or today,
    )[:TOP_N]

    unlabeled = sorted(
        (e for e in open_issues if not e.labels),
        key=lambda e: e.created or today,
    )[:TOP_N]

    def new_in_window(items: list[dict]) -> int:
        count = 0
        for item in items:
            created = parse_date(item.get("created_at"))
            if created and 0 <= (today - created).days < NEW_DAYS:
                count += 1
        return count

    releases = []
    for rel in data.get("releases") or []:
        if rel.get("draft"):
            continue
        when = parse_date(rel.get("published_at") or rel.get("created_at"))
        if when:
            releases.append((when, rel))
    releases.sort(key=lambda pair: pair[0], reverse=True)

    last_release = None
    days_since = None
    if releases:
        when, rel = releases[0]
        last_release = {
            "tag": str(rel.get("tag_name") or rel.get("name") or "?"),
            "date": when.isoformat(),
        }
        days_since = (today - when).days
    releases_90d = sum(
        1 for when, _ in releases if 0 <= (today - when).days <= CADENCE_DAYS
    )

    return Brief(
        repo=repo,
        today=today,
        open_issues=len(open_issues),
        open_pulls=len(open_pulls),
        draft_pulls=sum(1 for e in open_pulls if e.draft),
        stale_issues=stale,
        waiting_pulls=waiting,
        unlabeled_issues=unlabeled,
        new_issues_7d=new_in_window(raw_issues),
        new_pulls_7d=new_in_window(raw_pulls),
        last_release=last_release,
        days_since_release=days_since,
        releases_90d=releases_90d,
    )


def summarize(brief: Brief) -> dict:
    """Machine-readable summary of a brief."""
    def rows(entries: list[Entry]) -> list[dict]:
        return [
            {
                "number": e.number,
                "title": e.title,
                "author": e.author,
                "age_days": e.age_days,
                "idle_days": e.idle_days,
                "labels": e.labels,
            }
            for e in entries
        ]

    return {
        "repo": brief.repo,
        "today": brief.today.isoformat(),
        "open_issues": brief.open_issues,
        "open_pulls": brief.open_pulls,
        "draft_pulls": brief.draft_pulls,
        "new_issues_7d": brief.new_issues_7d,
        "new_pulls_7d": brief.new_pulls_7d,
        "stale_issues": rows(brief.stale_issues),
        "waiting_pulls": rows(brief.waiting_pulls),
        "unlabeled_issues": rows(brief.unlabeled_issues),
        "last_release": brief.last_release,
        "days_since_release": brief.days_since_release,
        "releases_90d": brief.releases_90d,
    }


def render_json(brief: Brief) -> str:
    return json.dumps(summarize(brief), ensure_ascii=False, indent=2) + "\n"


def _line(entry: Entry, detail: str) -> str:
    num = f"#{entry.number}" if entry.number is not None else "#?"
    labels = f" [{', '.join(entry.labels)}]" if entry.labels else ""
    return f"- {num} {entry.title} — @{entry.author}, {detail}{labels}"


def render_markdown(brief: Brief) -> str:
    lines: list[str] = []
    lines.append(f"# Maintainer brief — {brief.repo}")
    lines.append("")
    lines.append(f"_Week of {brief.today.isoformat()} · generated by maintainer-brief_")
    lines.append("")
    lines.append("## Headline")
    lines.append("")
    lines.append(f"- Open issues: **{brief.open_issues}** "
                 f"({brief.new_issues_7d} new in the last {NEW_DAYS} days)")
    lines.append(f"- Open pull requests: **{brief.open_pulls}** "
                 f"({brief.draft_pulls} draft, "
                 f"{brief.new_pulls_7d} new in the last {NEW_DAYS} days)")
    if brief.last_release:
        lines.append(
            f"- Last release: **{brief.last_release['tag']}** on "
            f"{brief.last_release['date']} "
            f"({brief.days_since_release} days ago); "
            f"{brief.releases_90d} release(s) in the last {CADENCE_DAYS} days")
    else:
        lines.append("- Last release: none found")
    lines.append("")

    lines.append(f"## Stale issues (no update in >{STALE_DAYS} days)")
    lines.append("")
    if brief.stale_issues:
        for e in brief.stale_issues:
            lines.append(_line(e, f"idle {e.idle_days}d, opened {e.age_days}d ago"))
    else:
        lines.append("None. 🎉")
    lines.append("")

    lines.append("## Pull requests waiting longest")
    lines.append("")
    if brief.waiting_pulls:
        for e in brief.waiting_pulls:
            lines.append(_line(e, f"waiting {e.age_days}d, last update {e.idle_days}d ago"))
    else:
        lines.append("None waiting.")
    lines.append("")

    lines.append("## Unlabeled open issues")
    lines.append("")
    if brief.unlabeled_issues:
        for e in brief.unlabeled_issues:
            lines.append(_line(e, f"opened {e.age_days}d ago"))
    else:
        lines.append("All open issues are labeled.")
    lines.append("")

    lines.append("## Release cadence")
    lines.append("")
    if brief.last_release:
        lines.append(f"- Days since last release: **{brief.days_since_release}**")
        lines.append(f"- Releases in the last {CADENCE_DAYS} days: "
                     f"**{brief.releases_90d}**")
    else:
        lines.append("- No releases yet — consider tagging a first release.")
    lines.append("")
    return "\n".join(lines)
