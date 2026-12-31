"""Tests for integration setup, panel registration and unload."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

import custom_components.tourmetry as tourmetry
from custom_components.tourmetry.const import (
    BRAND_NAME,
    CONF_DATABASE,
    CONF_URL,
    DOMAIN,
    PANEL_ELEMENT,
    PANEL_ICON,
    PANEL_MODULE_FILENAME,
    PANEL_STATIC_URL,
    PANEL_URL_PATH,
    REPOSITORY_URL,
    VERSION,
)


class FakeEntry:
    """Fake config entry supporting runtime_data and empty subentries."""

    def __init__(self, data: dict[str, Any] | None = None) -> None:
        self.data = (
            data
            if data is not None
            else {
                CONF_URL: "http://influx.local:8086",
                CONF_DATABASE: "homeassistant",
            }
        )
        self.runtime_data: Any = None
        self.entry_id = "test-entry"

    def get_subentries_of_type(self, subentry_type: str) -> list[Any]:
        del subentry_type
        return []


class FakeHttp:
    """Fake Home Assistant HTTP component."""

    def __init__(self) -> None:
        self.registered: list[list[Any]] = []
        self.views: list[Any] = []

    async def async_register_static_paths(self, configs: list[Any]) -> None:
        self.registered.append(list(configs))

    def register_view(self, view: Any) -> None:
        self.views.append(view)


class FakeConfigEntries:
    """Fake config entry manager."""

    def __init__(self, unload_result: bool = True) -> None:
        self.unload_result = unload_result
        self.unloaded: list[tuple[Any, tuple[str, ...]]] = []
        self.entries: list[Any] = []

    async def async_unload_platforms(
        self, entry: Any, platforms: tuple[str, ...]
    ) -> bool:
        self.unloaded.append((entry, tuple(platforms)))
        return self.unload_result

    def async_entries(self, domain: str) -> list[Any]:
        del domain
        return self.entries


class FakeHass:
    """Minimal Home Assistant instance for bootstrap tests."""

    def __init__(self, unload_result: bool = True) -> None:
        self.data: dict[str, Any] = {}
        self.http = FakeHttp()
        self.config_entries = FakeConfigEntries(unload_result)
        self.session = object()
        self.states = SimpleNamespace(get=lambda entity_id: None)
        self.config = SimpleNamespace(language="en")


def _setup(hass: FakeHass, entry: Any = None) -> bool:
    return asyncio.run(tourmetry.async_setup_entry(hass, entry or FakeEntry()))


def _unload(hass: FakeHass, entry: Any) -> bool:
    return asyncio.run(tourmetry.async_unload_entry(hass, entry))


def test_setup_registers_static_path_view_and_panel_once(
    ha_calls: SimpleNamespace,
) -> None:
    hass = FakeHass()
    entry = FakeEntry()

    assert _setup(hass, entry) is True

    assert entry.runtime_data is not None
    assert entry.runtime_data.client.config.database == "homeassistant"
    assert entry.runtime_data.manager is not None

    assert len(hass.http.registered) == 1
    static_config = hass.http.registered[0][0]
    assert static_config.url_path == PANEL_STATIC_URL
    assert static_config.path == str(tourmetry.PANEL_DIR)
    assert static_config.cache_headers is False

    assert len(hass.http.views) == 10
    assert {view.url for view in hass.http.views} == {
        "/api/tourmetry/settings",
        "/api/tourmetry/vehicles",
        "/api/tourmetry/vehicles/{vehicle_id}/preview",
        "/api/tourmetry/vehicles/{vehicle_id}/journeys",
        "/api/tourmetry/journeys/{journey_id}",
        "/api/tourmetry/journeys/{journey_id}/match",
        "/api/tourmetry/vehicles/{vehicle_id}/sync",
        "/api/tourmetry/journeys/merge",
        "/api/tourmetry/journeys/{journey_id}/split",
        "/api/tourmetry/journeys/{journey_id}/split-leg",
    }

    assert len(ha_calls.panel) == 1
    panel = ha_calls.panel[0]
    assert panel["frontend_url_path"] == PANEL_URL_PATH
    assert panel["webcomponent_name"] == PANEL_ELEMENT
    assert panel["sidebar_title"] == BRAND_NAME
    assert panel["sidebar_icon"] == PANEL_ICON
    assert panel["module_url"] == (
        f"{PANEL_STATIC_URL}/{PANEL_MODULE_FILENAME}?v={VERSION}"
    )
    assert panel["embed_iframe"] is False
    assert panel["require_admin"] is False
    assert panel["config"] == {
        "version": VERSION,
        "repository": REPOSITORY_URL,
    }

    assert _setup(hass, FakeEntry()) is True
    assert len(hass.http.registered) == 1
    assert len(hass.http.views) == 10
    assert len(ha_calls.panel) == 1


def test_unload_removes_panel_and_setup_registers_it_again(
    ha_calls: SimpleNamespace,
) -> None:
    hass = FakeHass()
    entry = FakeEntry()

    assert _setup(hass, entry) is True
    assert _unload(hass, entry) is True

    assert hass.config_entries.unloaded == [(entry, ())]
    assert ha_calls.removed == [PANEL_URL_PATH]
    assert hass.data[DOMAIN][tourmetry.DATA_PANEL_REGISTERED] is False
    assert hass.data[DOMAIN][tourmetry.DATA_STATIC_REGISTERED] is True

    assert _setup(hass, entry) is True
    assert len(hass.http.registered) == 1
    assert len(ha_calls.panel) == 2


def test_failed_platform_unload_keeps_panel(ha_calls: SimpleNamespace) -> None:
    hass = FakeHass(unload_result=False)

    assert _setup(hass) is True
    assert _unload(hass, FakeEntry()) is False

    assert ha_calls.removed == []
    assert hass.data[DOMAIN][tourmetry.DATA_PANEL_REGISTERED] is True


def test_missing_frontend_assets_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    monkeypatch.setattr(tourmetry, "PANEL_DIR", tmp_path / "missing")
    hass = FakeHass()

    with pytest.raises(RuntimeError, match="frontend assets not found"):
        _setup(hass)


def test_legacy_entry_without_influx_config_raises_clean_error() -> None:
    hass = FakeHass()

    with pytest.raises(tourmetry.ConfigEntryError, match="no InfluxDB configuration"):
        _setup(hass, FakeEntry(data={}))
