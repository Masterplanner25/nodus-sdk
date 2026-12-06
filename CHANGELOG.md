# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

---

## [0.4.1] — 2026-12-06

A patch: two fixes, `py.typed`, and packaging metadata. Nothing that worked stops
working; the `requires-python` change only removes a claim no install could meet.

### Added

- **`py.typed`**: the package's annotations are visible to type checkers. The
  wheel ships the marker, and CI checks that it does.

### Changed

- Packaging metadata: an SPDX `license = "MIT"` expression in place of the
  license classifier, keywords, and Changelog and Issues links on PyPI.

### Fixed

- **`requires-python` is `>=3.11`; it said `>=3.10`, where nodus-sdk never
  installed** (#21). Its required dependency nodus-retry declares `>=3.11` in every
  release, so `pip install nodus-sdk` on 3.10 failed for 0.1.0 through 0.4.0. The
  3.10 classifier is dropped too. Nothing that worked stops working.

- **`attach_auth()`'s refusal named a way to make a `SECRET_KEY` that does not
  work** (#17). With `SECRET_KEY` unset, the error said
  `nodus_auth.generate_key()` produces one; it returns a `(raw_key, key_hash)`
  tuple (an API-key generator), so `os.environ["SECRET_KEY"] =
  nodus_auth.generate_key()` raised `TypeError`. It now names
  `python -c "import secrets; print(secrets.token_urlsafe(32))"`, as the README
  already did. The message still names `SECRET_KEY` and `KeyRing`.

---

## [0.4.0] — 2026-12-06

**Two dependencies are gone**: code that imported `nodus_schema` or
`nodus_protocol` and relied on nodus-sdk to install them stops importing, which
is why this is a minor.

### Changed

- **`nodus-schema` and `nodus-protocol` are no longer dependencies.** Both were
  required since 0.1.0 and nothing in the package imports either, so every
  install pulled two packages for nothing. Code that imported them without
  declaring them itself relied on this; add them to your own dependencies.

---

## [0.3.0] — 2026-12-05

**One call changes behaviour**: `attach_observability(prometheus=True)` or
`(otel=True)` without the extra that flag needs now raises `ImportError`, where
it returned and reported `"observability"` attached. Nothing can have depended
on the old result, but a call that returned now raises, which is why this is a
minor.

### Fixed

- **`attach_observability()` reported attached when it did nothing** (#10).
  `init_observability` wrapped each nodus-observability call in
  `except (ImportError, TypeError): pass`, the shape #8 and #9 removed from
  three other bridges. `prometheus=True` created a `CollectorRegistry` and
  discarded it, so it never had an effect; on a default install
  (`[observability]` has no prometheus-client) it raised `ImportError`, which
  was swallowed. `otel=True` without OpenTelemetry was an INFO log line. In
  every case the runtime recorded the bridge as attached. Now the registry is
  `rt.metrics_registry`, a flag whose extra is missing raises before anything
  is configured, a name the companion no longer exports raises through
  `_require` as a version mismatch, and the bridge is recorded only after the
  call succeeds. The old tests asserted only that nothing raised; the new ones
  register a counter on the registry and read it back.

### Added

- **`[metrics]` and `[otel]` extras**, for `prometheus=True` and `otel=True`;
  `[full]` includes both.

### Changed

- **The `workflow` extra installs `nodus-flow`**, not `nodus-workflow`, its
  deprecated alias, which only depended on it.
  `detect_available()["workflow"]` now looks for nodus-flow's module
  (`nodus_flow`) as well as the alias's (`nodus_workflow`); it checked only the
  alias, so with the extra changed it would have reported workflow missing on
  a `nodus-sdk[workflow]` install.

### Tests

- The `_require` sweep (`test_optional_imports_resolve`) reads every module in
  the package, not only `runtime.py`, so the bridges' own `_require` calls
  (`http`, `observability`) are checked against the installed companions.

---

## [0.2.0] — 2026-10-09

Three bridges, found the way 0.1.3's three were -- by using the bridge rather
than reading it. Two attached nothing and reported success; the third, `[http]`,
had never worked outside a development checkout. Only one of the three had been
filed.

**One call changes behaviour**: `create_runtime(auth=True)` / `attach_auth()`
with no ring now raises unless `SECRET_KEY` is configured, where it used to
attach `None` and report `"auth"` attached. Nothing can have depended on the
old result, but a call that returned now raises, which is why this is a minor
rather than a patch.

### Fixed

- **`attach_auth()` and `attach_events()` reported success and attached
  nothing** (#9). Two instances of one shape, filed as one: each imported a
  name from a module that does not export it, inside an
  `except (ImportError, AttributeError): pass` that also happens to be how an
  absent optional dependency is handled — so a *wrong import* was
  indistinguishable from a *package nobody installed*, and both failed silently
  for the life of the package.

  - `attach_auth()` did `from nodus_auth.tokens import KeyRing`. That module
    has never existed in any release of nodus-auth; the class is in
    `nodus_auth.jwt`, re-exported from the package root. It then called
    `KeyRing.generate()`, which is not a classmethod of it either. So
    `rt.auth_key_ring` was `None` while `"auth" in rt.attached_bridges()`.
  - `attach_events()` did `from nodus_events.bus import get_event_bus`. The
    name is exported from `nodus_events`, not from that submodule. Same
    outcome: `rt.event_bus` was `None`, `"events"` reported attached.

  Only `attach_auth` was filed. `attach_events` was found by running every
  import these methods make, which is now
  `test_optional_imports_resolve` — and it reads the `_require(...)` calls out
  of `runtime.py`'s **AST** rather than restating them, because the first
  version of that test was a table and a neuter putting the original wrong
  import back left it green. A table compares the table to reality, not the
  code to reality.

  `_require()` replaces the swallow: a missing module or attribute behind an
  installed package is a version mismatch and now says so, loudly, naming the
  package. `attach_extension()` used the same `except` clause with correct
  imports, and is routed through it too.

  **`attach_auth()` will not invent a signing key.** With no ring passed it
  builds one from `AuthSettings().SECRET_KEY` and **raises** if that is
  nodus-auth's published dev default, naming both ways out. The two tempting
  fallbacks are worse than an error: a random per-runtime secret stops tokens
  verifying across a restart, across two runtimes in one process, and across
  the replicas of any real deployment — while passing every single-process test
  — and the dev default is a published constant, so a ring built on it is
  forgeable by anyone who has read the package. Nothing can depend on the old
  behaviour, which attached `None`.

  **A holder bridge is now recorded as attached only if something was actually
  attached.** Both methods used to add to `_attached` even when the optional
  package was absent. The rule is stated once and
  `test_a_holder_bridge_is_never_recorded_holding_nothing` reads the set, so a
  third holder bridge added later has to answer it too.

- **`nodus-sdk[http]` never worked.** `HttpBridge.client()` imported
  `NodusHttpClient`; the published `nodus-http` exports **`HttpClient`**. So
  `pip install nodus-sdk[http]` followed by `HttpBridge().client()` raised
  `ImportError: cannot import name 'NodusHttpClient'` — while the bridge's own
  not-installed message advises `pip install nodus-sdk[http]`, which cannot
  help someone who already has it.

  `NodusHttpClient` belongs to the **incubator scaffold** at
  `packages/nodus-http/` in the nodus-lang checkout, which a development
  environment resolves `nodus_http` to. So the bridge had never run against the
  package a user installs, and `test_http_bridge_client_when_available`
  asserted `client is not None` — true of the scaffold's client, which shares
  no API with the real one (`request()` versus `get`/`post`/`put`/`delete`, and
  a constructor taking transports rather than `base_url`/`timeout`).

  Found by the clean-venv release validation for this version, not by the
  suite. The test now skips with the scaffold's resolved path in the message
  when it cannot check, rather than passing against the wrong package, and
  asserts `isinstance(client, nodus_http.HttpClient)` when it can.

- **`HttpBridge`'s `timeout` and `retry_config` were accepted, stored, and
  dropped.** `HttpBridge(timeout=5)` built a client on nodus-http's 30-second
  default, and `retry_config` reached nothing at all. Both are passed now
  (`retry=` is the published client's name for the latter), asserted by reading
  what arrives at the constructor.

- **`create_runtime(events=EventBusConfig(...))` stored the config as the
  bus.** README has documented that call since 0.1.0; `rt.event_bus` came back
  as a config object with no `publish`. `nodus_events.get_event_bus` takes a
  config, so the documented behaviour was one branch away. An `EventBusConfig`
  is now built into a bus; any other object is still stored verbatim.

### Changed

- **`attach_extension()` no longer swallows errors from
  `attach_to_runtime()`.** Its imports were correct, but the same `except
  (ImportError, AttributeError): pass` wrapped the call itself, so an
  `AttributeError` raised *inside* nodus-extension was reported as a
  successful attach.

### Security

- **`auth` extra floor raised to `nodus-auth>=0.2.0`.** 0.1.x signs and verifies
  through `python-jose`, which carries **CVE-2026-85394 / GHSA-3qf3-8w2g-rqmx
  (CRITICAL)** with `last_affected: 3.5.0` and **no fixed release** -- 3.5.0
  being its newest release and its last. nodus-auth 0.2.0 moved the backend to
  `PyJWT>=2.15.1` and refuses asymmetric key material under an HMAC algorithm.

  The old `>=0.1.0` floor let a resolver or an existing lockfile land on the
  affected build. Takes effect on the next nodus-sdk release.

  Note that `attach_auth()` cannot currently produce a key ring at all (#9), so
  nothing in this package exercises either version of that dependency.

## [0.1.3] — 2026-09-20

Three bridges reported success and did nothing. Each shipped green because
nothing in the suite ran a `.nd` program through it; `tests/test_bridges_reach_
the_guest.py` now drives every one of them from the guest side.

### Fixed

- **`create_runtime()` built a runtime with no filesystem jail** (#6). It passed
  `allowed_paths=None` explicitly, which `NodusRuntime` reads as *unrestricted*,
  while a bare `NodusRuntime()` jails to the working directory. Measured: a
  guest's `fs.write("../escape.txt")` landed. The argument is now omitted unless
  given — the runtime's own default applies — and an explicit `None` still
  means no jail, for a caller who says so. `allow_subprocess`, `allow_network`
  and `allow_env` are new keyword-only flags (default `False`, passed only when
  granted, so the `nodus-lang>=4.0.0` floor is unchanged).
- **The memory bridge was disconnected from the store guests use** (#7), three
  ways. `attach_memory(store)` set `_memory_store_ref`, a name nothing reads,
  so the attached store stayed empty while the guest wrote to the runtime's
  own; `create_nodus_router(rt)`'s `/memory/{key}` routes used the
  **process-global** store, which no guest of an isolated runtime has seen
  since nodus-lang 5.0.3; and `memory=True` built a `nodus_memory` *node*
  store — a different product that shares a word with `std:memory`. Now:
  `attach_memory` installs a nodus-lang `MemoryStore` as the runtime's store
  (anything else is refused with a `TypeError` naming the mismatch, because the
  runtime silently falls back to the global store for a non-`MemoryStore`);
  `memory=True` means the runtime's own already-isolated store and needs no
  optional package; the router reads and writes that same store; and
  `rt.memory_store` returns it.
- **`scheduler_add_interval` / `scheduler_add_cron` scheduled a no-op** (#5).
  They passed `lambda: None` as the callback: the job id came back, the job
  listed, `next_run` advanced, and nothing ever ran. A `.nd` program now
  schedules work by naming a job the host registered with
  `SchedulerBridge.register_job(name, fn)` — a third argument to both builtins
  — and the callback runs host-side on the APScheduler thread, where
  re-entering the VM would not be safe. A name nothing registered is refused
  at scheduling time (`error:unknown job …`), not scheduled inert.

### Changed

- `scheduler_add_interval(job_id, seconds, job)` and
  `scheduler_add_cron(job_id, cron_expr, job)` take three arguments (were two).
  The two-argument form never did anything, so nothing that *worked* breaks.
- `attach_memory()` with a `nodus_memory` store raises instead of accepting it.
  It was never wired to anything a guest could reach.


---

## [0.1.2] — 2026-08-17

### Changed

- **Floated the `nodus-lang` dependency to `>=4.0.0`**, reversing the `<5.0.0`
  cap added in 0.1.1. That cap was added to guard against "a future nodus-lang
  5.x that could break the SDK's bridge wiring." 5.0.0 shipped on 2026-08-17 and
  broke nothing here — the full suite passes against it unchanged — but the cap
  made the package uninstallable alongside it (`ResolutionImpossible`), which is
  the more expensive failure of the two, and one that no test could have caught.

  A hard upper bound on a first-party dependency turns every nodus-lang major
  into a two-repo release train with consumers frozen in between. This package's
  own suite is the check that catches a real break; a cap earns its place once a
  break is known.

### Fixed

- **`test_version_string` asserted `0.1.0`** while the package had been `0.1.1`
  since 2026-07-12, so the suite shipped one guaranteed failure. Now asserts the
  current version.

---

## [0.1.1] — 2026-07-12

### Changed

- **Capped the `nodus-lang` dependency at `<5.0.0`** (was unbounded `>=4.0.0`).
  Guards against `pip` resolving a future `nodus-lang` 5.x that could break the
  SDK's bridge wiring; the published 0.1.0 lacked the upper bound. No API change.

---

## [0.1.0] — 2026-05-31

Initial release.

### Added

- **`NodusSDKRuntime`** — `NodusRuntime` subclass with fluent `attach_*`
  bridge methods. All methods are idempotent and return `self` for chaining.
  `attach_memory`, `attach_extension`, `attach_events`, `attach_auth`,
  `attach_observability`, `attach_sql`, `attach_vector`, `attach_scheduler`,
  `attach_webhook`. `attached_bridges()` → frozenset of attached bridge names.

- **`create_runtime(**kwargs)`** — factory that constructs and auto-wires a
  `NodusSDKRuntime`. Kwargs: `memory`, `events`, `extensions`, `auth`,
  `observability`, `trace_id`, `timeout_ms`, `max_steps`, `allowed_paths`,
  `project_root`. Each accepts `True` (default config) or a config/store object.

- **`detect_available()`** — surveys installed optional packages via
  `importlib.util.find_spec` and returns a `dict[str, bool]`.

- **9 bridge modules:**
  - `bridges/redis.py` — `RedisBridge`: `queue_backend()`, `event_bus()`
  - `bridges/http.py` — `HttpBridge`: `client()` → NodusHttpClient
  - `bridges/llm.py` — `LLMBridge`: `failover_client(provider_fn)` (requires provider_fn)
  - `bridges/observability.py` — `init_observability(name, otel=, prometheus=)`
  - `bridges/sql.py` — `SqlBridge(url)`: `session()`, `execute()`,
    `register_host_functions()` → `sql_query`, `sql_execute` host fns
  - `bridges/vector.py` — `VectorBridge(url, table, dimensions)`:
    `ensure_table()`, `upsert()`, `search()`, `delete()`,
    `register_host_functions()` → `vector_upsert`, `vector_search`, `vector_delete`
  - `bridges/scheduler.py` — `SchedulerBridge()`: `start()`, `shutdown()`,
    `add_interval_job()`, `add_cron_job()`, `cancel()`, `list_jobs()`,
    `register_host_functions()` → `scheduler_add_interval/cron/cancel/list_jobs`
  - `bridges/webhook.py` — `WebhookBridge(secret=)`: `send()`, `send_async()`,
    `register_host_functions()` → `webhook_send`
  - `bridges/api.py` — `create_nodus_router(rt)` FastAPI router:
    POST /run, GET /health, GET /syscalls, GET|POST|DELETE /memory/{key}.
    `NodusTraceMiddleware`: reads `X-Trace-ID` header → `set_trace_id()`.

- **Bridge return type:** host functions return Python maps (dicts), not Records.
  `.nd` code must use `r["key"]` not `r.key`.

- **Required dependencies:** `nodus-lang>=4.1.0`, `nodus-schema>=0.1.0`,
  `nodus-protocol>=0.1.0`, `nodus-retry>=0.1.0`.

- **Extras:** `agent`, `workflow`, `memory`, `auth`, `llm`, `http`, `redis`,
  `sql`, `vector`, `scheduler`, `fastapi`, `webhooks`, `observability`,
  `extensions`, `full`.

- **99 tests** across 10 test files.

[0.4.1]: https://github.com/Masterplanner25/nodus-sdk/releases/tag/v0.4.1
[0.4.0]: https://github.com/Masterplanner25/nodus-sdk/releases/tag/v0.4.0
[0.3.0]: https://github.com/Masterplanner25/nodus-sdk/releases/tag/v0.3.0
[0.2.0]: https://github.com/Masterplanner25/nodus-sdk/releases/tag/v0.2.0
[0.1.3]: https://github.com/Masterplanner25/nodus-sdk/releases/tag/v0.1.3
[0.1.2]: https://github.com/Masterplanner25/nodus-sdk/releases/tag/v0.1.2
[0.1.1]: https://pypi.org/project/nodus-sdk/0.1.1/
[0.1.0]: https://pypi.org/project/nodus-sdk/0.1.0/
