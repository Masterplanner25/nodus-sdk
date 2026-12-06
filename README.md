# nodus-sdk

**Unified platform SDK for Nodus AI systems.**

Single-package installation story for the Nodus ecosystem. Auto-wires
available packages via `create_runtime(**kwargs)`, provides 9 bridge modules
for external integrations, and exposes a FastAPI control-plane router.

> **Status:** v0.4.0 — published on [PyPI](https://pypi.org/project/nodus-sdk/).
>
> `create_runtime(auth=True)` now requires a configured `SECRET_KEY` and
> raises without one — it used to attach nothing and report success. See
> [CHANGELOG.md](CHANGELOG.md).

---

## Install

```bash
pip install nodus-sdk                            # core only
pip install "nodus-sdk[agent,sql,fastapi]"       # agent + SQLAlchemy + FastAPI
pip install "nodus-sdk[full]"                    # everything
```

---

## Quick start

```python
from nodus_sdk import create_runtime

rt = create_runtime(memory=True, trace_id="req-001", timeout_ms=None)
result = rt.run_source('print("hello from sdk")')
print(result["stdout"], end="")   # hello from sdk
```

---

## create_runtime()

```python
from nodus_sdk import create_runtime, NodusSDKRuntime

rt = create_runtime(
    memory=True,          # the runtime's own std:memory store; or pass a MemoryStore
    events=True,          # True = auto-configure; or pass EventBusConfig
    extensions=True,      # attach ExtensionRegistry
    auth=True,            # KeyRing from $SECRET_KEY (raises if unset, see below); or pass your own ring
    observability=True,   # or pass service name string
    trace_id="tid-001",   # injected into every emitted event
    timeout_ms=None,      # None = unlimited (required for long-lived services)
    max_steps=None,
    # Confinement matches a bare NodusRuntime: the filesystem is jailed to the
    # working directory unless allowed_paths is given (None = no jail), and
    # subprocess / network / env are denied unless granted:
    allowed_paths=["/data"],
    allow_network=True,
    project_root=None,
)
```

`rt.memory_store` is the store the guest's `memory_get` / `memory_put` read and
write — the same object `create_nodus_router(rt)`'s `/memory/{key}` routes use.

`create_runtime` returns a `NodusSDKRuntime` — a `NodusRuntime` subclass with
fluent `attach_*` bridge methods. All capability kwargs accept `True` (default
config) or a config/store object.

### `auth=True` needs a configured `SECRET_KEY`

`auth=True` builds a `nodus_auth.KeyRing` from `AuthSettings().SECRET_KEY`, so
set that environment variable to a random secret of at least 32 bytes
(`python -c "import secrets; print(secrets.token_urlsafe(32))"` makes one;
`nodus_auth.generate_key()` does not: it returns a `(raw_key, key_hash)` API-key
pair). It **raises** rather than falling back,
because the two obvious fallbacks are both worse than an error:

- a *random* secret per runtime would stop tokens verifying across a restart,
  across two runtimes in one process, and across the replicas of any real
  deployment — while passing every single-process test;
- nodus-auth's *dev default* `SECRET_KEY` is a published constant, so a ring
  built on it is forgeable by anyone who has read the package.

`auth=my_key_ring` skips all of that and uses the ring you pass. Requires
`nodus-auth>=0.2.0`; 0.1.x signs through `python-jose`, which carries an
unfixed critical advisory (CVE-2026-85394).

`rt.auth_key_ring` is the ring, and `rt.event_bus` the bus — both `None` if the
matching optional package is not installed, in which case the bridge is not
listed in `rt.attached_bridges()` either.

---

## NodusSDKRuntime fluent API

```python
from nodus_sdk import NodusSDKRuntime
from nodus_sdk.bridges.sql import SqlBridge
from nodus_sdk.bridges.webhook import WebhookBridge

rt = (
    NodusSDKRuntime(timeout_ms=None)
    .attach_sql(SqlBridge("postgresql://..."))
    .attach_webhook(WebhookBridge(secret="my-secret"))
)
```

All `attach_*` methods are idempotent and return `self`.

---

## Bridges

| Bridge | Install extra | Key class |
|---|---|---|
| `bridges/redis.py` | `[redis]` | `RedisBridge(url)` → queue_backend, event_bus |
| `bridges/http.py` | `[http]` | `HttpBridge()` → `nodus_http.HttpClient` |
| `bridges/llm.py` | `[llm]` | `LLMBridge(credentials)` → FailoverClient |
| `bridges/observability.py` | `[observability]`; `[metrics]` for `prometheus=True`, `[otel]` for `otel=True` | `rt.attach_observability(name, otel=, prometheus=)` → `rt.metrics_registry` |
| `bridges/sql.py` | `[sql]` | `SqlBridge(url)` → sql_query/sql_execute host fns |
| `bridges/vector.py` | `[vector]` | `VectorBridge(url, table, dimensions)` → vector_search/upsert/delete |
| `bridges/scheduler.py` | `[scheduler]` | `SchedulerBridge().register_job(name, fn)` → `.nd` schedules it: `scheduler_add_interval(id, secs, name)` / `scheduler_add_cron(id, expr, name)` / cancel |
| `bridges/webhook.py` | `[webhooks]` | `WebhookBridge(secret=)` → webhook_send |
| `bridges/api.py` | `[fastapi]` | `create_nodus_router(rt)` + `NodusTraceMiddleware` |

**Observability:** `[observability]` alone configures logging. `prometheus=True`
needs `[metrics]` and keeps its `CollectorRegistry` as `rt.metrics_registry`, for
your metrics to register on; `otel=True` needs `[otel]`. A flag whose extra is
missing raises `ImportError` naming it, and nothing is configured or recorded as
attached.

**Bridge return type note:** Bridge host functions return Python maps (dicts),
not Records. Use index access in `.nd` code: `r["status"]`, not `r.status`.

---

## FastAPI integration

```python
from fastapi import FastAPI
from nodus_sdk import create_runtime
from nodus_sdk.bridges.api import create_nodus_router, NodusTraceMiddleware

rt = create_runtime(timeout_ms=None)
app = FastAPI()
app.add_middleware(NodusTraceMiddleware, runtime=rt)
app.include_router(create_nodus_router(rt))
# Routes: POST /run, GET /health, GET /syscalls, GET|POST|DELETE /memory/{key}
```

---

## detect_available()

```python
from nodus_sdk import detect_available

avail = detect_available()
# {"memory": True, "extension": False, "events": True, ...}
```

---

## Development

```bash
pip install -e ".[dev]"
PYTHONPATH="C:/dev/Coding Language/src" pytest tests/ -q
```

Tests require nodus-lang source on `PYTHONPATH`.

---

## License

MIT — see [LICENSE](LICENSE).
