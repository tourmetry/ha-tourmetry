"""Tests for integration setup, panel registration and unload."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

import custom_components.tourmetry as tourmetry
from custom_components.tourmetry.const import (
    BRAND_NAME,
    PANEL_ELEMENT,
    PANEL_ICON,
    PANEL_MODULE_FILENAME,
    PANEL_STATIC_URL,
    PANEL_URL_PATH,
    REPOSITORY_URL,
    VERSION,
)


class FakeHttp:
    """Fake Home Assistant HTTP component."""

    def __init__(self) -> None:
        self.registered: list[list[Any]] = []

    async def async_register_static_paths(self, configs: list[Any]) -> None:
        self.registered.append(list(configs))


class FakeConfigEntries:
    """Fake config entry manager."""

    def __init__(self, unload_result: bool = True) -> None:
        self.unload_result = unload_result
        self.unloaded: list[tuple[Any, tuple[str, ...]]] = []

    async def async_unload_platforms(
        self, entry: Any, platforms: tuple[str, ...]
    ) -> bool:
        self.unloaded.append((entry, tuple(platforms)))
        return self.unload_result


class FakeHass:
    """Minimal Home Assistant instance for bootstrap tests."""

    def __init__(self, unload_result: bool = True) -> None:
        self.data: dict[str, Any] = {}
        self.http = FakeHttp()
        self.config_entries = FakeConfigEntries(unload_result)


def _setup(hass: FakeHass, entry: object | None = None) -> bool:
    return asyncio.run(tourmetry.async_setup_entry(hass, entry or object()))


def _unload(hass: FakeHass, entry: object) -> bool:
    return asyncio.run(tourmetry.async_unload_entry(hass, entry))


def test_setup_registers_static_path_and_panel_once(
    ha_calls: SimpleNamespace,
) -> None:
    hass = FakeHass()

    assert _setup(hass) is True

    assert len(hass.http.registered) == 1
    static_config = hass.http.registered[0][0]
    assert static_config.url_path == PANEL_STATIC_URL
    assert static_config.path == str(tourmetry.PANEL_DIR)
    assert static_config.cache_headers is False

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

    assert _setup(hass) is True
    assert len(hass.http.registered) == 1
    assert len(ha_calls.panel) == 1


def test_unload_removes_panel_and_setup_registers_it_again(
    ha_calls: SimpleNamespace,
) -> None:
    hass = FakeHass()
    entry = object()

    assert _setup(hass, entry) is True
    assert _unload(hass, entry) is True

    assert hass.config_entries.unloaded == [(entry, ())]
    assert ha_calls.removed == [PANEL_URL_PATH]
    assert hass.data[tourmetry.DOMAIN][tourmetry.DATA_PANEL_REGISTERED] is False
    assert hass.data[tourmetry.DOMAIN][tourmetry.DATA_STATIC_REGISTERED] is True

    assert _setup(hass, entry) is True
    assert len(hass.http.registered) == 1
    assert len(ha_calls.panel) == 2


def test_failed_platform_unload_keeps_panel(ha_calls: SimpleNamespace) -> None:
    hass = FakeHass(unload_result=False)

    assert _setup(hass) is True
    assert _unload(hass, object()) is False

    assert ha_calls.removed == []
    assert hass.data[tourmetry.DOMAIN][tourmetry.DATA_PANEL_REGISTERED] is True


def test_missing_frontend_assets_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    monkeypatch.setattr(tourmetry, "PANEL_DIR", tmp_path / "missing")
    hass = FakeHass()

    with pytest.raises(RuntimeError, match="frontend assets not found"):
        _setup(hass)
