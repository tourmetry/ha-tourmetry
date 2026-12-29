"""Home Assistant integration tests for TourMetry config and vehicle flows."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.tourmetry.const import (
    CONF_BATTERY_LEVEL_ENTITY_ID,
    CONF_DATABASE,
    CONF_ENTITY_BINDINGS,
    CONF_ODOMETER_ENTITY_ID,
    CONF_PASSWORD,
    CONF_TRACKER_ENTITY_ID,
    CONF_URL,
    CONF_USABLE_BATTERY_KWH,
    CONF_USERNAME,
    CONF_VEHICLE_TYPE,
    CONF_VERIFY_SSL,
    DOMAIN,
    ROLE_ODOMETER,
    ROLE_TRACKER,
    SUBENTRY_TYPE_VEHICLE,
    VEHICLE_TYPE_EV,
)
from custom_components.tourmetry.models import (
    EntityBinding,
    PreviewPoint,
    RolePreview,
)

TRACKER_ENTITY = "device_tracker.grundstuck_zig_lo_10_e_device_tracker"
ODOMETER_ENTITY = "sensor.zig_lo_10_e_odometer"
BATTERY_ENTITY = "sensor.zig_lo_10_e_state_of_charge"

INFLUX_INPUT = {
    CONF_URL: "http://influx.local:8086",
    CONF_DATABASE: "homeassistant",
    CONF_USERNAME: "road",
    CONF_PASSWORD: "secret",
    CONF_VERIFY_SSL: True,
}


def _vehicle_input() -> dict[str, Any]:
    return {
        "name": "ZIG-LO 10 E",
        CONF_VEHICLE_TYPE: VEHICLE_TYPE_EV,
        CONF_TRACKER_ENTITY_ID: TRACKER_ENTITY,
        CONF_ODOMETER_ENTITY_ID: ODOMETER_ENTITY,
        CONF_BATTERY_LEVEL_ENTITY_ID: BATTERY_ENTITY,
        CONF_USABLE_BATTERY_KWH: 90.0,
    }


async def _create_entry(hass: HomeAssistant) -> config_entries.ConfigEntry:
    """Create a TourMetry config entry through the real config flow."""
    with patch(
        "custom_components.tourmetry.config_flow."
        "InfluxDB1Client.async_validate_connection",
        new=AsyncMock(return_value=None),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["type"] is FlowResultType.FORM
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], INFLUX_INPUT
        )

    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "TourMetry"

    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.data[CONF_URL] == "http://influx.local:8086"
    assert entry.data[CONF_DATABASE] == "homeassistant"
    return entry


async def test_influx_config_flow_creates_loaded_entry(
    hass: HomeAssistant,
) -> None:
    entry = await _create_entry(hass)

    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.client.config.database == "homeassistant"


async def test_vehicles_api_returns_empty_list(
    hass: HomeAssistant, hass_client: Any
) -> None:
    await _create_entry(hass)
    client = await hass_client()

    response = await client.get("/api/tourmetry/vehicles")

    assert response.status == 200
    assert await response.json() == {"vehicles": []}


async def test_vehicle_subentry_flow_previews_and_saves(
    hass: HomeAssistant,
) -> None:
    entry = await _create_entry(hass)

    tracker = EntityBinding.create(
        role=ROLE_TRACKER,
        entity_id=TRACKER_ENTITY,
        measurement=TRACKER_ENTITY,
        fields=("latitude", "longitude"),
    )
    odometer = EntityBinding.create(
        role=ROLE_ODOMETER,
        entity_id=ODOMETER_ENTITY,
        measurement="km",
        fields=("value",),
        unit="km",
    )
    previews = {
        ROLE_TRACKER: RolePreview(
            binding=tracker,
            points=(
                PreviewPoint(
                    timestamp=datetime(2026, 12, 27, 8, 47, tzinfo=UTC),
                    values={"latitude": 50.879, "longitude": 9.14078},
                ),
            ),
        ),
        ROLE_ODOMETER: RolePreview(
            binding=odometer,
            points=(
                PreviewPoint(
                    timestamp=datetime(2026, 12, 27, 8, 47, tzinfo=UTC),
                    values={"value": 16855},
                ),
            ),
        ),
    }
    preview_mock = AsyncMock(
        return_value=(
            {
                ROLE_TRACKER: tracker,
                ROLE_ODOMETER: odometer,
            },
            previews,
        )
    )

    with patch(
        "custom_components.tourmetry.config_flow.async_preview_vehicle",
        new=preview_mock,
    ):
        result = await hass.config_entries.subentries.async_init(
            (entry.entry_id, SUBENTRY_TYPE_VEHICLE),
            context={"source": config_entries.SOURCE_USER},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "user"

        result = await hass.config_entries.subentries.async_configure(
            result["flow_id"], _vehicle_input()
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "confirm"
        assert (
            "`device_tracker.grundstuck_zig_lo_10_e_device_tracker`"
            in (result["description_placeholders"]["summary"])
        )

        result = await hass.config_entries.subentries.async_configure(
            result["flow_id"], {}
        )

    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "ZIG-LO 10 E"

    updated = hass.config_entries.async_get_entry(entry.entry_id)
    subentries = updated.get_subentries_of_type(SUBENTRY_TYPE_VEHICLE)
    assert len(subentries) == 1
    subentry = subentries[0]
    assert subentry.title == "ZIG-LO 10 E"
    assert subentry.unique_id == TRACKER_ENTITY
    assert subentry.data[CONF_VEHICLE_TYPE] == VEHICLE_TYPE_EV
    assert subentry.data[CONF_USABLE_BATTERY_KWH] == 90.0
    assert subentry.data[CONF_ENTITY_BINDINGS][ROLE_TRACKER] == (tracker.as_dict())
    assert subentry.data[CONF_ENTITY_BINDINGS][ROLE_ODOMETER] == (odometer.as_dict())
    assert preview_mock.await_count == 1


async def test_reconfigure_keeps_subentries_and_password(
    hass: HomeAssistant,
) -> None:
    entry = await _create_entry(hass)

    tracker = EntityBinding.create(
        role=ROLE_TRACKER,
        entity_id=TRACKER_ENTITY,
        measurement=TRACKER_ENTITY,
        fields=("latitude", "longitude"),
    )
    preview_mock = AsyncMock(
        return_value=(
            {ROLE_TRACKER: tracker},
            {
                ROLE_TRACKER: RolePreview(
                    binding=tracker,
                    points=(
                        PreviewPoint(
                            timestamp=datetime(2026, 12, 27, 8, 47, tzinfo=UTC),
                            values={"latitude": 50.879, "longitude": 9.14078},
                        ),
                    ),
                )
            },
        )
    )
    with patch(
        "custom_components.tourmetry.config_flow.async_preview_vehicle",
        new=preview_mock,
    ):
        result = await hass.config_entries.subentries.async_init(
            (entry.entry_id, SUBENTRY_TYPE_VEHICLE),
            context={"source": config_entries.SOURCE_USER},
        )
        result = await hass.config_entries.subentries.async_configure(
            result["flow_id"], _vehicle_input()
        )
        result = await hass.config_entries.subentries.async_configure(
            result["flow_id"], {}
        )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY

    with patch(
        "custom_components.tourmetry.config_flow."
        "InfluxDB1Client.async_validate_connection",
        new=AsyncMock(return_value=None),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={
                "source": config_entries.SOURCE_RECONFIGURE,
                "entry_id": entry.entry_id,
            },
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "reconfigure"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_URL: "http://a0d7b954-influxdb:8086",
                CONF_DATABASE: "homeassistant",
                CONF_USERNAME: "road",
                CONF_PASSWORD: "",
                CONF_VERIFY_SSL: True,
            },
        )

    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"

    updated = hass.config_entries.async_get_entry(entry.entry_id)
    assert updated.data[CONF_URL] == "http://a0d7b954-influxdb:8086"
    assert updated.data[CONF_PASSWORD] == "secret"
    assert updated.state is ConfigEntryState.LOADED
    assert updated.runtime_data.client.config.url == ("http://a0d7b954-influxdb:8086")
    subentries = updated.get_subentries_of_type(SUBENTRY_TYPE_VEHICLE)
    assert len(subentries) == 1
    assert subentries[0].title == "ZIG-LO 10 E"
