"""Home Assistant integration tests for TourMetry config and vehicle flows."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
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
    CONF_MAP_CUSTOM_ATTRIBUTION,
    CONF_MAP_CUSTOM_STYLE_URL,
    CONF_MAP_STYLE,
    CONF_MATCHING_ENABLED,
    CONF_MATCHING_PASSWORD,
    CONF_MATCHING_PROVIDER,
    CONF_MATCHING_TRIGGER,
    CONF_MATCHING_URL,
    CONF_MATCHING_USERNAME,
    CONF_MATCHING_VERIFY_SSL,
    CONF_ODOMETER_ENTITY_ID,
    CONF_PASSWORD,
    CONF_TRACKER_ENTITY_ID,
    CONF_URL,
    CONF_USABLE_BATTERY_KWH,
    CONF_USERNAME,
    CONF_VEHICLE_TYPE,
    CONF_VERIFY_SSL,
    DOMAIN,
    MAP_STYLE_CUSTOM,
    MAP_STYLE_OPENFREEMAP_DARK,
    MAP_STYLE_OPENFREEMAP_LIBERTY,
    ROLE_BATTERY_LEVEL,
    ROLE_ODOMETER,
    ROLE_TRACKER,
    SUBENTRY_TYPE_VEHICLE,
    VEHICLE_TYPE_EV,
)
from custom_components.tourmetry.map_matching import MapMatchingError, MatchResult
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


def _vehicle_type_input() -> dict[str, Any]:
    return {
        "name": "ZIG-LO 10 E",
        CONF_VEHICLE_TYPE: VEHICLE_TYPE_EV,
    }


def _vehicle_entities_input() -> dict[str, Any]:
    return {
        CONF_TRACKER_ENTITY_ID: TRACKER_ENTITY,
        CONF_ODOMETER_ENTITY_ID: ODOMETER_ENTITY,
        CONF_BATTERY_LEVEL_ENTITY_ID: BATTERY_ENTITY,
        CONF_USABLE_BATTERY_KWH: 90.0,
    }


def _sample_preview_mock() -> AsyncMock:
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
    return AsyncMock(
        return_value=(
            {ROLE_TRACKER: tracker, ROLE_ODOMETER: odometer},
            previews,
        )
    )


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

    # The initial flow continues directly with the first vehicle setup.
    next_flow = result.get("next_flow")
    assert next_flow is not None
    hass.config_entries.subentries.async_abort(next_flow[1])

    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.data[CONF_URL] == "http://influx.local:8086"
    assert entry.data[CONF_DATABASE] == "homeassistant"
    return entry


def _ev_preview_mock_with_battery() -> AsyncMock:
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
    battery = EntityBinding.create(
        role=ROLE_BATTERY_LEVEL,
        entity_id=BATTERY_ENTITY,
        measurement="%",
        fields=("value",),
        unit="%",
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
        ROLE_BATTERY_LEVEL: RolePreview(
            binding=battery,
            points=(
                PreviewPoint(
                    timestamp=datetime(2026, 12, 27, 8, 47, tzinfo=UTC),
                    values={"value": 63},
                ),
            ),
        ),
    }
    return AsyncMock(
        return_value=(
            {
                ROLE_TRACKER: tracker,
                ROLE_ODOMETER: odometer,
                ROLE_BATTERY_LEVEL: battery,
            },
            previews,
        )
    )


async def _add_vehicle(
    hass: HomeAssistant,
    entry: config_entries.ConfigEntry,
    preview_mock: AsyncMock | None = None,
) -> tuple[Any, AsyncMock]:
    preview_mock = preview_mock or _sample_preview_mock()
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
            result["flow_id"], _vehicle_type_input()
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "entities"

        result = await hass.config_entries.subentries.async_configure(
            result["flow_id"], _vehicle_entities_input()
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "confirm"

        result = await hass.config_entries.subentries.async_configure(
            result["flow_id"], {}
        )

    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "ZIG-LO 10 E"

    updated = hass.config_entries.async_get_entry(entry.entry_id)
    subentries = updated.get_subentries_of_type(SUBENTRY_TYPE_VEHICLE)
    assert len(subentries) == 1
    return subentries[0], preview_mock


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
    subentry, preview_mock = await _add_vehicle(hass, entry)

    assert subentry.title == "ZIG-LO 10 E"
    assert subentry.unique_id == TRACKER_ENTITY
    assert subentry.data[CONF_VEHICLE_TYPE] == VEHICLE_TYPE_EV
    assert subentry.data[CONF_USABLE_BATTERY_KWH] == 90.0
    assert subentry.data[CONF_ENTITY_BINDINGS][ROLE_TRACKER]["measurement"] == (
        TRACKER_ENTITY
    )
    assert subentry.data[CONF_ENTITY_BINDINGS][ROLE_ODOMETER]["measurement"] == ("km")
    assert preview_mock.await_count == 1


async def test_reconfigure_keeps_subentries_and_password(
    hass: HomeAssistant,
) -> None:
    entry = await _create_entry(hass)
    await _add_vehicle(hass, entry)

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


async def test_vehicle_preview_api_returns_live_samples(
    hass: HomeAssistant, hass_client: Any
) -> None:
    entry = await _create_entry(hass)
    subentry, _ = await _add_vehicle(hass, entry)

    def preview_for(binding: EntityBinding) -> RolePreview:
        if binding.role == ROLE_TRACKER:
            values = {"latitude": 50.879, "longitude": 9.14078}
        else:
            values = {"value": 16855}
        return RolePreview(
            binding=binding,
            points=(
                PreviewPoint(
                    timestamp=datetime(2026, 12, 27, 8, 47, tzinfo=UTC),
                    values=values,
                ),
            ),
        )

    with patch(
        "custom_components.tourmetry.influx.InfluxDB1Client.async_preview_binding",
        new=AsyncMock(side_effect=preview_for),
    ):
        client = await hass_client()
        response = await client.get(
            f"/api/tourmetry/vehicles/{subentry.subentry_id}/preview"
        )

    assert response.status == 200
    payload = await response.json()
    assert payload["vehicle"]["name"] == "ZIG-LO 10 E"
    roles = {role["role"]: role for role in payload["roles"]}
    assert set(roles) == {ROLE_TRACKER, ROLE_ODOMETER}
    assert roles[ROLE_TRACKER]["samples"][0]["values"] == {
        "latitude": 50.879,
        "longitude": 9.14078,
    }
    assert roles[ROLE_ODOMETER]["samples"][0]["values"] == {"value": 16855}


async def test_trip_sync_merge_split_and_persistence(
    hass: HomeAssistant, hass_client: Any
) -> None:
    entry = await _create_entry(hass)
    subentry, _ = await _add_vehicle(hass, entry, _ev_preview_mock_with_battery())
    base = (datetime.now(UTC) - timedelta(days=1)).replace(
        hour=8, minute=0, second=0, microsecond=0
    )

    def at(minutes: float) -> datetime:
        return base + timedelta(minutes=minutes)

    def tracker_point(minutes: float, latitude: float) -> PreviewPoint:
        return PreviewPoint(
            timestamp=at(minutes),
            values={"latitude": latitude, "longitude": 9.0},
        )

    def value_point(minutes: float, value: float) -> PreviewPoint:
        return PreviewPoint(timestamp=at(minutes), values={"value": value})

    scripted = {
        ROLE_TRACKER: [
            tracker_point(0, 50.0),
            tracker_point(5, 50.0),
            tracker_point(10, 50.01),
            tracker_point(12, 50.02),
            tracker_point(30, 50.02),
            tracker_point(35, 50.03),
            tracker_point(38, 50.04),
            tracker_point(55, 50.04),
            tracker_point(60, 50.05),
            tracker_point(63, 50.06),
        ],
        ROLE_ODOMETER: [
            value_point(5, 100.0),
            value_point(12, 102.0),
            value_point(30, 102.0),
            value_point(38, 105.0),
            value_point(55, 105.0),
            value_point(63, 108.0),
        ],
        ROLE_BATTERY_LEVEL: [
            value_point(3, 80.0),
            value_point(11, 76.0),
            value_point(29, 76.0),
            value_point(37, 70.0),
            value_point(54, 70.0),
            value_point(62, 67.0),
        ],
    }

    async def fetch_for(
        binding: EntityBinding, start: datetime, end: datetime
    ) -> list[PreviewPoint]:
        del start, end
        return list(scripted.get(binding.role, []))

    client = await hass_client()
    vehicle_id = subentry.subentry_id
    with patch(
        "custom_components.tourmetry.influx.InfluxDB1Client.async_fetch_binding",
        new=AsyncMock(side_effect=fetch_for),
    ):
        response = await client.post(f"/api/tourmetry/vehicles/{vehicle_id}/sync")
        assert response.status == 200
        sync_payload = await response.json()
        assert sync_payload["status"] == "ok"
        assert sync_payload["legs"] == 3
        assert sync_payload["journeys"] == 3

        response = await client.get(f"/api/tourmetry/vehicles/{vehicle_id}/journeys")
        assert response.status == 200
        listing = await response.json()
        assert listing["last_sync"] == sync_payload["last_sync"]
        journeys = sorted(listing["journeys"], key=lambda journey: journey["start"])
        assert len(journeys) == 3
        assert journeys[0]["distance_m"] == 2000.0
        assert journeys[0]["electric_energy_kwh"] == 3.6
        assert journeys[0]["electric_consumption_kwh_100km"] == 180.0

        filtered_length = await client.get(
            f"/api/tourmetry/vehicles/{vehicle_id}/journeys",
            params={"min_distance_m": "2500"},
        )
        assert filtered_length.status == 200
        filtered_length_payload = await filtered_length.json()
        assert filtered_length_payload["total"] == 2
        assert all(
            item["distance_m"] >= 2500 for item in filtered_length_payload["journeys"]
        )

        filtered_date = await client.get(
            f"/api/tourmetry/vehicles/{vehicle_id}/journeys",
            params={"from": at(30).isoformat(), "to": at(55).isoformat()},
        )
        assert filtered_date.status == 200
        filtered_date_payload = await filtered_date.json()
        assert filtered_date_payload["total"] == 1
        assert filtered_date_payload["journeys"][0]["start"] == at(30).isoformat()

        invalid_filter = await client.get(
            f"/api/tourmetry/vehicles/{vehicle_id}/journeys",
            params={"from": at(40).isoformat(), "to": at(30).isoformat()},
        )
        assert invalid_filter.status == 400
        assert (await invalid_filter.json())["error"] == "invalid_filter"

        detail_response = await client.get(
            f"/api/tourmetry/journeys/{journeys[0]['id']}"
        )
        assert detail_response.status == 200
        detail = await detail_response.json()
        assert detail["id"] == journeys[0]["id"]
        assert len(detail["legs"]) == 1

        merge_response = await client.post(
            "/api/tourmetry/journeys/merge",
            json={"journey_ids": [journeys[0]["id"], journeys[1]["id"]]},
        )
        assert merge_response.status == 200
        merged = (await merge_response.json())["journey"]
        assert merged["merged"] is True
        assert merged["distance_m"] == 5000.0
        assert merged["electric_energy_kwh"] == 9.0
        assert len(merged["legs"]) == 2
        assert len(merged["stops"]) == 1

        split_response = await client.post(
            f"/api/tourmetry/journeys/{merged['id']}/split"
        )
        assert split_response.status == 200
        split_payload = await split_response.json()
        assert len(split_payload["journeys"]) == 2

        listing_response = await client.get(
            f"/api/tourmetry/vehicles/{vehicle_id}/journeys"
        )
        listing = await listing_response.json()
        assert len(listing["journeys"]) == 3

        merge_response = await client.post(
            "/api/tourmetry/journeys/merge",
            json={"journey_ids": [journeys[0]["id"], journeys[1]["id"]]},
        )
        assert merge_response.status == 200
        merged = (await merge_response.json())["journey"]

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    reloaded = hass.config_entries.async_get_entry(entry.entry_id)
    assert reloaded.state is ConfigEntryState.LOADED
    reloaded_listing = reloaded.runtime_data.manager.list_journeys(vehicle_id)
    assert len(reloaded_listing["journeys"]) == 2
    persisted_merged = reloaded.runtime_data.manager.get_journey(merged["id"])
    assert persisted_merged["merged"] is True
    assert len(persisted_merged["legs"]) == 2


async def test_map_options_flow_and_settings_api(
    hass: HomeAssistant, hass_client: Any
) -> None:
    entry = await _create_entry(hass)
    client = await hass_client()

    response = await client.get("/api/tourmetry/settings")
    assert response.status == 200
    payload = await response.json()
    assert payload["map"]["style"] == MAP_STYLE_OPENFREEMAP_LIBERTY
    assert payload["map"]["style_url"] == (
        "https://tiles.openfreemap.org/styles/liberty"
    )
    assert payload["map"]["preset"] is True
    assert payload["matching"] == {
        "enabled": False,
        "configured": False,
        "provider": "valhalla",
        "trigger": "manual",
    }

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "init"
    assert set(result["menu_options"]) == {"map", "matching"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "map"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "map"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_MAP_STYLE: MAP_STYLE_OPENFREEMAP_DARK,
            CONF_MAP_CUSTOM_STYLE_URL: "",
            CONF_MAP_CUSTOM_ATTRIBUTION: "",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    updated = hass.config_entries.async_get_entry(entry.entry_id)
    assert updated.options[CONF_MAP_STYLE] == MAP_STYLE_OPENFREEMAP_DARK

    response = await client.get("/api/tourmetry/settings")
    payload = await response.json()
    assert payload["map"]["style"] == MAP_STYLE_OPENFREEMAP_DARK
    assert payload["map"]["style_url"] == ("https://tiles.openfreemap.org/styles/dark")

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "map"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_MAP_STYLE: MAP_STYLE_CUSTOM,
            CONF_MAP_CUSTOM_STYLE_URL: "not-a-url",
            CONF_MAP_CUSTOM_ATTRIBUTION: "",
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_MAP_CUSTOM_STYLE_URL: "invalid_custom_url"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_MAP_STYLE: MAP_STYLE_CUSTOM,
            CONF_MAP_CUSTOM_STYLE_URL: "https://maps.example.test/style.json",
            CONF_MAP_CUSTOM_ATTRIBUTION: "© Example Maps",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    response = await client.get("/api/tourmetry/settings")
    payload = await response.json()
    assert payload["map"] == {
        "style": MAP_STYLE_CUSTOM,
        "style_url": "https://maps.example.test/style.json",
        "attribution": "© Example Maps",
        "provider": "custom",
        "preset": False,
    }
    assert payload["matching"] == {
        "enabled": False,
        "configured": False,
        "provider": "valhalla",
        "trigger": "manual",
    }
    assert "password" not in str(payload).lower()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "matching"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "matching"
    invalid = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_MATCHING_ENABLED: True,
            CONF_MATCHING_PROVIDER: "valhalla",
            CONF_MATCHING_URL: "https://user:pass@valhalla.example.test",
            CONF_MATCHING_USERNAME: "tourmetry",
            CONF_MATCHING_PASSWORD: "matching-secret",
            CONF_MATCHING_VERIFY_SSL: False,
            CONF_MATCHING_TRIGGER: "manual",
        },
    )
    assert invalid["type"] is FlowResultType.FORM
    assert invalid["errors"] == {CONF_MATCHING_URL: "invalid_matching_url"}

    saved = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_MATCHING_ENABLED: True,
            CONF_MATCHING_PROVIDER: "valhalla",
            CONF_MATCHING_URL: "https://valhalla.example.test/prefix/",
            CONF_MATCHING_USERNAME: "tourmetry",
            CONF_MATCHING_PASSWORD: "matching-secret",
            CONF_MATCHING_VERIFY_SSL: False,
            CONF_MATCHING_TRIGGER: "on_open",
        },
    )
    assert saved["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    updated = hass.config_entries.async_get_entry(entry.entry_id)
    assert updated.options[CONF_MATCHING_URL] == (
        "https://valhalla.example.test/prefix"
    )
    assert updated.options[CONF_MATCHING_PASSWORD] == "matching-secret"
    assert updated.options[CONF_MAP_STYLE] == MAP_STYLE_CUSTOM

    response = await client.get("/api/tourmetry/settings")
    payload = await response.json()
    assert payload["matching"] == {
        "enabled": True,
        "configured": True,
        "provider": "valhalla",
        "trigger": "on_open",
    }
    assert "matching-secret" not in str(payload)
    assert "valhalla.example.test" not in str(payload)
    assert "tourmetry" not in str(payload["matching"])


async def test_split_leg_api_at_internal_stop(
    hass: HomeAssistant, hass_client: Any
) -> None:
    entry = await _create_entry(hass)
    subentry, _ = await _add_vehicle(hass, entry, _ev_preview_mock_with_battery())
    base = (datetime.now(UTC) - timedelta(days=1)).replace(
        hour=8, minute=0, second=0, microsecond=0
    )

    def at(minutes: float) -> datetime:
        return base + timedelta(minutes=minutes)

    scripted = {
        ROLE_TRACKER: [
            PreviewPoint(
                timestamp=at(0),
                values={"latitude": 50.0, "longitude": 9.0},
            ),
            PreviewPoint(
                timestamp=at(5),
                values={"latitude": 50.01, "longitude": 9.0},
            ),
            PreviewPoint(
                timestamp=at(15),
                values={"latitude": 50.01, "longitude": 9.0},
            ),
            PreviewPoint(
                timestamp=at(20),
                values={"latitude": 50.02, "longitude": 9.0},
            ),
        ],
        ROLE_ODOMETER: [
            PreviewPoint(timestamp=at(0), values={"value": 100.0}),
            PreviewPoint(timestamp=at(5), values={"value": 101.0}),
            PreviewPoint(timestamp=at(15), values={"value": 101.0}),
            PreviewPoint(timestamp=at(20), values={"value": 102.0}),
        ],
        ROLE_BATTERY_LEVEL: [
            PreviewPoint(timestamp=at(0), values={"value": 84.0}),
            PreviewPoint(timestamp=at(4), values={"value": 80.0}),
            PreviewPoint(timestamp=at(10), values={"value": 78.0}),
            PreviewPoint(timestamp=at(18.5), values={"value": 76.0}),
        ],
    }

    async def fetch_for(
        binding: EntityBinding, start: datetime, end: datetime
    ) -> list[PreviewPoint]:
        del start, end
        return list(scripted.get(binding.role, []))

    client = await hass_client()
    vehicle_id = subentry.subentry_id
    with patch(
        "custom_components.tourmetry.influx.InfluxDB1Client.async_fetch_binding",
        new=AsyncMock(side_effect=fetch_for),
    ):
        sync_response = await client.post(f"/api/tourmetry/vehicles/{vehicle_id}/sync")
        assert sync_response.status == 200
        assert (await sync_response.json())["journeys"] == 1

        listing_response = await client.get(
            f"/api/tourmetry/vehicles/{vehicle_id}/journeys"
        )
        listing = await listing_response.json()
        assert listing["total"] == 1
        assert listing["has_more"] is False
        journey_id = listing["journeys"][0]["id"]

        detail_response = await client.get(f"/api/tourmetry/journeys/{journey_id}")
        detail = await detail_response.json()
        leg = detail["legs"][0]
        assert len(leg["stops"]) == 1
        stop = leg["stops"][0]

        split_response = await client.post(
            f"/api/tourmetry/journeys/{journey_id}/split-leg",
            json={"leg_id": leg["id"], "stop_id": stop["id"]},
        )
        assert split_response.status == 200
        split_payload = await split_response.json()
        assert len(split_payload["journeys"]) == 2

        listing_response = await client.get(
            f"/api/tourmetry/vehicles/{vehicle_id}/journeys"
        )
        listing = await listing_response.json()
        assert listing["total"] == 2
        assert len(listing["journeys"]) == 2
        newest = listing["journeys"][0]
        assert newest["previous_stop"]["id"] == stop["id"]


async def test_map_matching_api_options_and_secret_handling(
    hass: HomeAssistant, hass_client: Any
) -> None:
    entry = await _create_entry(hass)
    subentry, _ = await _add_vehicle(hass, entry, _ev_preview_mock_with_battery())
    base = (datetime.now(UTC) - timedelta(days=1)).replace(
        hour=8, minute=0, second=0, microsecond=0
    )

    def at(minutes: float) -> datetime:
        return base + timedelta(minutes=minutes)

    scripted = {
        ROLE_TRACKER: [
            PreviewPoint(
                timestamp=at(0),
                values={"latitude": 50.0, "longitude": 9.0},
            ),
            PreviewPoint(
                timestamp=at(5),
                values={"latitude": 50.01, "longitude": 9.0},
            ),
            PreviewPoint(
                timestamp=at(10),
                values={"latitude": 50.02, "longitude": 9.0},
            ),
        ],
        ROLE_ODOMETER: [
            PreviewPoint(timestamp=at(0), values={"value": 100.0}),
            PreviewPoint(timestamp=at(5), values={"value": 101.0}),
            PreviewPoint(timestamp=at(10), values={"value": 102.0}),
        ],
        ROLE_BATTERY_LEVEL: [
            PreviewPoint(timestamp=at(0), values={"value": 84.0}),
            PreviewPoint(timestamp=at(9), values={"value": 78.0}),
        ],
    }

    async def fetch_for(
        binding: EntityBinding, start: datetime, end: datetime
    ) -> list[PreviewPoint]:
        del start, end
        return list(scripted.get(binding.role, []))

    client = await hass_client()
    vehicle_id = subentry.subentry_id
    with patch(
        "custom_components.tourmetry.influx.InfluxDB1Client.async_fetch_binding",
        new=AsyncMock(side_effect=fetch_for),
    ):
        sync_response = await client.post(f"/api/tourmetry/vehicles/{vehicle_id}/sync")
        assert sync_response.status == 200
        assert (await sync_response.json())["journeys"] == 1

    listing_response = await client.get(
        f"/api/tourmetry/vehicles/{vehicle_id}/journeys"
    )
    listing = await listing_response.json()
    journey_id = listing["journeys"][0]["id"]

    disabled = await client.post(f"/api/tourmetry/journeys/{journey_id}/match", json={})
    assert disabled.status == 400
    assert (await disabled.json())["error"] == "matching_disabled"

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "matching"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_MATCHING_ENABLED: True,
            CONF_MATCHING_PROVIDER: "valhalla",
            CONF_MATCHING_URL: "https://valhalla.example.test",
            CONF_MATCHING_USERNAME: "tourmetry",
            CONF_MATCHING_PASSWORD: "matching-secret",
            CONF_MATCHING_VERIFY_SSL: False,
            CONF_MATCHING_TRIGGER: "manual",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    updated_entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert updated_entry.options[CONF_MATCHING_ENABLED] is True
    assert updated_entry.options[CONF_MATCHING_URL] == "https://valhalla.example.test"

    detail_response = await client.get(f"/api/tourmetry/journeys/{journey_id}")
    detail = await detail_response.json()
    assert detail["matching"]["status"] == "unmatched"
    assert detail["matching"]["needs_match"] is True
    assert detail["legs"][0]["matching"]["status"] == "unmatched"
    assert len(detail["legs"][0]["track"]) == 3
    assert "geometry" not in detail["legs"][0]["matching"]

    match_result = MatchResult(
        geometry=(
            (50.0, 9.0),
            (50.005, 9.0),
            (50.01, 9.0),
            (50.02, 9.0),
        ),
        distance_m=2500.0,
        provider="valhalla",
    )
    matcher = AsyncMock(return_value=match_result)
    with patch(
        "custom_components.tourmetry.map_matching.MapMatcher.async_match",
        new=matcher,
    ):
        matcher.side_effect = MapMatchingError(
            "implausible_result",
            "Matched route ends too far from the raw track",
            details={
                "check": "endpoint_drift",
                "start_drift_m": 4.0,
                "end_drift_m": 2446.2,
                "tolerance_m": 2000.0,
                "raw_distance_m": 3335.8,
                "matched_distance_m": 5800.0,
                "geometry_distance_m": 5782.0,
                "raw_points": 3,
                "geometry_points": 4,
            },
        )
        failed_response = await client.post(
            f"/api/tourmetry/journeys/{journey_id}/match", json={}
        )
        assert failed_response.status == 200
        failed = await failed_response.json()
        assert failed["result"]["status"] == "failed"
        assert failed["result"]["legs"][0]["error"] == "implausible_result"
        assert failed["result"]["legs"][0]["details"]["check"] == "endpoint_drift"
        assert failed["result"]["legs"][0]["details"]["end_drift_m"] == 2446.2
        assert failed["journey"]["matching"]["status"] == "unmatched"
        assert failed["journey"]["legs"][0]["matching"]["status"] == "unmatched"
        assert len(failed["journey"]["legs"][0]["track"]) == 3
        assert "geometry" not in failed["journey"]["legs"][0]["matching"]
        assert matcher.await_count == 1

        matcher.side_effect = None
        matched_response = await client.post(
            f"/api/tourmetry/journeys/{journey_id}/match", json={}
        )
        assert matched_response.status == 200
        matched = await matched_response.json()
        assert matched["result"]["status"] == "matched"
        assert matched["journey"]["matching"]["all_matched"] is True
        leg = matched["journey"]["legs"][0]
        assert leg["matching"]["status"] == "matched"
        assert leg["matching"]["used_for_distance"] is False
        assert len(leg["matching"]["geometry"]) == 4
        assert len(leg["track"]) == 3
        assert leg["distance_m"] == 2000.0
        assert leg["distance_source"] == "odometer"
        assert matcher.await_count == 2

        cached_response = await client.post(
            f"/api/tourmetry/journeys/{journey_id}/match", json={}
        )
        cached = await cached_response.json()
        assert cached["result"]["status"] == "unchanged"
        assert cached["result"]["legs"][0]["status"] == "cached"
        assert matcher.await_count == 2

        forced_response = await client.post(
            f"/api/tourmetry/journeys/{journey_id}/match", json={"force": True}
        )
        forced = await forced_response.json()
        assert forced["result"]["status"] == "matched"
        assert matcher.await_count == 3

    settings_response = await client.get("/api/tourmetry/settings")
    settings = await settings_response.json()
    assert settings["matching"] == {
        "enabled": True,
        "configured": True,
        "provider": "valhalla",
        "trigger": "manual",
    }
    assert "matching-secret" not in str(settings)
    assert "valhalla.example.test" not in str(settings)

    reloaded = await client.get(f"/api/tourmetry/journeys/{journey_id}")
    persisted = await reloaded.json()
    assert persisted["matching"]["all_matched"] is True
    assert len(persisted["legs"][0]["matching"]["geometry"]) == 4
