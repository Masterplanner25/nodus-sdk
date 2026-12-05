"""Tests for bridges/observability.py and attach_observability (#10).

The tests here used to assert only that nothing raised, which is exactly what
the bridge guaranteed by swallowing every error. So `prometheus=True` could
create a registry and throw it away, or fail to create one at all on a default
install, and the runtime still listed the bridge as attached. These tests use
the registry, and assert what a refusal leaves behind.
"""
from __future__ import annotations

import importlib.util
from unittest.mock import patch

import pytest

from nodus_sdk import NodusSDKRuntime

obs_installed = importlib.util.find_spec("nodus_observability") is not None
prom_installed = importlib.util.find_spec("prometheus_client") is not None
needs_obs = pytest.mark.skipif(not obs_installed, reason="nodus-observability not installed")


_real_find_spec = importlib.util.find_spec  # captured before any patch replaces it


def _without(module_name):
    """Patch the bridge's view of the world so `module_name` looks uninstalled."""
    from nodus_sdk.bridges import observability as obs_mod

    def fake(name, *args, **kwargs):
        if name == module_name or name.startswith(module_name + "."):
            return None
        return _real_find_spec(name, *args, **kwargs)

    return patch.object(obs_mod.importlib.util, "find_spec", side_effect=fake)


def test_observability_available_false_when_not_installed():
    from nodus_sdk.bridges import observability as obs_mod
    with patch.object(obs_mod, "_AVAILABLE", False):
        assert obs_mod.available() is False


def test_absent_package_attaches_nothing():
    from nodus_sdk.bridges import observability as obs_mod
    with patch.object(obs_mod, "_AVAILABLE", False):
        assert obs_mod.init_observability("svc", prometheus=True, otel=True) is None
    with patch("nodus_sdk.runtime._available", return_value=False):
        rt = NodusSDKRuntime().attach_observability("svc", prometheus=True)
    assert "observability" not in rt.attached_bridges()
    assert rt.metrics_registry is None


# closes: #10
@needs_obs
@pytest.mark.skipif(not prom_installed, reason="prometheus-client not installed")
def test_prometheus_registry_is_kept_and_usable():
    """The registry `create_registry()` returns reaches the caller.

    Against the unfixed bridge `metrics_registry` does not exist and the
    registry was discarded, so nothing could ever be registered on it.
    """
    from prometheus_client import Counter, generate_latest

    rt = NodusSDKRuntime().attach_observability("svc", prometheus=True)
    assert "observability" in rt.attached_bridges()
    registry = rt.metrics_registry
    assert registry is not None
    counter = Counter("nodus_sdk_probe_total", "probe", registry=registry)
    counter.inc(3)
    assert b"nodus_sdk_probe_total 3.0" in generate_latest(registry)


@needs_obs
def test_prometheus_without_its_extra_refuses_and_records_nothing():
    """`pip install nodus-sdk[observability]` has no prometheus-client.

    The unfixed bridge swallowed `create_registry()`'s ImportError and recorded
    the bridge as attached.
    """
    with _without("prometheus_client"):
        with patch("nodus_observability.configure_logging") as conf:
            rt = NodusSDKRuntime()
            with pytest.raises(ImportError, match=r"nodus-sdk\[metrics\]"):
                rt.attach_observability("svc", prometheus=True)
    assert "observability" not in rt.attached_bridges()
    assert rt.metrics_registry is None
    conf.assert_not_called()  # refused before configuring anything


@needs_obs
def test_otel_without_its_extra_refuses_and_records_nothing():
    """`init_otel` without OpenTelemetry only logs at INFO, so it is checked here."""
    with _without("opentelemetry"):
        with patch("nodus_observability.configure_logging") as conf:
            rt = NodusSDKRuntime()
            with pytest.raises(ImportError, match=r"nodus-sdk\[otel\]"):
                rt.attach_observability("svc", otel=True)
    assert "observability" not in rt.attached_bridges()
    conf.assert_not_called()


@needs_obs
def test_a_missing_name_is_a_version_mismatch_not_silence(monkeypatch):
    """A name the companion no longer exports means it changed; say so."""
    import nodus_observability

    monkeypatch.delattr(nodus_observability, "configure_logging")
    rt = NodusSDKRuntime()
    with pytest.raises(AttributeError, match="version mismatch"):
        rt.attach_observability("svc")
    assert "observability" not in rt.attached_bridges()


@needs_obs
def test_logging_only_is_the_default_and_attaches():
    with patch("nodus_observability.configure_logging") as conf:
        rt = NodusSDKRuntime().attach_observability("svc")
    conf.assert_called_once_with()
    assert "observability" in rt.attached_bridges()
    assert rt.metrics_registry is None
