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
    monkeypatch: pytest.MonkeyPatch,
    *,
    addons_info: Any = None,
    info_error: bool = False,
    addons_list: Any = None,
    list_error: bool = False,
) -> types.ModuleType:
    fake = types.ModuleType("homeassistant.components.hassio")
    fake.HassioNotReadyError = FakeHassioNotReadyError
    fake.hostname_from_addon_slug = lambda slug: slug.replace("_", "-")

    def get_addons_info(hass: Any) -> Any:
        del hass
        if info_error:
            raise FakeHassioNotReadyError
        return addons_info or {}

    def get_addons_list(hass: Any) -> Any:
        del hass
        if list_error:
            raise FakeHassioNotReadyError
        return addons_list or []

    fake.get_addons_info = get_addons_info
    fake.get_addons_list = get_addons_list

    components = sys.modules["homeassistant.components"]
    monkeypatch.setattr(components, "hassio", fake, raising=False)
    monkeypatch.setitem(sys.modules, "homeassistant.components.hassio", fake)
    return fake


def _hass(components: set[str] | None = None) -> SimpleNamespace:
    return SimpleNamespace(config=SimpleNamespace(components=components or set()))


def test_no_suggestion_without_hassio(monkeypatch: pytest.MonkeyPatch) -> None:
    components = sys.modules["homeassistant.components"]
    monkeypatch.delattr(components, "hassio", raising=False)
    monkeypatch.delitem(sys.modules, "homeassistant.components.hassio", raising=False)

    assert async_suggest_influx_addon(_hass()) is None


def test_suggests_influxdb_addon_without_component_gate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_hassio(
        monkeypatch,
        addons_info={
            "a0d7b954-influxdb": {
                "name": "InfluxDB",
                "hostname": "a0d7b954-influxdb",
            },
            "core_ssh": {"name": "Terminal & SSH", "hostname": "core-ssh"},
        },
    )

    suggestion = async_suggest_influx_addon(_hass())

    assert suggestion is not None
    assert suggestion.url == "http://a0d7b954-influxdb:8086"
    assert suggestion.database == "homeassistant"
    assert suggestion.addon_name == "InfluxDB"


def test_falls_back_to_addon_list_when_info_not_ready(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_hassio(
        monkeypatch,
        info_error=True,
        addons_list=[
            {"slug": "local_influxdb", "name": "InfluxDB"},
            {"slug": "core_ssh", "name": "Terminal & SSH"},
        ],
    )

    suggestion = async_suggest_influx_addon(_hass({"hassio"}))

    assert suggestion is not None
    assert suggestion.url == "http://local-influxdb:8086"


def test_merges_none_info_entry_with_addon_list(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_hassio(
        monkeypatch,
        addons_info={"a0d7b954-influxdb": None},
        addons_list=[
            {"slug": "a0d7b954-influxdb", "name": "InfluxDB"},
        ],
    )

    suggestion = async_suggest_influx_addon(_hass())

    assert suggestion is not None
    assert suggestion.url == "http://a0d7b954-influxdb:8086"


def test_no_suggestion_when_both_caches_not_ready(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_hassio(monkeypatch, info_error=True, list_error=True)

    assert async_suggest_influx_addon(_hass()) is None


def test_ignores_influxdb_v2_addon(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_hassio(
        monkeypatch,
        addons_info={
            "a0d7b954-influxdb-v2": {
                "name": "InfluxDB v2",
                "hostname": "a0d7b954-influxdb-v2",
            }
        },
    )

    assert async_suggest_influx_addon(_hass({"hassio"})) is None


def test_prefers_known_influxdb_slug(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_hassio(
        monkeypatch,
        addons_info={
            "aaa_other_influxdb": {
                "name": "Other InfluxDB",
                "hostname": "aaa-other-influxdb",
            },
            "a0d7b954-influxdb": {
                "name": "InfluxDB",
                "hostname": "a0d7b954-influxdb",
            },
        },
    )

    suggestion = async_suggest_influx_addon(_hass())

    assert suggestion is not None
    assert suggestion.url == "http://a0d7b954-influxdb:8086"


def test_ignores_invalid_addon_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_hassio(
        monkeypatch,
        addons_info={
            "a0d7b954-influxdb": None,
            "other": {"name": "Other"},
        },
        addons_list=[{"slug": "other", "name": "Other"}],
    )

    assert async_suggest_influx_addon(_hass()) is None
