import json
import unittest
from datetime import date
from pathlib import Path

from maintainer_brief import build_brief, render_json, render_markdown
from maintainer_brief.core import parse_date

TODAY = date(2026, 12, 15)
EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "repo.json"


def load_example():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def issue(number, created, updated=None, labels=None, state="open", **extra):
    item = {
        "number": number,
        "title": f"Issue {number}",
        "state": state,
        "created_at": created,
        "updated_at": updated or created,
        "user": {"login": "someone"},
        "labels": [{"name": name} for name in (labels or [])],
    }
    item.update(extra)
    return item


class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.brief = build_brief(load_example(), today=TODAY)

    def test_headline_counts(self):
        self.assertEqual(self.brief.open_issues, 4)
        self.assertEqual(self.brief.open_pulls, 3)
        self.assertEqual(self.brief.draft_pulls, 1)

    def test_new_in_last_7_days(self):
        self.assertEqual(self.brief.new_issues_7d, 2)
        self.assertEqual(self.brief.new_pulls_7d, 2)

    def test_stale_issues(self):
        self.assertEqual([e.number for e in self.brief.stale_issues], [3])
        self.assertEqual(self.brief.stale_issues[0].idle_days, 48)

    def test_waiting_pulls_exclude_drafts_and_sort_oldest_first(self):
        self.assertEqual([e.number for e in self.brief.waiting_pulls], [9, 13])

    def test_unlabeled_issues(self):
        self.assertEqual(
            [e.number for e in self.brief.unlabeled_issues], [11, 12])

    def test_release_cadence_ignores_drafts(self):
        self.assertEqual(self.brief.last_release["tag"], "v0.1.0")
        self.assertEqual(self.brief.days_since_release, 0)
        self.assertEqual(self.brief.releases_90d, 2)

    def test_markdown_rendering(self):
        md = render_markdown(self.brief)
        self.assertIn("# Maintainer brief — Jacksonx01/koubo-cues", md)
        self.assertIn("## Stale issues", md)
        self.assertIn("#3 Cue breaks inside a quoted phrase", md)
        self.assertIn("## Release cadence", md)

    def test_json_rendering(self):
        summary = json.loads(render_json(self.brief))
        self.assertEqual(summary["repo"], "Jacksonx01/koubo-cues")
        self.assertEqual(summary["open_issues"], 4)
        self.assertEqual(summary["waiting_pulls"][0]["number"], 9)


class LogicTests(unittest.TestCase):
    def test_stale_boundary_is_strictly_over_30_days(self):
        data = {"repo": "a/b", "issues": [
            issue(1, "2026-11-01", "2026-11-15"),   # idle exactly 30d
            issue(2, "2026-11-01", "2026-11-14"),   # idle 31d
        ]}
        brief = build_brief(data, today=TODAY)
        self.assertEqual([e.number for e in brief.stale_issues], [2])

    def test_closed_items_not_counted_as_open(self):
        data = {"repo": "a/b", "issues": [
            issue(1, "2026-12-14", state="closed"),
            issue(2, "2026-12-14"),
        ]}
        brief = build_brief(data, today=TODAY)
        self.assertEqual(brief.open_issues, 1)
        # ...but "new in last 7d" counts creation regardless of state.
        self.assertEqual(brief.new_issues_7d, 2)

    def test_pulls_recovered_from_issues_endpoint(self):
        data = {"repo": "a/b", "issues": [
            issue(1, "2026-12-01"),
            issue(2, "2026-11-20", pull_request={"url": "x"}),
        ]}
        brief = build_brief(data, today=TODAY)
        self.assertEqual(brief.open_issues, 1)
        self.assertEqual(brief.open_pulls, 1)
        self.assertEqual(brief.waiting_pulls[0].number, 2)

    def test_no_releases(self):
        brief = build_brief({"repo": "a/b"}, today=TODAY)
        self.assertIsNone(brief.last_release)
        self.assertIsNone(brief.days_since_release)
        self.assertEqual(brief.releases_90d, 0)
        self.assertIn("No releases yet", render_markdown(brief))

    def test_empty_brief_renders(self):
        md = render_markdown(build_brief({"repo": "a/b"}, today=TODAY))
        self.assertIn("None. 🎉", md)
        self.assertIn("None waiting.", md)

    def test_parse_date_variants(self):
        self.assertEqual(parse_date("2026-12-15"), TODAY)
        self.assertEqual(parse_date("2026-12-15T08:30:00Z"), TODAY)
        self.assertIsNone(parse_date(None))
        self.assertIsNone(parse_date("not a date"))


if __name__ == "__main__":
    unittest.main()
