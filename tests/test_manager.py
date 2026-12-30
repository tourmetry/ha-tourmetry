"""Tests for trip synchronization, persistence and journey merging."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from custom_components.tourmetry.const import (
    CONF_ENTITY_BINDINGS,
    CONF_USABLE_BATTERY_KWH,
    CONF_VEHICLE_TYPE,
    ROLE_BATTERY_LEVEL,
    ROLE_ODOMETER,
    ROLE_TRACKER,
    STOP_KIND_CHARGING,
    STOP_KIND_STOP,
    SUBENTRY_TYPE_VEHICLE,
    VEHICLE_TYPE_EV,
)
from custom_components.tourmetry.influx import InfluxConnectionError
from custom_components.tourmetry.manager import (
    JourneyOperationError,
    TourmetryManager,
    VehicleNotFoundError,
)
from custom_components.tourmetry.models import (
    EntityBinding,
    PreviewPoint,
)

BASE = datetime(2026, 12, 27, 8, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)


def _at(minutes: float) -> datetime:
    return BASE + timedelta(minutes=minutes)


def _tracker_point(timestamp: datetime, latitude: float) -> PreviewPoint:
    return PreviewPoint(
        timestamp=timestamp,
        values={"latitude": latitude, "longitude": 9.0},
    )


def _value_point(timestamp: datetime, value: float) -> PreviewPoint:
    return PreviewPoint(timestamp=timestamp, values={"value": value})


def _scripted_data() -> dict[str, list[PreviewPoint]]:
    return {
        ROLE_TRACKER: [
            _tracker_point(_at(0), 50.0),
            _tracker_point(_at(5), 50.0),
            _tracker_point(_at(10), 50.01),
            _tracker_point(_at(12), 50.02),
            _tracker_point(_at(30), 50.02),
            _tracker_point(_at(35), 50.03),
            _tracker_point(_at(38), 50.04),
            _tracker_point(_at(55), 50.04),
            _tracker_point(_at(60), 50.05),
            _tracker_point(_at(63), 50.06),
        ],
        ROLE_ODOMETER: [
            _value_point(_at(5), 100.0),
            _value_point(_at(12), 102.0),
            _value_point(_at(30), 102.0),
            _value_point(_at(38), 105.0),
            _value_point(_at(55), 105.0),
            _value_point(_at(63), 108.0),
        ],
        ROLE_BATTERY_LEVEL: [
            _value_point(_at(3), 80.0),
            _value_point(_at(11), 76.0),
            _value_point(_at(29), 76.0),
            _value_point(_at(37), 70.0),
            _value_point(_at(54), 70.0),
            _value_point(_at(62), 67.0),
        ],
    }


class FakeStore:
    """In-memory store with load/save calls."""

    def __init__(self, data: dict[str, Any] | None = None) -> None:
        self.data = data
        self.saves = 0

    async def async_load(self) -> dict[str, Any] | None:
        return self.data

    async def async_save(self, data: dict[str, Any]) -> None:
        self.data = data
        self.saves += 1


class FakeClient:
    """Fake Influx client returning scripted series by role."""

    def __init__(
        self,
        data: dict[str, list[PreviewPoint]] | None = None,
        *,
        error: Exception | None = None,
    ) -> None:
        self.data = data or {}
        self.error = error
        self.calls: list[tuple[str, datetime, datetime]] = []

    async def async_fetch_binding(
        self,
        binding: EntityBinding,
        start: datetime,
        end: datetime,
    ) -> list[PreviewPoint]:
        self.calls.append((binding.role, start, end))
        if self.error is not None:
            raise self.error
        return [
            point
            for point in self.data.get(binding.role, [])
            if start <= point.timestamp < end
        ]


class FakeSubentry:
    def __init__(self, vehicle_id: str = "vehicle-1") -> None:
        tracker = EntityBinding.create(
            role=ROLE_TRACKER,
            entity_id="device_tracker.car",
            measurement="device_tracker.car",
            fields=("latitude", "longitude"),
        )
        odometer = EntityBinding.create(
            role=ROLE_ODOMETER,
            entity_id="sensor.car_odometer",
            measurement="km",
            fields=("value",),
            unit="km",
        )
        battery = EntityBinding.create(
            role=ROLE_BATTERY_LEVEL,
            entity_id="sensor.car_battery",
            measurement="%",
            fields=("value",),
            unit="%",
        )
        self.subentry_id = vehicle_id
        self.title = "Test Car"
        self.unique_id = "device_tracker.car"
        self.data = {
            CONF_VEHICLE_TYPE: VEHICLE_TYPE_EV,
            CONF_USABLE_BATTERY_KWH: 90.0,
            CONF_ENTITY_BINDINGS: {
                ROLE_TRACKER: tracker.as_dict(),
                ROLE_ODOMETER: odometer.as_dict(),
                ROLE_BATTERY_LEVEL: battery.as_dict(),
            },
        }


class FakeEntry:
    def __init__(self, subentries: list[FakeSubentry]) -> None:
        self.subentries = subentries

    def get_subentries_of_type(self, subentry_type: str) -> list[FakeSubentry]:
        assert subentry_type == SUBENTRY_TYPE_VEHICLE
        return self.subentries


class FakeConfigEntries:
    def __init__(self, entry: FakeEntry) -> None:
        self.entry = entry

    def async_get_entry(self, entry_id: str) -> FakeEntry:
        assert entry_id == "entry-1"
        return self.entry


class FakeHass:
    def __init__(self, subentries: list[FakeSubentry] | None = None) -> None:
        self.config_entries = FakeConfigEntries(
            FakeEntry(subentries if subentries is not None else [FakeSubentry()])
        )


def _manager(
    *,
    client: FakeClient | None = None,
    store: FakeStore | None = None,
    hass: FakeHass | None = None,
) -> tuple[TourmetryManager, FakeStore]:
    actual_store = store or FakeStore()
    manager = TourmetryManager(
        hass or FakeHass(),  # type: ignore[arg-type]
        "entry-1",
        client or FakeClient(_scripted_data()),  # type: ignore[arg-type]
        store=actual_store,  # type: ignore[arg-type]
    )
    return manager, actual_store


def test_sync_detects_legs_and_builds_journeys() -> None:
    manager, store = _manager()
    asyncio.run(manager.async_load())

    result = asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))

    assert result["legs"] == 3
    assert result["journeys"] == 3
    assert result["last_sync"] == NOW.isoformat()
    assert store.saves == 1

    listing = manager.list_journeys("vehicle-1")
    assert listing["last_sync"] == NOW.isoformat()
    journeys = sorted(listing["journeys"], key=lambda journey: journey["start"])
    assert len(journeys) == 3

    first = journeys[0]
    assert first["start"] == _at(5).isoformat()
    assert first["end"] == _at(12).isoformat()
    assert first["distance_m"] == 2000.0
    assert first["distance_source"] == "odometer"
    assert first["electric_energy_kwh"] == 3.6
    assert first["electric_consumption_kwh_100km"] == 180.0
    assert first["electric_estimated"] is True
    assert first["legs"][0]["id"].endswith("-leg-1798358700000")
    assert "track" not in first["legs"][0]


def test_sync_updates_last_sync_without_duplicate_legs() -> None:
    manager, _ = _manager()
    asyncio.run(manager.async_load())

    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    asyncio.run(
        manager.async_sync_vehicle("vehicle-1", days=1, now=NOW + timedelta(minutes=5))
    )

    listing = manager.list_journeys("vehicle-1")
    assert len(listing["journeys"]) == 3
    assert listing["last_sync"] == (NOW + timedelta(minutes=5)).isoformat()


def test_merge_adjacent_journeys_and_split_again() -> None:
    manager, _ = _manager()
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    journeys = sorted(
        manager.list_journeys("vehicle-1")["journeys"],
        key=lambda journey: journey["start"],
    )
    first_id = journeys[0]["id"]
    second_id = journeys[1]["id"]

    merged = asyncio.run(manager.async_merge_journeys([first_id, second_id]))

    assert merged["merged"] is True
    assert merged["id"] == first_id
    assert len(merged["legs"]) == 2
    assert merged["start"] == _at(5).isoformat()
    assert merged["end"] == _at(38).isoformat()
    assert merged["total_duration_s"] == 33 * 60
    assert merged["driving_duration_s"] == 15 * 60
    assert len(merged["stops"]) == 1
    assert merged["stops"][0]["start"] == _at(12).isoformat()
    assert merged["stops"][0]["end"] == _at(30).isoformat()
    assert merged["stops"][0]["duration_s"] == 18 * 60
    assert merged["stops"][0]["kind"] == "stop"
    assert merged["distance_m"] == 5000.0
    assert merged["electric_energy_kwh"] == 9.0
    assert merged["electric_consumption_kwh_100km"] == 180.0
    assert len(manager.list_journeys("vehicle-1")["journeys"]) == 2

    split_result = asyncio.run(manager.async_split_journey(merged["id"]))

    assert len(split_result) == 2
    assert all(journey["merged"] is False for journey in split_result)
    assert len(manager.list_journeys("vehicle-1")["journeys"]) == 3
    with pytest.raises(JourneyOperationError):
        asyncio.run(manager.async_split_journey(split_result[0]["id"]))


def test_merge_requires_adjacent_journeys() -> None:
    manager, _ = _manager()
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    journeys = sorted(
        manager.list_journeys("vehicle-1")["journeys"],
        key=lambda journey: journey["start"],
    )

    with pytest.raises(JourneyOperationError, match="adjacent"):
        asyncio.run(
            manager.async_merge_journeys([journeys[0]["id"], journeys[2]["id"]])
        )


def test_merge_survives_resync_and_restart() -> None:
    manager, store = _manager()
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    journeys = sorted(
        manager.list_journeys("vehicle-1")["journeys"],
        key=lambda journey: journey["start"],
    )
    merged = asyncio.run(
        manager.async_merge_journeys([journeys[0]["id"], journeys[1]["id"]])
    )

    result = asyncio.run(
        manager.async_sync_vehicle("vehicle-1", days=1, now=NOW + timedelta(minutes=10))
    )
    assert result["journeys"] == 2
    listing = manager.list_journeys("vehicle-1")["journeys"]
    assert any(
        journey["id"] == merged["id"] and journey["merged"] for journey in listing
    )

    restarted, _ = _manager(store=store)
    asyncio.run(restarted.async_load())
    reloaded = restarted.get_journey(merged["id"])
    assert reloaded["merged"] is True
    assert len(reloaded["legs"]) == 2


def test_sync_error_keeps_previous_data() -> None:
    manager, _ = _manager()
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))

    failing = _manager(
        client=FakeClient(_scripted_data(), error=InfluxConnectionError("offline")),
        store=FakeStore(manager._data),  # noqa: SLF001
        hass=FakeHass(),
    )[0]
    asyncio.run(failing.async_load())
    with pytest.raises(InfluxConnectionError):
        asyncio.run(failing.async_sync_vehicle("vehicle-1", days=1, now=NOW))

    assert len(failing.list_journeys("vehicle-1")["journeys"]) == 3
    assert failing.list_journeys("vehicle-1")["last_sync"] == NOW.isoformat()


def test_unknown_vehicle_and_invalid_days() -> None:
    manager, _ = _manager()
    asyncio.run(manager.async_load())

    with pytest.raises(VehicleNotFoundError):
        manager.list_journeys("unknown")
    with pytest.raises(VehicleNotFoundError):
        asyncio.run(manager.async_sync_vehicle("unknown", days=1, now=NOW))
    with pytest.raises(JourneyOperationError):
        asyncio.run(manager.async_sync_vehicle("vehicle-1", days=0, now=NOW))


def _charging_or_generic_data(*, charging: bool) -> dict[str, list[PreviewPoint]]:
    battery_values = (
        [(0, 82.0), (4, 80.0), (14, 92.0), (18.5, 90.0)]
        if charging
        else [(0, 84.0), (4, 80.0), (10, 78.0), (18.5, 76.0)]
    )
    return {
        ROLE_TRACKER: [
            _tracker_point(_at(0), 50.0),
            _tracker_point(_at(5), 50.01),
            _tracker_point(_at(15), 50.01),
            _tracker_point(_at(20), 50.02),
        ],
        ROLE_ODOMETER: [
            _value_point(_at(0), 100.0),
            _value_point(_at(5), 101.0),
            _value_point(_at(15), 101.0),
            _value_point(_at(20), 102.0),
        ],
        ROLE_BATTERY_LEVEL: [
            _value_point(_at(minutes), value) for minutes, value in battery_values
        ],
    }


def test_pagination_neighbors_and_previous_stops() -> None:
    manager, _ = _manager()
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))

    first_page = manager.list_journeys("vehicle-1", limit=2, offset=0)
    assert first_page["total"] == 3
    assert first_page["limit"] == 2
    assert first_page["offset"] == 0
    assert first_page["has_more"] is True
    assert len(first_page["journeys"]) == 2

    second_page = manager.list_journeys("vehicle-1", limit=2, offset=2)
    assert second_page["total"] == 3
    assert second_page["has_more"] is False
    assert len(second_page["journeys"]) == 1

    all_journeys = sorted(
        first_page["journeys"] + second_page["journeys"],
        key=lambda journey: journey["start"],
    )
    assert [journey["previous_journey_id"] for journey in all_journeys] == [
        None,
        all_journeys[0]["id"],
        all_journeys[1]["id"],
    ]
    assert [journey["next_journey_id"] for journey in all_journeys] == [
        all_journeys[1]["id"],
        all_journeys[2]["id"],
        None,
    ]
    assert all_journeys[0]["previous_stop"] is None
    assert all_journeys[1]["previous_stop"]["kind"] == STOP_KIND_STOP
    assert all_journeys[1]["previous_stop"]["duration_s"] == 18 * 60
    assert all_journeys[2]["previous_stop"]["duration_s"] == 17 * 60

    detail = manager.get_journey(all_journeys[1]["id"])
    assert detail["previous_journey_id"] == all_journeys[0]["id"]
    assert detail["next_journey_id"] == all_journeys[2]["id"]
    assert "track" in detail["legs"][0]
    assert "track" not in first_page["journeys"][0]["legs"][0]

    with pytest.raises(JourneyOperationError):
        manager.list_journeys("vehicle-1", limit=0)
    with pytest.raises(JourneyOperationError):
        manager.list_journeys("vehicle-1", offset=-1)


def test_sync_auto_splits_short_charging_stop() -> None:
    manager, _ = _manager(client=FakeClient(_charging_or_generic_data(charging=True)))
    asyncio.run(manager.async_load())

    result = asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))

    assert result["legs"] == 2
    assert result["journeys"] == 2
    assert result["stops"] == 1
    journeys = sorted(
        manager.list_journeys("vehicle-1")["journeys"],
        key=lambda journey: journey["start"],
    )
    left, right = journeys
    assert left["start"] == _at(0).isoformat()
    assert left["end"] == _at(5).isoformat()
    assert left["distance_m"] == 1000.0
    assert left["electric_energy_kwh"] == 1.8
    assert right["start"] == _at(15).isoformat()
    assert right["end"] == _at(20).isoformat()
    assert right["distance_m"] == 1000.0
    assert right["electric_energy_kwh"] == 1.8
    assert left["next_journey_id"] == right["id"]
    assert right["previous_journey_id"] == left["id"]

    stop = right["previous_stop"]
    assert stop["kind"] == STOP_KIND_CHARGING
    assert stop["duration_s"] == 10 * 60
    assert stop["electric_gain_pct"] == 12.0
    assert stop["electric_gain_kwh"] == 10.8
    assert stop["charging_power_kw"] == 64.8
    assert left["legs"][0]["stops"] == []
    assert right["legs"][0]["stops"] == []


def test_manual_split_leg_at_stop_and_persistence() -> None:
    client = FakeClient(_charging_or_generic_data(charging=False))
    manager, store = _manager(client=client)
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))

    listing = manager.list_journeys("vehicle-1")
    assert len(listing["journeys"]) == 1
    journey = listing["journeys"][0]
    assert len(journey["legs"]) == 1
    leg = journey["legs"][0]
    assert len(leg["stops"]) == 1
    stop = leg["stops"][0]
    assert stop["kind"] == STOP_KIND_STOP
    detail = manager.get_journey(journey["id"])
    assert "track" in detail["legs"][0]

    created = asyncio.run(
        manager.async_split_leg(journey["id"], leg["id"], stop_id=stop["id"])
    )

    assert len(created) == 2
    journeys = sorted(
        manager.list_journeys("vehicle-1")["journeys"],
        key=lambda item: item["start"],
    )
    assert len(journeys) == 2
    left, right = journeys
    assert left["id"] == created[0]["id"]
    assert right["id"] == created[1]["id"]
    assert left["start"] == _at(0).isoformat()
    assert left["end"] == _at(5).isoformat()
    assert right["start"] == _at(15).isoformat()
    assert right["end"] == _at(20).isoformat()
    assert left["distance_m"] == 1000.0
    assert right["distance_m"] == 1000.0
    assert left["electric_energy_kwh"] == 3.6
    assert right["electric_energy_kwh"] == 1.8
    assert left["next_journey_id"] == right["id"]
    assert right["previous_journey_id"] == left["id"]
    assert right["previous_stop"]["id"] == stop["id"]
    assert right["previous_stop"]["kind"] == STOP_KIND_STOP
    assert left["legs"][0]["stops"] == []
    assert right["legs"][0]["stops"] == []

    # Sync applies the stored manual split override again.
    result = asyncio.run(
        manager.async_sync_vehicle("vehicle-1", days=1, now=NOW + timedelta(minutes=5))
    )
    assert result["journeys"] == 2
    synced = sorted(
        manager.list_journeys("vehicle-1")["journeys"],
        key=lambda item: item["start"],
    )
    assert [item["start"] for item in synced] == [
        _at(0).isoformat(),
        _at(15).isoformat(),
    ]
    assert synced[1]["previous_stop"]["id"] == stop["id"]

    restarted, _ = _manager(client=client, store=store)
    asyncio.run(restarted.async_load())
    reloaded = restarted.list_journeys("vehicle-1")
    assert len(reloaded["journeys"]) == 2
    assert reloaded["journeys"][0]["previous_stop"]["id"] == stop["id"]


def test_merged_manual_point_split_has_no_phantom_stop() -> None:
    data = {
        ROLE_TRACKER: [
            _tracker_point(_at(0), 50.0),
            _tracker_point(_at(5), 50.01),
            _tracker_point(_at(10), 50.02),
            _tracker_point(_at(15), 50.03),
            _tracker_point(_at(20), 50.04),
        ],
        ROLE_ODOMETER: [
            _value_point(_at(0), 100.0),
            _value_point(_at(5), 101.0),
            _value_point(_at(10), 102.0),
            _value_point(_at(15), 103.0),
            _value_point(_at(20), 104.0),
        ],
        ROLE_BATTERY_LEVEL: [
            _value_point(_at(0), 90.0),
            _value_point(_at(5), 88.0),
            _value_point(_at(10), 86.0),
            _value_point(_at(15), 84.0),
            _value_point(_at(20), 82.0),
        ],
    }
    manager, _ = _manager(client=FakeClient(data))
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    journey = manager.list_journeys("vehicle-1")["journeys"][0]
    leg = manager.get_journey(journey["id"])["legs"][0]

    created = asyncio.run(
        manager.async_split_leg(journey["id"], leg["id"], split_at=_at(11).isoformat())
    )
    left, right = created
    assert left["end"] == _at(10).isoformat()
    assert right["start"] == _at(15).isoformat()
    listed = sorted(
        manager.list_journeys("vehicle-1")["journeys"],
        key=lambda item: item["start"],
    )
    assert listed[1]["previous_stop"] is None

    merged = asyncio.run(manager.async_merge_journeys([left["id"], right["id"]]))
    assert merged["stops"] == []
    assert len(merged["legs"]) == 2
    assert merged["total_duration_s"] == 20 * 60
    assert merged["driving_duration_s"] == 15 * 60


def test_manual_split_leg_at_timestamp() -> None:
    data = {
        ROLE_TRACKER: [
            _tracker_point(_at(0), 50.0),
            _tracker_point(_at(3), 50.01),
            _tracker_point(_at(6), 50.02),
            _tracker_point(_at(9), 50.03),
            _tracker_point(_at(12), 50.04),
            _tracker_point(_at(15), 50.05),
        ],
        ROLE_ODOMETER: [
            _value_point(_at(0), 100.0),
            _value_point(_at(3), 101.0),
            _value_point(_at(6), 102.0),
            _value_point(_at(9), 103.0),
            _value_point(_at(12), 104.0),
            _value_point(_at(15), 105.0),
        ],
        ROLE_BATTERY_LEVEL: [
            _value_point(_at(0), 90.0),
            _value_point(_at(3), 88.0),
            _value_point(_at(6), 86.0),
            _value_point(_at(9), 84.0),
            _value_point(_at(12), 82.0),
            _value_point(_at(15), 80.0),
        ],
    }
    manager, _ = _manager(client=FakeClient(data))
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    journey = manager.list_journeys("vehicle-1")["journeys"][0]
    leg = manager.get_journey(journey["id"])["legs"][0]

    created = asyncio.run(
        manager.async_split_leg(journey["id"], leg["id"], split_at=_at(7).isoformat())
    )

    assert len(created) == 2
    journeys = sorted(
        manager.list_journeys("vehicle-1")["journeys"],
        key=lambda item: item["start"],
    )
    assert len(journeys) == 2
    left, right = journeys
    assert left["end"] == _at(6).isoformat()
    assert right["start"] == _at(9).isoformat()
    assert left["distance_m"] == 2000.0
    assert right["distance_m"] == 3000.0
    assert left["electric_energy_kwh"] == 3.6
    assert right["electric_energy_kwh"] == 3.6
    assert right["previous_stop"] is None
    assert (
        manager._data["vehicles"]["vehicle-1"]["manual_splits"][0][  # noqa: SLF001
            "resume_at"
        ]
        is None
    )

    asyncio.run(
        manager.async_sync_vehicle("vehicle-1", days=1, now=NOW + timedelta(minutes=5))
    )
    synced = sorted(
        manager.list_journeys("vehicle-1")["journeys"],
        key=lambda item: item["start"],
    )
    assert [item["start"] for item in synced] == [
        _at(0).isoformat(),
        _at(9).isoformat(),
    ]
