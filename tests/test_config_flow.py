"""Tests for the TourMetry config and vehicle subentry flows."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest

from custom_components.tourmetry import config_flow as config_flow_module
from custom_components.tourmetry.config_flow import (
    TourmetryConfigFlow,
    VehicleSubentryFlow,
)
from custom_components.tourmetry.const import (
    CONF_BATTERY_LEVEL_ENTITY_ID,
    CONF_DATABASE,
    CONF_ENTITY_BINDINGS,
    CONF_NAME,
    CONF_ODOMETER_ENTITY_ID,
    CONF_PASSWORD,
    CONF_TANK_CAPACITY_L,
    CONF_TRACKER_ENTITY_ID,
    CONF_URL,
    CONF_USABLE_BATTERY_KWH,
    CONF_USERNAME,
    CONF_VEHICLE_TYPE,
    CONF_VERIFY_SSL,
    ROLE_BATTERY_LEVEL,
    ROLE_ODOMETER,
    ROLE_TRACKER,
    SUBENTRY_TYPE_VEHICLE,
    VEHICLE_TYPE_EV,
)
from custom_components.tourmetry.influx import (
    InfluxAuthError,
    InfluxConnectionError,
    InfluxDatabaseError,
)
from custom_components.tourmetry.influx_addon import InfluxAddonSuggestion
from custom_components.tourmetry.models import (
    EntityBinding,
    PreviewPoint,
    RolePreview,
)
from custom_components.tourmetry.vehicle_setup import VehicleSetupError

INFLUX_DATA = {
    CONF_URL: "http://influx.local:8086",
    CONF_DATABASE: "homeassistant",
    CONF_USERNAME: "road",
    CONF_PASSWORD: "secret",
    CONF_VERIFY_SSL: True,
}

TRACKER_ENTITY = "device_tracker.car"
ODOMETER_ENTITY = "sensor.car_odometer"
BATTERY_ENTITY = "sensor.car_battery"


class FakeStates:
    """Fake state machine returning configured states."""

    def __init__(self, states: dict[str, Any] | None = None) -> None:
        self._states = states or {}

    def get(self, entity_id: str) -> Any:
        return self._states.get(entity_id)


class FakeHass:
    """Minimal hass object for flow tests."""

    def __init__(self, states: dict[str, Any] | None = None) -> None:
        self.session = object()
        self.states = FakeStates(states)
        self.config = SimpleNamespace(language="en")


class FakeSubentry:
    """Fake vehicle subentry."""

    def __init__(
        self,
        *,
        title: str = "Car",
        data: dict[str, Any] | None = None,
        unique_id: str | None = None,
        subentry_id: str = "subentry-1",
    ) -> None:
        self.title = title
        self.data = data or {}
        self.unique_id = unique_id
        self.subentry_id = subentry_id


class FakeEntry:
    """Fake config entry with subentries."""

    def __init__(
        self,
        data: dict[str, Any] | None = None,
        subentries: list[FakeSubentry] | None = None,
    ) -> None:
        self.data = data if data is not None else dict(INFLUX_DATA)
        self.subentries = subentries or []
        self.runtime_data: Any = None
        self.entry_id = "entry-1"

    def get_subentries_of_type(self, subentry_type: str) -> list[FakeSubentry]:
        assert subentry_type == SUBENTRY_TYPE_VEHICLE
        return self.subentries


def _config_flow(hass: FakeHass | None = None) -> TourmetryConfigFlow:
    flow = TourmetryConfigFlow()
    flow.hass = hass or FakeHass()
    return flow


def _vehicle_flow(
    *,
    subentries: list[FakeSubentry] | None = None,
    states: dict[str, Any] | None = None,
) -> VehicleSubentryFlow:
    flow = VehicleSubentryFlow()
    flow.hass = FakeHass(states=states)
    flow._entry = FakeEntry(subentries=subentries)
    return flow


def _sample_data_and_previews() -> tuple[
    dict[str, EntityBinding], dict[str, RolePreview]
]:
    bindings = {
        ROLE_TRACKER: EntityBinding.create(
            role=ROLE_TRACKER,
            entity_id=TRACKER_ENTITY,
            measurement="device_tracker.car",
            fields=("latitude", "longitude"),
        ),
        ROLE_ODOMETER: EntityBinding.create(
            role=ROLE_ODOMETER,
            entity_id=ODOMETER_ENTITY,
            measurement="km",
            fields=("value",),
            unit="km",
        ),
        ROLE_BATTERY_LEVEL: EntityBinding.create(
            role=ROLE_BATTERY_LEVEL,
            entity_id=BATTERY_ENTITY,
            measurement="%",
            fields=("value",),
            unit="%",
        ),
    }
    previews = {
        ROLE_TRACKER: RolePreview(
            binding=bindings[ROLE_TRACKER],
            points=(
                PreviewPoint(
                    timestamp=datetime(2026, 12, 27, 8, 47, tzinfo=UTC),
                    values={"latitude": 50.879, "longitude": 9.14078},
                ),
            ),
        ),
        ROLE_ODOMETER: RolePreview(
            binding=bindings[ROLE_ODOMETER],
            points=(
                PreviewPoint(
                    timestamp=datetime(2026, 12, 27, 8, 47, tzinfo=UTC),
                    values={"value": 16855},
                ),
            ),
        ),
        ROLE_BATTERY_LEVEL: RolePreview(
            binding=bindings[ROLE_BATTERY_LEVEL],
            points=(
                PreviewPoint(
                    timestamp=datetime(2026, 12, 27, 8, 47, tzinfo=UTC),
                    values={"value": 30},
                ),
            ),
        ),
    }
    return bindings, previews


def _valid_vehicle_input(**overrides: Any) -> dict[str, Any]:
    data = {
        CONF_NAME: "ZIG-LO 10 E",
        CONF_VEHICLE_TYPE: VEHICLE_TYPE_EV,
        CONF_TRACKER_ENTITY_ID: TRACKER_ENTITY,
        CONF_ODOMETER_ENTITY_ID: ODOMETER_ENTITY,
        CONF_BATTERY_LEVEL_ENTITY_ID: BATTERY_ENTITY,
        CONF_USABLE_BATTERY_KWH: 90.0,
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# InfluxDB config flow


def test_influx_flow_shows_initial_form() -> None:
    result = asyncio.run(_config_flow().async_step_user())

    assert result["type"] == "form"
    assert result["step_id"] == "user"
    assert result["errors"] == {}


def test_influx_flow_creates_entry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_validate(self: Any) -> None:
        del self

    monkeypatch.setattr(
        config_flow_module.InfluxDB1Client,
        "async_validate_connection",
        fake_validate,
    )
    flow = _config_flow()

    result = asyncio.run(
        flow.async_step_user(
            {
                CONF_URL: "http://influx.local:8086/",
                CONF_DATABASE: "homeassistant",
                CONF_USERNAME: "road",
                CONF_PASSWORD: "secret",
                CONF_VERIFY_SSL: True,
            }
        )
    )

    assert result == {
        "type": "create_entry",
        "title": "TourMetry",
        "data": {
            CONF_URL: "http://influx.local:8086",
            CONF_DATABASE: "homeassistant",
            CONF_USERNAME: "road",
            CONF_PASSWORD: "secret",
            CONF_VERIFY_SSL: True,
        },
    }


@pytest.mark.parametrize(
    "url",
    ["", "influx.local", "ftp://influx.local", "http://u:p@influx.local"],
)
def test_influx_flow_rejects_invalid_url(url: str) -> None:
    flow = _config_flow()

    result = asyncio.run(
        flow.async_step_user(
            {
                CONF_URL: url,
                CONF_DATABASE: "homeassistant",
            }
        )
    )

    assert result["type"] == "form"
    assert result["errors"] == {CONF_URL: "invalid_url"}


@pytest.mark.parametrize(
    ("exception", "error_key", "error_value"),
    [
        (InfluxAuthError("denied"), "base", "invalid_auth"),
        (InfluxDatabaseError("missing"), CONF_DATABASE, "database_not_found"),
        (InfluxConnectionError("offline"), "base", "cannot_connect"),
    ],
)
def test_influx_flow_maps_connection_errors(
    monkeypatch: pytest.MonkeyPatch,
    exception: Exception,
    error_key: str,
    error_value: str,
) -> None:
    async def fake_validate(self: Any) -> None:
        del self
        raise exception

    monkeypatch.setattr(
        config_flow_module.InfluxDB1Client,
        "async_validate_connection",
        fake_validate,
    )
    flow = _config_flow()

    result = asyncio.run(
        flow.async_step_user(
            {
                CONF_URL: "http://influx.local:8086",
                CONF_DATABASE: "homeassistant",
            }
        )
    )

    assert result["type"] == "form"
    assert result["errors"] == {error_key: error_value}


def test_influx_flow_aborts_when_entry_exists() -> None:
    flow = _config_flow()
    flow._entries.append(object())

    result = asyncio.run(flow.async_step_user())

    assert result == {"type": "abort", "reason": "single_instance_allowed"}


def test_influx_flow_suggests_detected_addon_connection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    suggestion = InfluxAddonSuggestion(
        url="http://a0d7b954-influxdb:8086",
        database="homeassistant",
        addon_name="InfluxDB",
    )
    monkeypatch.setattr(
        config_flow_module,
        "async_suggest_influx_addon",
        lambda hass: suggestion,
    )
    flow = _config_flow()

    result = asyncio.run(flow.async_step_user())

    assert result["type"] == "form"
    assert flow._last_suggested_values == {
        CONF_URL: "http://a0d7b954-influxdb:8086",
        CONF_DATABASE: "homeassistant",
    }


def test_reconfigure_suggestions_do_not_echo_password() -> None:
    flow = _config_flow()
    flow._reconfigure_entry = FakeEntry()

    result = asyncio.run(flow.async_step_reconfigure())

    assert result["type"] == "form"
    assert result["step_id"] == "reconfigure"
    assert flow._last_suggested_values == {
        CONF_URL: "http://influx.local:8086",
        CONF_DATABASE: "homeassistant",
        CONF_USERNAME: "road",
        CONF_VERIFY_SSL: True,
    }
    assert CONF_PASSWORD not in flow._last_suggested_values


def test_reconfigure_keeps_password_when_left_blank(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_validate(self: Any) -> None:
        del self

    monkeypatch.setattr(
        config_flow_module.InfluxDB1Client,
        "async_validate_connection",
        fake_validate,
    )
    entry = FakeEntry()
    flow = _config_flow()
    flow._reconfigure_entry = entry

    result = asyncio.run(
        flow.async_step_reconfigure(
            {
                CONF_URL: "http://a0d7b954-influxdb:8086",
                CONF_DATABASE: "homeassistant",
                CONF_USERNAME: "road",
                CONF_PASSWORD: "",
                CONF_VERIFY_SSL: True,
            }
        )
    )

    assert result["type"] == "abort"
    assert result["reason"] == "reconfigure_successful"
    assert result["entry"] is entry
    assert result["data"] == {
        CONF_URL: "http://a0d7b954-influxdb:8086",
        CONF_DATABASE: "homeassistant",
        CONF_USERNAME: "road",
        CONF_PASSWORD: "secret",
        CONF_VERIFY_SSL: True,
    }


def test_reconfigure_accepts_new_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_validate(self: Any) -> None:
        del self

    monkeypatch.setattr(
        config_flow_module.InfluxDB1Client,
        "async_validate_connection",
        fake_validate,
    )
    flow = _config_flow()
    flow._reconfigure_entry = FakeEntry()

    result = asyncio.run(
        flow.async_step_reconfigure(
            {
                CONF_URL: "http://a0d7b954-influxdb:8086",
                CONF_DATABASE: "homeassistant",
                CONF_USERNAME: "road",
                CONF_PASSWORD: "new-secret",
                CONF_VERIFY_SSL: True,
            }
        )
    )

    assert result["type"] == "abort"
    assert result["data"][CONF_PASSWORD] == "new-secret"


def test_reconfigure_shows_connection_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_validate(self: Any) -> None:
        del self
        raise InfluxConnectionError("offline")

    monkeypatch.setattr(
        config_flow_module.InfluxDB1Client,
        "async_validate_connection",
        fake_validate,
    )
    flow = _config_flow()
    flow._reconfigure_entry = FakeEntry()

    result = asyncio.run(
        flow.async_step_reconfigure(
            {
                CONF_URL: "http://a0d7b954-influxdb:8086",
                CONF_DATABASE: "homeassistant",
                CONF_USERNAME: "road",
                CONF_PASSWORD: "new-secret",
                CONF_VERIFY_SSL: True,
            }
        )
    )

    assert result["type"] == "form"
    assert result["step_id"] == "reconfigure"
    assert result["errors"] == {"base": "cannot_connect"}
    assert flow._last_suggested_values[CONF_URL] == ("http://a0d7b954-influxdb:8086")
    assert CONF_PASSWORD not in flow._last_suggested_values


def test_config_flow_exposes_vehicle_subentry_type() -> None:
    supported = TourmetryConfigFlow.async_get_supported_subentry_types(
        FakeEntry()  # type: ignore[arg-type]
    )

    assert supported == {SUBENTRY_TYPE_VEHICLE: VehicleSubentryFlow}


# ---------------------------------------------------------------------------
# Vehicle subentry flow


def test_vehicle_flow_shows_initial_form() -> None:
    result = asyncio.run(_vehicle_flow().async_step_user())

    assert result["type"] == "form"
    assert result["step_id"] == "user"
    assert result["errors"] == {}


def test_vehicle_flow_previews_and_creates_subentry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bindings, previews = _sample_data_and_previews()
    captured: dict[str, Any] = {}

    async def fake_preview(
        client: Any,
        requested: dict[str, Any],
        unit_hints: dict[str, str | None],
    ) -> tuple[dict[str, EntityBinding], dict[str, RolePreview]]:
        captured["client"] = client
        captured["requested"] = requested
        captured["unit_hints"] = unit_hints
        return bindings, previews

    monkeypatch.setattr(config_flow_module, "async_preview_vehicle", fake_preview)
    states = {
        ODOMETER_ENTITY: SimpleNamespace(attributes={"unit_of_measurement": "km"}),
        BATTERY_ENTITY: SimpleNamespace(attributes={"unit_of_measurement": "%"}),
    }
    flow = _vehicle_flow(states=states)

    confirm = asyncio.run(flow.async_step_user(_valid_vehicle_input()))

    assert confirm["type"] == "form"
    assert confirm["step_id"] == "confirm"
    assert confirm["errors"] == {}
    placeholders = confirm["description_placeholders"]
    assert placeholders["name"] == "ZIG-LO 10 E"
    assert "`device_tracker.car`" in placeholders["summary"]
    assert "`km`" in placeholders["summary"]
    assert "16855 km" in placeholders["summary"]
    assert captured["unit_hints"] == {
        ODOMETER_ENTITY: "km",
        BATTERY_ENTITY: "%",
    }

    created = asyncio.run(flow.async_step_confirm({}))

    assert created["type"] == "create_entry"
    assert created["title"] == "ZIG-LO 10 E"
    assert created["unique_id"] == TRACKER_ENTITY
    data = created["data"]
    assert data[CONF_VEHICLE_TYPE] == VEHICLE_TYPE_EV
    assert data[CONF_TRACKER_ENTITY_ID] == TRACKER_ENTITY
    assert data[CONF_ODOMETER_ENTITY_ID] == ODOMETER_ENTITY
    assert data[CONF_BATTERY_LEVEL_ENTITY_ID] == BATTERY_ENTITY
    assert data[CONF_USABLE_BATTERY_KWH] == 90.0
    assert CONF_NAME not in data
    assert data[CONF_ENTITY_BINDINGS] == {
        role: binding.as_dict() for role, binding in bindings.items()
    }


def test_vehicle_flow_accepts_optional_capacities_omitted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bindings, previews = _sample_data_and_previews()

    async def fake_preview(
        client: Any,
        requested: dict[str, Any],
        unit_hints: dict[str, str | None],
    ) -> tuple[dict[str, EntityBinding], dict[str, RolePreview]]:
        del client, requested, unit_hints
        return {ROLE_TRACKER: bindings[ROLE_TRACKER]}, {
            ROLE_TRACKER: previews[ROLE_TRACKER]
        }

    monkeypatch.setattr(config_flow_module, "async_preview_vehicle", fake_preview)
    flow = _vehicle_flow()
    user_input = _valid_vehicle_input()
    user_input.pop(CONF_USABLE_BATTERY_KWH)
    user_input.pop(CONF_ODOMETER_ENTITY_ID)
    user_input.pop(CONF_BATTERY_LEVEL_ENTITY_ID)

    assert asyncio.run(flow.async_step_user(user_input))["step_id"] == "confirm"
    created = asyncio.run(flow.async_step_confirm({}))

    assert CONF_USABLE_BATTERY_KWH not in created["data"]
    assert CONF_TANK_CAPACITY_L not in created["data"]
    assert created["data"][CONF_ENTITY_BINDINGS].keys() == {ROLE_TRACKER}


def test_vehicle_flow_reports_mapping_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_preview(
        client: Any,
        requested: dict[str, Any],
        unit_hints: dict[str, str | None],
    ) -> tuple[dict[str, EntityBinding], dict[str, RolePreview]]:
        del client, requested, unit_hints
        raise VehicleSetupError(ROLE_ODOMETER, "not found")

    monkeypatch.setattr(config_flow_module, "async_preview_vehicle", fake_preview)
    flow = _vehicle_flow()

    result = asyncio.run(flow.async_step_user(_valid_vehicle_input()))

    assert result["type"] == "form"
    assert result["step_id"] == "user"
    assert result["errors"] == {CONF_ODOMETER_ENTITY_ID: "mapping_not_found"}


@pytest.mark.parametrize(
    ("overrides", "error_key", "error_value"),
    [
        ({CONF_NAME: "  "}, CONF_NAME, "invalid_name"),
        (
            {CONF_VEHICLE_TYPE: "boat"},
            CONF_VEHICLE_TYPE,
            "invalid_vehicle_type",
        ),
        (
            {CONF_TRACKER_ENTITY_ID: "sensor.not_a_tracker"},
            CONF_TRACKER_ENTITY_ID,
            "invalid_entity",
        ),
        (
            {CONF_ODOMETER_ENTITY_ID: "device_tracker.not_a_sensor"},
            CONF_ODOMETER_ENTITY_ID,
            "invalid_entity",
        ),
    ],
)
def test_vehicle_flow_validates_input(
    overrides: dict[str, Any], error_key: str, error_value: str
) -> None:
    flow = _vehicle_flow()

    result = asyncio.run(flow.async_step_user(_valid_vehicle_input(**overrides)))

    assert result["type"] == "form"
    assert result["errors"][error_key] == error_value


def test_vehicle_flow_aborts_on_duplicate_tracker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bindings, previews = _sample_data_and_previews()

    async def fake_preview(
        client: Any,
        requested: dict[str, Any],
        unit_hints: dict[str, str | None],
    ) -> tuple[dict[str, EntityBinding], dict[str, RolePreview]]:
        del client, requested, unit_hints
        return bindings, previews

    monkeypatch.setattr(config_flow_module, "async_preview_vehicle", fake_preview)
    existing = FakeSubentry(title="Car", unique_id=TRACKER_ENTITY)
    flow = _vehicle_flow(subentries=[existing])

    assert (
        asyncio.run(flow.async_step_user(_valid_vehicle_input()))["step_id"]
        == "confirm"
    )
    result = asyncio.run(flow.async_step_confirm({}))

    assert result == {"type": "abort", "reason": "already_configured"}


def test_vehicle_flow_confirm_without_pending_returns_to_user_form() -> None:
    result = asyncio.run(_vehicle_flow().async_step_confirm({}))

    assert result["type"] == "form"
    assert result["step_id"] == "user"
