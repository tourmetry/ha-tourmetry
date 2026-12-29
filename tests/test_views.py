"""Tests for the TourMetry HTTP views."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from custom_components.tourmetry.const import (
    CONF_ENTITY_BINDINGS,
    CONF_USABLE_BATTERY_KWH,
    CONF_VEHICLE_TYPE,
    DOMAIN,
    ROLE_ODOMETER,
    ROLE_TRACKER,
    VEHICLE_TYPE_EV,
)
from custom_components.tourmetry.influx import InfluxConnectionError
from custom_components.tourmetry.models import PreviewPoint, RolePreview
from custom_components.tourmetry.views import (
    TourmetryVehiclePreviewView,
    TourmetryVehiclesView,
)


class FakeSubentry:
    def __init__(self, title: str, data: dict[str, Any]) -> None:
        self.subentry_id = "vehicle-1"
        self.title = title
        self.data = data


class FakeEntry:
    def __init__(
        self,
        subentries: list[FakeSubentry],
        runtime_data: Any = None,
    ) -> None:
        self.subentries = subentries
        self.runtime_data = runtime_data

    def get_subentries_of_type(self, subentry_type: str) -> list[FakeSubentry]:
        del subentry_type
        return self.subentries


class FakeConfigEntries:
    def __init__(self, entries: list[FakeEntry]) -> None:
        self.entries = entries

    def async_entries(self, domain: str) -> list[FakeEntry]:
        assert domain == DOMAIN
        return self.entries


class FakePreviewClient:
    """Fake Influx client returning scripted previews or errors."""

    def __init__(self, results: dict[str, Any]) -> None:
        self.results = results

    async def async_preview_binding(self, binding: Any) -> RolePreview:
        result = self.results[binding.role]
        if isinstance(result, Exception):
            raise result
        return result


def _binding_dict(
    *,
    role: str,
    entity_id: str,
    measurement: str,
    fields: list[str],
    unit: str | None = None,
) -> dict[str, Any]:
    domain, object_id = entity_id.split(".", 1)
    return {
        "role": role,
        "entity_id": entity_id,
        "domain": domain,
        "object_id": object_id,
        "measurement": measurement,
        "fields": fields,
        "unit": unit,
    }


def _preview_subentry() -> FakeSubentry:
    return FakeSubentry(
        "ZIG-LO 10 E",
        {
            CONF_VEHICLE_TYPE: VEHICLE_TYPE_EV,
            CONF_USABLE_BATTERY_KWH: 90.0,
            CONF_ENTITY_BINDINGS: {
                ROLE_TRACKER: _binding_dict(
                    role=ROLE_TRACKER,
                    entity_id="device_tracker.car",
                    measurement="device_tracker.car",
                    fields=["latitude", "longitude"],
                ),
                ROLE_ODOMETER: _binding_dict(
                    role=ROLE_ODOMETER,
                    entity_id="sensor.car_odometer",
                    measurement="km",
                    fields=["value"],
                    unit="km",
                ),
            },
        },
    )


def test_vehicles_view_returns_vehicle_summaries_without_secrets() -> None:
    subentry = FakeSubentry(
        "ZIG-LO 10 E",
        {
            CONF_VEHICLE_TYPE: VEHICLE_TYPE_EV,
            CONF_USABLE_BATTERY_KWH: 90.0,
            CONF_ENTITY_BINDINGS: {
                "tracker": {
                    "entity_id": "device_tracker.car",
                    "measurement": "device_tracker.car",
                },
                "odometer": {
                    "entity_id": "sensor.car_odometer",
                    "measurement": "km",
                },
            },
        },
    )
    entry = FakeEntry([subentry])
    hass = SimpleNamespace(config_entries=FakeConfigEntries([entry]))
    request = SimpleNamespace(app={"hass": hass})

    result = asyncio.run(
        TourmetryVehiclesView().get(request)  # type: ignore[arg-type]
    )

    assert result == {
        "vehicles": [
            {
                "id": "vehicle-1",
                "name": "ZIG-LO 10 E",
                "vehicle_type": "ev",
                "usable_battery_kwh": 90.0,
                "tank_capacity_l": None,
                "roles": {
                    "tracker": {
                        "entity_id": "device_tracker.car",
                        "measurement": "device_tracker.car",
                    },
                    "odometer": {
                        "entity_id": "sensor.car_odometer",
                        "measurement": "km",
                    },
                },
            }
        ]
    }
    assert "password" not in str(result).lower()
    assert result["vehicles"][0]["tank_capacity_l"] is None


def test_preview_view_returns_live_samples() -> None:
    subentry = _preview_subentry()
    tracker_preview = RolePreview(
        binding=SimpleNamespace(
            role=ROLE_TRACKER,
            entity_id="device_tracker.car",
            measurement="device_tracker.car",
            fields=("latitude", "longitude"),
            unit=None,
        ),
        points=(
            PreviewPoint(
                timestamp=datetime(2026, 12, 27, 8, 47, tzinfo=UTC),
                values={"latitude": 50.879, "longitude": 9.14078},
            ),
        ),
    )
    odometer_preview = RolePreview(
        binding=SimpleNamespace(
            role=ROLE_ODOMETER,
            entity_id="sensor.car_odometer",
            measurement="km",
            fields=("value",),
            unit="km",
        ),
        points=(
            PreviewPoint(
                timestamp=datetime(2026, 12, 27, 8, 47, tzinfo=UTC),
                values={"value": 16855},
            ),
        ),
    )
    client = FakePreviewClient(
        {ROLE_TRACKER: tracker_preview, ROLE_ODOMETER: odometer_preview}
    )
    entry = FakeEntry([subentry], runtime_data=SimpleNamespace(client=client))
    hass = SimpleNamespace(config_entries=FakeConfigEntries([entry]))
    request = SimpleNamespace(app={"hass": hass})

    result = asyncio.run(
        TourmetryVehiclePreviewView().get(
            request,
            "vehicle-1",  # type: ignore[arg-type]
        )
    )

    assert result["vehicle"] == {
        "id": "vehicle-1",
        "name": "ZIG-LO 10 E",
        "vehicle_type": "ev",
    }
    assert result["roles"] == [
        {
            "role": ROLE_TRACKER,
            "entity_id": "device_tracker.car",
            "measurement": "device_tracker.car",
            "fields": ["latitude", "longitude"],
            "unit": None,
            "samples": [
                {
                    "timestamp": "2026-12-27T08:47:00+00:00",
                    "values": {"latitude": 50.879, "longitude": 9.14078},
                }
            ],
            "error": None,
        },
        {
            "role": ROLE_ODOMETER,
            "entity_id": "sensor.car_odometer",
            "measurement": "km",
            "fields": ["value"],
            "unit": "km",
            "samples": [
                {
                    "timestamp": "2026-12-27T08:47:00+00:00",
                    "values": {"value": 16855},
                }
            ],
            "error": None,
        },
    ]


def test_preview_view_reports_role_error_and_unknown_vehicle() -> None:
    subentry = _preview_subentry()
    client = FakePreviewClient(
        {
            ROLE_TRACKER: InfluxConnectionError("offline"),
            ROLE_ODOMETER: RolePreview(
                binding=SimpleNamespace(role=ROLE_ODOMETER),
                points=(),
            ),
        }
    )
    entry = FakeEntry([subentry], runtime_data=SimpleNamespace(client=client))
    hass = SimpleNamespace(config_entries=FakeConfigEntries([entry]))
    request = SimpleNamespace(app={"hass": hass})
    view = TourmetryVehiclePreviewView()

    result = asyncio.run(view.get(request, "vehicle-1"))  # type: ignore[arg-type]
    assert result["roles"][0]["error"] == "offline"
    assert result["roles"][0]["samples"] == []
    assert result["roles"][1]["samples"] == []
    assert result["roles"][1]["error"] is None

    missing = asyncio.run(
        view.get(request, "unknown")  # type: ignore[arg-type]
    )
    assert missing == {"error": "vehicle_not_found"}
