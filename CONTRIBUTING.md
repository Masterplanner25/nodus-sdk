# Contributing to nodus-sdk

## Setup

```bash
git clone https://github.com/Masterplanner25/nodus-sdk.git
cd nodus-sdk
pip install -e ".[full,dev]" ruff==0.17.6
```

`[full]` installs every bridge's companion package, so no bridge test skips.

## Running tests and lint

```bash
pytest tests/ -q
ruff check .
```

To test against an unreleased nodus-lang, put its `src/` first on `PYTHONPATH`.

## Code style

- Python 3.11+ (nodus-retry, a required dependency, needs it).
- Host functions return plain dicts, which `.nd` code sees as maps and reads with
  `r["key"]`, never `r.key`. Not `Record` objects.
- Each bridge checks that its optional package is installed with
  `importlib.util.find_spec` before importing it.
- `attach_*` methods are idempotent: each checks the runtime's `_attached` set first.

## Bridge rules

Each of these is a defect that shipped once.

- **An `attach_*` that cannot do what was asked raises.** It never returns and records
  itself attached.
- **Absent and broken are different.** An optional package that is not installed means
  attach nothing, silently. A package that is installed but lacks a name the bridge
  imports is a version mismatch: load it with `_require(module, *names)` from
  `nodus_sdk.runtime`, which raises saying so. Never catch `ImportError`,
  `AttributeError` or `TypeError` around a companion call.
- **Record the bridge in `_attached` only after it succeeded.**
- **A bridge test drives one side and asserts on the other**: run `.nd` through the
  bridge and check the host, or the reverse (`tests/test_bridges_reach_the_guest.py`).
  "Nothing raised" and "`rt.x is not None`" are not assertions about a bridge.
- **Do not add a public attribute or property that `NodusRuntime` might also define.**
  Check the base class first: a clash breaks construction.

## Submitting changes

`main` is protected. Every change goes through a pull request, including the
maintainer's.

1. Fork the repo, or create a branch from `main`.
2. Add tests for any new behaviour, and run a new negative test against the unfixed
   code to see it fail.
3. Add an entry under `## [Unreleased]` in `CHANGELOG.md`, in the same PR.
4. Open a pull request saying what changes and why.
5. CI (`.github/workflows/ci.yml`) runs the `test` job. With every extra installed it
   runs ruff and pytest (failing on any skip) on Python 3.11, and pytest on 3.12 and
   3.13. It then builds the wheel and sdist, checks them with `twine check`, and
   imports the installed wheel. The PR can merge only when `test` passes and the
   branch is up to date with `main`. Use "Update branch" on the PR if it falls behind.
