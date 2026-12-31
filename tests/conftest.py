"""Shared test fixtures and lightweight Home Assistant stubs."""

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


class HomeAssistantView:
    """Minimal HomeAssistantView base for API view tests."""

    requires_auth = True

    def json(self, data: Any, status_code: int = 200, headers: Any = None) -> Any:
        del status_code, headers
        return data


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


def async_get_clientsession(hass: Any, verify_ssl: bool = True) -> Any:
    """Return the fake session attached to the test hass instance."""
    del verify_ssl
    return getattr(hass, "session", None)


class FakeStore:
    """In-memory Home Assistant Store placeholder."""

    def __init__(self, hass: Any, version: int, key: str) -> None:
        self.hass = hass
        self.version = version
        self.key = key

    def _storage(self) -> dict[str, Any]:
        if not hasattr(self.hass, "storage_data"):
            self.hass.storage_data = {}
        return self.hass.storage_data

    async def async_load(self) -> Any:
        return self._storage().get(self.key)

    async def async_save(self, data: Any) -> None:
        self._storage()[self.key] = data


def callback(func: Any) -> Any:
    """Pass through for the Home Assistant callback decorator."""
    return func


class HomeAssistant:
    """Minimal type placeholder for annotations."""


class ConfigEntry:
    """Minimal type placeholder for annotations."""


class ConfigEntryError(Exception):
    """Stand-in for homeassistant.exceptions.ConfigEntryError."""


SOURCE_USER = "user"


class FlowType:
    """Minimal FlowType enum placeholder."""

    CONFIG_SUBENTRIES_FLOW = "config_subentries_flow"


class SubentryFlowContext(dict):
    """Minimal SubentryFlowContext placeholder."""


class OptionsFlow:
    """Minimal OptionsFlow base for config flow unit tests."""

    config_entry: Any = None

    def async_create_entry(self, *, title: str, data: dict[str, Any]) -> dict[str, Any]:
        return {"type": "create_entry", "title": title, "data": data}

    def async_show_form(
        self,
        *,
        step_id: str,
        data_schema: Any = None,
        errors: dict[str, str] | None = None,
        description_placeholders: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        return {
            "type": "form",
            "step_id": step_id,
            "data_schema": data_schema,
            "errors": errors or {},
            "description_placeholders": description_placeholders or {},
        }

    def async_show_menu(
        self,
        *,
        step_id: str,
        menu_options: list[str],
        description_placeholders: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        return {
            "type": "menu",
            "step_id": step_id,
            "menu_options": list(menu_options),
            "description_placeholders": description_placeholders or {},
        }


class ConfigFlow:
    """Minimal ConfigFlow base for config flow unit tests."""

    def __init_subclass__(cls, *, domain: str | None = None, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        cls.domain = domain

    def __init__(self) -> None:
        self._entries: list[Any] = []
        self.hass: Any = None
        self.context: dict[str, Any] = {}
        self._reconfigure_entry: Any = None
        self._last_suggested_values: Any = None

    def _async_current_entries(self) -> list[Any]:
        return self._entries

    def async_abort(self, *, reason: str) -> dict[str, Any]:
        return {"type": "abort", "reason": reason}

    def async_create_entry(self, *, title: str, data: dict[str, Any]) -> dict[str, Any]:
        return {"type": "create_entry", "title": title, "data": data}

    def async_show_form(
        self,
        *,
        step_id: str,
        data_schema: Any = None,
        errors: dict[str, str] | None = None,
        description_placeholders: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        return {
            "type": "form",
            "step_id": step_id,
            "data_schema": data_schema,
            "errors": errors or {},
            "description_placeholders": description_placeholders or {},
        }

    def add_suggested_values_to_schema(self, schema: Any, values: Any) -> Any:
        self._last_suggested_values = values
        return schema

    def _get_reconfigure_entry(self) -> Any:
        return self._reconfigure_entry

    def async_update_reload_and_abort(
        self, entry: Any, *, data: Any = None, **kwargs: Any
    ) -> dict[str, Any]:
        return {
            "type": "abort",
            "reason": kwargs.get("reason", "reconfigure_successful"),
            "entry": entry,
            "data": data,
        }


class ConfigSubentryFlow:
    """Minimal ConfigSubentryFlow base for subentry flow unit tests."""

    def __init__(self) -> None:
        self.hass: Any = None
        self._entry: Any = None

    def _get_entry(self) -> Any:
        return self._entry

    def async_abort(self, *, reason: str) -> dict[str, Any]:
        return {"type": "abort", "reason": reason}

    def async_create_entry(
        self,
        *,
        title: str,
        data: dict[str, Any],
        unique_id: str | None = None,
    ) -> dict[str, Any]:
        return {
            "type": "create_entry",
            "title": title,
            "data": data,
            "unique_id": unique_id,
        }

    def async_show_form(
        self,
        *,
        step_id: str,
        data_schema: Any = None,
        errors: dict[str, str] | None = None,
        description_placeholders: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        return {
            "type": "form",
            "step_id": step_id,
            "data_schema": data_schema,
            "errors": errors or {},
            "description_placeholders": description_placeholders or {},
        }

    def add_suggested_values_to_schema(self, schema: Any, values: Any) -> Any:
        del values
        return schema


ConfigFlowResult = dict[str, Any]
SubentryFlowResult = dict[str, Any]


class _Selector:
    """Minimal selector placeholder accepted by voluptuous schemas."""

    def __init__(self, config: Any = None) -> None:
        self.config = config

    def __call__(self, value: Any) -> Any:
        return value


class EntitySelectorConfig:
    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs


class EntitySelector(_Selector):
    pass


class TextSelectorConfig:
    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs


class TextSelector(_Selector):
    pass


class TextSelectorType:
    PASSWORD = "password"


class NumberSelectorConfig:
    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs


class NumberSelector(_Selector):
    pass


class NumberSelectorMode:
    BOX = "box"


class SelectSelectorConfig:
    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs


class SelectSelector(_Selector):
    pass


class SelectSelectorMode:
    DROPDOWN = "dropdown"


class BooleanSelector(_Selector):
    pass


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
    exceptions = types.ModuleType("homeassistant.exceptions")
    helpers = types.ModuleType("homeassistant.helpers")
    helpers.__path__ = []  # type: ignore[attr-defined]
    selector_module = types.ModuleType("homeassistant.helpers.selector")
    aiohttp_client = types.ModuleType("homeassistant.helpers.aiohttp_client")
    storage_module = types.ModuleType("homeassistant.helpers.storage")

    panel_custom.async_register_panel = async_register_panel
    frontend.async_remove_panel = async_remove_panel
    http.StaticPathConfig = FakeStaticPathConfig
    http.HomeAssistantView = HomeAssistantView

    config_entries.ConfigEntry = ConfigEntry
    config_entries.ConfigFlow = ConfigFlow
    config_entries.ConfigFlowResult = ConfigFlowResult
    config_entries.OptionsFlow = OptionsFlow
    config_entries.ConfigSubentryFlow = ConfigSubentryFlow
    config_entries.SubentryFlowResult = SubentryFlowResult
    config_entries.SOURCE_USER = SOURCE_USER
    config_entries.FlowType = FlowType
    config_entries.SubentryFlowContext = SubentryFlowContext

    exceptions.ConfigEntryError = ConfigEntryError

    core.HomeAssistant = HomeAssistant
    core.callback = callback

    selector_module.BooleanSelector = BooleanSelector
    selector_module.EntitySelector = EntitySelector
    selector_module.EntitySelectorConfig = EntitySelectorConfig
    selector_module.NumberSelector = NumberSelector
    selector_module.NumberSelectorConfig = NumberSelectorConfig
    selector_module.NumberSelectorMode = NumberSelectorMode
    selector_module.SelectSelector = SelectSelector
    selector_module.SelectSelectorConfig = SelectSelectorConfig
    selector_module.SelectSelectorMode = SelectSelectorMode
    selector_module.TextSelector = TextSelector
    selector_module.TextSelectorConfig = TextSelectorConfig
    selector_module.TextSelectorType = TextSelectorType

    aiohttp_client.async_get_clientsession = async_get_clientsession
    storage_module.Store = FakeStore

    components.panel_custom = panel_custom
    components.frontend = frontend
    components.http = http
    helpers.selector = selector_module
    helpers.aiohttp_client = aiohttp_client
    helpers.storage = storage_module
    ha.components = components
    ha.core = core
    ha.config_entries = config_entries
    ha.exceptions = exceptions
    ha.helpers = helpers

    sys.modules["homeassistant"] = ha
    sys.modules["homeassistant.components"] = components
    sys.modules["homeassistant.components.panel_custom"] = panel_custom
    sys.modules["homeassistant.components.frontend"] = frontend
    sys.modules["homeassistant.components.http"] = http
    sys.modules["homeassistant.core"] = core
    sys.modules["homeassistant.config_entries"] = config_entries
    sys.modules["homeassistant.exceptions"] = exceptions
    sys.modules["homeassistant.helpers"] = helpers
    sys.modules["homeassistant.helpers.selector"] = selector_module
    sys.modules["homeassistant.helpers.aiohttp_client"] = aiohttp_client
    sys.modules["homeassistant.helpers.storage"] = storage_module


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
