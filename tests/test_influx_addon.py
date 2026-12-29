"""Tests for Supervisor-based InfluxDB add-on detection."""

from __future__ import annotations

import sys
import types
from types import SimpleNamespace
from typing import Any

import pytest

from custom_components.tourmetry.influx_addon import async_suggest_influx_addon


class FakeHassioNotReadyError(Exception):
    """Stand-in for homeassistant.components.hassio.HassioNotReadyError."""


def _install_fake_hassio(
    monkeypatch: pytest.MonkeyPatch, addons: Any = None, *, ready: bool = True
) -> types.ModuleType:
    fake = types.ModuleType("homeassistant.components.hassio")
    fake.HassioNotReadyError = FakeHassioNotReadyError
    fake.hostname_from_addon_slug = lambda slug: slug.replace("_", "-")

    def get_addons_info(hass: Any) -> Any:
        del hass
        if not ready:
            raise FakeHassioNotReadyError
        return addons or {}

    fake.get_addons_info = get_addons_info

    components = sys.modules["homeassistant.components"]
    monkeypatch.setattr(components, "hassio", fake, raising=False)
    monkeypatch.setitem(sys.modules, "homeassistant.components.hassio", fake)
    return fake


def _hass(components: set[str] | None = None) -> SimpleNamespace:
    return SimpleNamespace(config=SimpleNamespace(components=components or set()))


def test_no_suggestion_without_hassio() -> None:
    assert async_suggest_influx_addon(_hass()) is None


def test_no_suggestion_when_hassio_not_ready(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_hassio(monkeypatch, ready=False)

    assert async_suggest_influx_addon(_hass({"hassio"})) is None


def test_suggests_influxdb_addon_internal_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_hassio(
        monkeypatch,
        {
            "a0d7b954-influxdb": {
                "name": "InfluxDB",
                "hostname": "a0d7b954-influxdb",
                "slug": "a0d7b954-influxdb",
            },
            "core_ssh": {"name": "Terminal & SSH", "hostname": "core-ssh"},
        },
    )

    suggestion = async_suggest_influx_addon(_hass({"hassio"}))

    assert suggestion is not None
    assert suggestion.url == "http://a0d7b954-influxdb:8086"
    assert suggestion.database == "homeassistant"
    assert suggestion.addon_name == "InfluxDB"


def test_suggestion_falls_back_to_slug_hostname(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_hassio(
        monkeypatch,
        {
            "local_influxdb": {
                "name": "InfluxDB",
                "slug": "local_influxdb",
            }
        },
    )

    suggestion = async_suggest_influx_addon(_hass({"hassio"}))

    assert suggestion is not None
    assert suggestion.url == "http://local-influxdb:8086"


def test_ignores_influxdb_v2_addon(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_hassio(
        monkeypatch,
        {
            "a0d7b954-influxdb-v2": {
                "name": "InfluxDB v2",
                "hostname": "a0d7b954-influxdb-v2",
            }
        },
    )

    assert async_suggest_influx_addon(_hass({"hassio"})) is None


def test_ignores_invalid_addon_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_hassio(
        monkeypatch,
        {
            "a0d7b954-influxdb": None,
            "other": {"name": "Other"},
        },
    )

    assert async_suggest_influx_addon(_hass({"hassio"})) is None
