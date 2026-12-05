"""Observability bridge — thin wrapper over nodus-observability bootstrap."""

from __future__ import annotations

import importlib.util
from typing import Any

from nodus_sdk.runtime import _require

_AVAILABLE = importlib.util.find_spec("nodus_observability") is not None


def available() -> bool:
    return _AVAILABLE


def _otel_installed() -> bool:
    # What nodus-observability's `init_otel` needs. Without it, `init_otel`
    # logs at INFO and returns, so asking it is the only way to find out, and
    # the answer would arrive as a log line nobody reads.
    try:
        return importlib.util.find_spec("opentelemetry.sdk") is not None
    except ModuleNotFoundError:  # `opentelemetry` itself is absent
        return False


def init_observability(
    service_name: str,
    *,
    otel: bool = False,
    prometheus: bool = False,
    configure_logging: bool = True,
) -> Any:
    """Bootstrap observability for the given service.

    Calls nodus-observability's ``configure_logging()``, ``init_otel()`` and
    ``create_registry()`` according to the flags. Returns the Prometheus
    ``CollectorRegistry`` when ``prometheus=True``, otherwise ``None``.

    Requires ``nodus-sdk[observability]``; ``prometheus=True`` also needs
    ``nodus-sdk[metrics]`` and ``otel=True`` needs ``nodus-sdk[otel]``.

    **A flag that cannot be honoured raises** (#10). This used to wrap every
    call in ``except (ImportError, TypeError): pass``, so ``prometheus=True``
    on a default install swallowed ``create_registry()``'s ImportError, and
    even when it worked the registry was discarded. Either way the runtime
    recorded the bridge as attached. Asking for metrics and getting none is
    an error, and a ``TypeError`` here is a version mismatch, which is what
    ``_require`` exists to surface.
    """
    if not _AVAILABLE:
        return None

    # Both checked before anything is configured, so a refused call changes
    # nothing: no logging reconfigured, no tracer provider installed.
    if otel and not _otel_installed():
        raise ImportError(
            "otel=True needs OpenTelemetry, which is not installed. "
            "pip install 'nodus-sdk[otel]'"
        )
    if prometheus and importlib.util.find_spec("prometheus_client") is None:
        raise ImportError(
            "prometheus=True needs prometheus-client, which is not installed. "
            "pip install 'nodus-sdk[metrics]'"
        )

    if configure_logging:
        (_conf_logging,) = _require("nodus_observability", "configure_logging")
        _conf_logging()

    if otel:
        (init_otel,) = _require("nodus_observability", "init_otel")
        init_otel(service_name)

    registry = None
    if prometheus:
        (create_registry,) = _require("nodus_observability", "create_registry")
        registry = create_registry()
    return registry
