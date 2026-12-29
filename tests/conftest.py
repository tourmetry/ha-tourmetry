"""Shared test fixtures and lightweight Home Assistant stubs for M0 tests."""

from __future__ import annotations

import sys
import types
from types import SimpleNamespace
from typing import Any

import pytest

PANEL_CALLS: list[dict[str, Any]] = []
STATIC_CALLS: list[list[Any]] = []
REMOVED_PANELS: list[str] = []


class FakeStaticPathConfig:
    """Stand-in for homeassistant.components.http.StaticPathConfig."""

    def __init__(self, url_path: str, path: str, *, cache_headers: bool = True) -> None:
        self.url_path = url_path
        self.path = path
        self.cache_headers = cache_headers


async def async_register_panel(hass: Any, **kwargs: Any) -> None:
    """Record panel registrations instead of touching the frontend."""
    del hass
    PANEL_CALLS.append(kwargs)


def async_remove_panel(
    hass: Any, frontend_url_path: str, *, warn_if_unknown: bool = True
) -> None:
    """Record panel removals instead of touching the frontend."""
    del hass, warn_if_unknown
    REMOVED_PANELS.append(frontend_url_path)


class HomeAssistant:
    """Minimal type placeholder for annotations."""


class ConfigEntry:
    """Minimal type placeholder for annotations."""


class ConfigFlow:
    """Minimal ConfigFlow base for config flow unit tests."""

    def __init_subclass__(cls, *, domain: str | None = None, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        cls.domain = domain

    def __init__(self) -> None:
        self._entries: list[Any] = []

    def _async_current_entries(self) -> list[Any]:
        return self._entries

    def async_abort(self, *, reason: str) -> dict[str, Any]:
        return {"type": "abort", "reason": reason}

    def async_create_entry(self, *, title: str, data: dict[str, Any]) -> dict[str, Any]:
        return {"type": "create_entry", "title": title, "data": data}


ConfigFlowResult = dict[str, Any]


def _install_home_assistant_stubs() -> None:
    """Install fake Home Assistant modules before the integration is imported."""
    if "homeassistant" in sys.modules:
        return

    ha = types.ModuleType("homeassistant")
    ha.__path__ = []  # type: ignore[attr-defined]
    components = types.ModuleType("homeassistant.components")
    components.__path__ = []  # type: ignore[attr-defined]
    panel_custom = types.ModuleType("homeassistant.components.panel_custom")
    frontend = types.ModuleType("homeassistant.components.frontend")
    http = types.ModuleType("homeassistant.components.http")
    core = types.ModuleType("homeassistant.core")
    config_entries = types.ModuleType("homeassistant.config_entries")

    panel_custom.async_register_panel = async_register_panel
    frontend.async_remove_panel = async_remove_panel
    http.StaticPathConfig = FakeStaticPathConfig

    config_entries.ConfigEntry = ConfigEntry
    config_entries.ConfigFlow = ConfigFlow
    config_entries.ConfigFlowResult = ConfigFlowResult

    core.HomeAssistant = HomeAssistant

    components.panel_custom = panel_custom
    components.frontend = frontend
    components.http = http
    ha.components = components
    ha.core = core
    ha.config_entries = config_entries

    sys.modules["homeassistant"] = ha
    sys.modules["homeassistant.components"] = components
    sys.modules["homeassistant.components.panel_custom"] = panel_custom
    sys.modules["homeassistant.components.frontend"] = frontend
    sys.modules["homeassistant.components.http"] = http
    sys.modules["homeassistant.core"] = core
    sys.modules["homeassistant.config_entries"] = config_entries


_install_home_assistant_stubs()


@pytest.fixture(autouse=True)
def _reset_stub_state() -> None:
    """Reset recorded calls before each test."""
    PANEL_CALLS.clear()
    STATIC_CALLS.clear()
    REMOVED_PANELS.clear()


@pytest.fixture
def ha_calls() -> SimpleNamespace:
    """Expose calls recorded by the Home Assistant stubs."""
    return SimpleNamespace(
        panel=PANEL_CALLS,
        static=STATIC_CALLS,
        removed=REMOVED_PANELS,
    )
