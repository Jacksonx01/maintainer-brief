# Contributing

Thanks for helping maintainers see their queues clearly.

## Develop

```bash
git clone https://github.com/Jacksonx01/maintainer-brief.git
cd maintainer-brief
pip install -e .
python -m unittest discover -s tests -v
python -m maintainer_brief --from-json examples/repo.json --today 2026-12-15
```

No third-party dependencies, and please keep it that way. Python 3.9+ must
keep working. Tests must not use the network — use fixtures shaped like
GitHub API responses.

## Pull requests

- One change per PR, with a test that fails before and passes after.
- New brief sections need an example in the PR description.
- Keep the CLI flags backward compatible; deprecate before removing.
- Update `CHANGELOG.md` under "Unreleased" and both READMEs if behavior changes.

## Scope

In scope: reporting on issues, PRs, and releases. Out of scope: acting on
them — maintainer-brief never comments, labels, or closes anything.
