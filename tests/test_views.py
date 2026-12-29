"""Tests for the TourMetry HTTP views."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

from custom_components.tourmetry.const import (
    CONF_ENTITY_BINDINGS,
    CONF_USABLE_BATTERY_KWH,
    CONF_VEHICLE_TYPE,
    DOMAIN,
    VEHICLE_TYPE_EV,
)
from custom_components.tourmetry.views import TourmetryVehiclesView


class FakeSubentry:
    def __init__(self, title: str, data: dict[str, Any]) -> None:
        self.subentry_id = "vehicle-1"
        self.title = title
        self.data = data


class FakeEntry:
    def __init__(self, subentries: list[FakeSubentry]) -> None:
        self.subentries = subentries

    def get_subentries_of_type(self, subentry_type: str) -> list[FakeSubentry]:
        del subentry_type
        return self.subentries


class FakeConfigEntries:
    def __init__(self, entries: list[FakeEntry]) -> None:
        self.entries = entries

    def async_entries(self, domain: str) -> list[FakeEntry]:
        assert domain == DOMAIN
        return self.entries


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
