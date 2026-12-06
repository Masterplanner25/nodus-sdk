# nodus-sdk — Claude instructions

## What this is, and where it sits

`NodusSDKRuntime`, a `NodusRuntime` subclass that wires the Nodus companion packages
into a runtime through `attach_*` bridges, plus `create_runtime()` and a FastAPI router.
Published to **PyPI** as `nodus-sdk`. It is a **companion package**, not a standalone
project:

- It depends on **`nodus-lang`** and subclasses its `NodusRuntime`. The language lives at
  `C:\dev\Coding Language` (repo `Masterplanner25/Nodus`); its `CLAUDE.md` is the
  authority on the runtime, the embedding API, capabilities and `.nd` syntax.
- It is a **registered dependent**: nodus-lang's release Gate 10a runs this suite
  (`tools/nodus_lang_dependents.json` there). 5.0.3 broke this package at construction
  (a base-class attribute named like one of our properties), and that is why the gate
  exists.
- Its history of defects is in the language repo, `docs/ecosystem/COMPANION_REPOS.md`
  § nodus-sdk. Read it before changing a bridge.

## Running and testing

```powershell
cd C:\dev\nodus-sdk
PYTHONPATH="C:/dev/Coding Language/src" "C:/dev/Coding Language/.venv/Scripts/python.exe" -m pytest -q
& "C:/dev/Coding Language/.venv/Scripts/python.exe" -m ruff check .
```

The language repo's `.venv` has this package editable and the companions installed, so
it is the environment to use. Run the whole suite and ruff before pushing, not just the
files you touched.

**CI** (`.github/workflows/ci.yml`, since 2026-12-06) runs one job, `test`, on every push
and PR. It installs `.[full,dev]` from PyPI on Python 3.11 (the floor; nodus-retry needs it, #21), runs ruff, and
runs pytest, failing if any test skips (ruff is pinned in CI, and its rules are
stated in `pyproject.toml`, so a newer ruff cannot change the verdict): with every extra installed, a skip means an
extra no longer installs what its bridge needs. It runs pytest again on 3.12 and 3.13, builds the wheel and sdist, runs `twine check`, and imports the installed wheel,
with no extras, from outside the checkout. `test` is the required status check on
`main`, and the branch must be up to date with `main`. The protection applies to admins
too. Renaming the job means changing the protection rule in the same change.

**A local run tests optional dependencies against whatever this machine resolves.**
`nodus-sdk[http]` never worked through 0.1.3 because a dev checkout resolved
`nodus_http` to the language repo's scaffold, not the published package. Before a
release, install the **built wheel** with its extras into a clean venv and run the suite
there, against the published companions.

## Bridge rules (each one is a defect that shipped)

- **An `attach_*` that cannot do what was asked raises.** It never returns and records
  itself attached. #5–#10 were all bridges wrapped in `except (ImportError, ...): pass`
  that reported success and did nothing.
- **Absent and broken are different.** An optional package that is not installed means
  attach nothing, silently. A package that is installed but lacks a name we import is a
  version mismatch: load it with `_require(module, *names)` from `nodus_sdk.runtime`,
  which raises saying so. Never catch `ImportError`, `AttributeError` or `TypeError`
  around a companion call.
- **Record the bridge in `_attached` only after it succeeded.**
- **A bridge test drives one side and asserts on the other**: run `.nd` through the
  bridge and check the host, or the reverse (`tests/test_bridges_reach_the_guest.py`).
  "Nothing raised" and "`rt.x is not None`" are not assertions about a bridge.
- **Run a new negative test against the unfixed code and see it fail.**
- `tests/test_optional_bridges_attach_something.py` checks that every companion name
  imported anywhere in `nodus_sdk/` exists in the installed package. Keep companion
  imports as literal `_require("pkg", "Name")` or `from pkg import Name` so it can find
  them.
- Host functions return **dicts** (maps in `.nd`, read with `r["key"]`), never Records.
- **Do not add a public attribute or property that `NodusRuntime` might also define.**
  Check the base class first; a clash breaks construction.

## Version: three places

`pyproject.toml` (`version =`), `nodus_sdk/_version.py`, and the literal in
`tests/test_factory.py::test_version_string`. Bump all three together; the test goes red
if one is missed.

**SemVer:** a call that used to return and now raises is a minor (0.2.0 and
0.3.0 both followed this), even when the old behaviour was a bug.

## Release

1. `CHANGELOG.md` `[Unreleased]` → `[X.Y.Z] - date`; bump the three version places.
2. Run the suite and ruff.
3. PR to `main` and merge it (`main` requires a PR).
4. `python -m build` from a clean tree → `python -m twine check dist/*`. Clear `dist/`
   first: it holds older builds.
5. Install the wheel with `[full]` into a clean venv, from a directory outside this
   repo, and run the suite against it.
6. `python -m twine upload dist/nodus_sdk-X.Y.Z*` (account-scoped token in `~/.pypirc`).
   **Never write a token into any file in any repo.**
7. Tag `vX.Y.Z` and create the GitHub release **only after** the upload succeeds.
8. `pip install nodus-sdk==X.Y.Z` in a fresh venv to confirm. PyPI's JSON API and
   simple index lag for minutes after an upload; that is not a failed upload.

## Repo mechanics

- **Default branch is `main`.** `origin/master` and local `master` / `release/0.1.1` are
  leftovers from 0.1.x. Do not branch from them.
- Branch, PR, the user merges. Commit with the
  `Co-Authored-By: Claude <model you are running> <noreply@anthropic.com>` trailer.
- A commit or PR body with `fix`/`close`/`resolve` before `#N` closes issue N on merge,
  even after "not". Only use them for issues the change resolves.
- `CHANGELOG.md` entries go in `[Unreleased]` in the same PR as the change.
- `Session Handoff Summary.md` at the root is gitignored: local notes on where work
  stopped, replaced each session, never committed.
- Write files containing backslashes with the editor tools, not shell heredocs.
