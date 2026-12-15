"""maintainer-brief: a weekly Markdown brief for GitHub maintainers."""

from .core import Brief, build_brief, render_json, render_markdown, summarize

__version__ = "0.1.0"

__all__ = [
    "Brief",
    "__version__",
    "build_brief",
    "render_json",
    "render_markdown",
    "summarize",
]
