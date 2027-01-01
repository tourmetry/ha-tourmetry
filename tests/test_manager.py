"""Tests for trip synchronization, persistence and journey merging."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from custom_components.tourmetry import manager as manager_module
from custom_components.tourmetry.const import (
    CONF_ENTITY_BINDINGS,
    CONF_MATCHING_ENABLED,
    CONF_MATCHING_PROVIDER,
    CONF_MATCHING_TRIGGER,
    CONF_MATCHING_URL,
    CONF_USABLE_BATTERY_KWH,
    CONF_VEHICLE_TYPE,
    MATCHING_PROVIDER_VALHALLA,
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
    JourneyFilterError,
    JourneyOperationError,
    MatchingDisabledError,
    TourmetryManager,
    VehicleNotFoundError,
)
from custom_components.tourmetry.map_matching import (
    MapMatcher,
    MapMatchingError,
    MatchingConfig,
    MatchResult,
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
    def __init__(
        self,
        vehicle_id: str = "vehicle-1",
        *,
        with_odometer: bool = True,
    ) -> None:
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
        bindings = {
            ROLE_TRACKER: tracker.as_dict(),
            ROLE_BATTERY_LEVEL: battery.as_dict(),
        }
        if with_odometer:
            bindings[ROLE_ODOMETER] = odometer.as_dict()
        self.subentry_id = vehicle_id
        self.title = "Test Car"
        self.unique_id = "device_tracker.car"
        self.data = {
            CONF_VEHICLE_TYPE: VEHICLE_TYPE_EV,
            CONF_USABLE_BATTERY_KWH: 90.0,
            CONF_ENTITY_BINDINGS: bindings,
        }


class FakeEntry:
    def __init__(
        self,
        subentries: list[FakeSubentry],
        *,
        options: dict[str, Any] | None = None,
    ) -> None:
        self.subentries = subentries
        self.options = dict(options or {})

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
    def __init__(
        self,
        subentries: list[FakeSubentry] | None = None,
        *,
        options: dict[str, Any] | None = None,
    ) -> None:
        self.session = object()
        self.config_entries = FakeConfigEntries(
            FakeEntry(
                subentries if subentries is not None else [FakeSubentry()],
                options=options,
            )
        )


def _manager(
    *,
    client: FakeClient | None = None,
    store: FakeStore | None = None,
    hass: FakeHass | None = None,
    options: dict[str, Any] | None = None,
    matcher_factory: Any = None,
) -> tuple[TourmetryManager, FakeStore]:
    actual_store = store or FakeStore()
    manager = TourmetryManager(
        hass or FakeHass(options=options),  # type: ignore[arg-type]
        "entry-1",
        client or FakeClient(_scripted_data()),  # type: ignore[arg-type]
        store=actual_store,  # type: ignore[arg-type]
        matcher_factory=matcher_factory,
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


MATCHING_OPTIONS = {
    CONF_MATCHING_ENABLED: True,
    CONF_MATCHING_PROVIDER: MATCHING_PROVIDER_VALHALLA,
    CONF_MATCHING_URL: "https://valhalla.example.test",
    CONF_MATCHING_TRIGGER: "manual",
}


class FakeMatcher:
    """Scriptable matcher returning queued results or errors."""

    def __init__(
        self,
        results: list[MatchResult | Exception] | None = None,
        *,
        default: MatchResult | None = None,
    ) -> None:
        self.results = list(results or [])
        self.default = default
        self.calls: list[list[tuple[float, float]]] = []

    async def async_match(self, points: list[tuple[float, float]]) -> MatchResult:
        self.calls.append(list(points))
        if self.results:
            outcome = self.results.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome
        if self.default is not None:
            return self.default
        return _match_result(2500.0)


def _match_result(
    distance_m: float,
    provider: str = "valhalla",
    source: str = "trace_route",
) -> MatchResult:
    return MatchResult(
        geometry=((50.0, 9.0), (50.01, 9.0), (50.02, 9.0)),
        distance_m=distance_m,
        provider=provider,
        source=source,
    )


def _sorted_journeys(manager: TourmetryManager) -> list[dict[str, Any]]:
    return sorted(
        manager.list_journeys("vehicle-1")["journeys"],
        key=lambda item: item["start"],
    )


def test_match_keeps_odometer_authoritative_and_caches_per_leg() -> None:
    matcher = FakeMatcher([_match_result(2500.0), _match_result(2600.0)])
    captured: list[MatchingConfig] = []

    def factory(config: MatchingConfig) -> FakeMatcher:
        captured.append(config)
        return matcher

    manager, _ = _manager(
        options={**MATCHING_OPTIONS, "matching_verify_ssl": False},
        matcher_factory=factory,
    )
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    journey = _sorted_journeys(manager)[0]

    result = asyncio.run(manager.async_match_journey(journey["id"]))

    assert result["result"]["status"] == "matched"
    assert result["result"]["legs"][0]["status"] == "matched"
    matched = result["journey"]
    leg = matched["legs"][0]
    assert matched["distance_m"] == 2000.0
    assert matched["distance_source"] == "odometer"
    assert matched["electric_consumption_kwh_100km"] == 180.0
    assert leg["distance_m"] == 2000.0
    assert leg["distance_source"] == "odometer"
    assert leg["electric_consumption_kwh_100km"] == 180.0
    assert leg["matching"]["status"] == "matched"
    assert leg["matching"]["source"] == "trace_route"
    assert leg["matching"]["used_for_distance"] is False
    assert len(leg["matching"]["geometry"]) == 3
    assert len(leg["track"]) == 3
    assert matched["matching"]["all_matched"] is True
    assert captured[0].verify_ssl is False

    listed = _sorted_journeys(manager)[0]
    listed_leg = listed["legs"][0]
    assert listed_leg["matching"]["status"] == "matched"
    assert "geometry" not in listed_leg["matching"]

    cached = asyncio.run(manager.async_match_journey(journey["id"]))
    assert cached["result"]["status"] == "unchanged"
    assert cached["result"]["legs"][0]["status"] == "cached"
    assert len(matcher.calls) == 1
    assert matcher.calls[0][0][2] is not None

    forced = asyncio.run(manager.async_match_journey(journey["id"], force=True))
    assert forced["result"]["status"] == "matched"
    assert len(matcher.calls) == 2
    assert forced["journey"]["distance_source"] == "odometer"


def test_match_without_odometer_recalculates_distance_and_consumption() -> None:
    hass = FakeHass(
        [FakeSubentry(with_odometer=False)],
        options=MATCHING_OPTIONS,
    )
    matcher = FakeMatcher([_match_result(2500.0, source="route_fallback")])
    manager, _ = _manager(
        hass=hass,
        matcher_factory=lambda config: matcher,
    )
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    before = _sorted_journeys(manager)[0]
    assert before["distance_source"] == "gps"
    assert "gps_distance_fallback" in before["quality"]
    raw_distance = before["raw_distance_m"]
    assert before["electric_energy_kwh"] == 3.6

    result = asyncio.run(manager.async_match_journey(before["id"]))
    matched = result["journey"]
    leg = matched["legs"][0]

    assert matched["distance_m"] == 2500.0
    assert matched["distance_source"] == "matched"
    assert matched["raw_distance_m"] == raw_distance
    assert matched["electric_energy_kwh"] == 3.6
    assert matched["electric_consumption_kwh_100km"] == 144.0
    assert "gps_distance_fallback" not in matched["quality"]
    assert leg["distance_m"] == 2500.0
    assert leg["distance_source"] == "matched"
    assert leg["electric_consumption_kwh_100km"] == 144.0
    assert "gps_distance_fallback" not in leg["quality"]
    assert leg["matching"]["source"] == "route_fallback"
    assert leg["matching"]["used_for_distance"] is True
    assert len(leg["track"]) == 3


def test_merged_journey_reuses_cached_legs_and_sums_total_consumption() -> None:
    hass = FakeHass(
        [FakeSubentry(with_odometer=False)],
        options=MATCHING_OPTIONS,
    )
    matcher = FakeMatcher([_match_result(2500.0), _match_result(1500.0)])
    manager, _ = _manager(hass=hass, matcher_factory=lambda config: matcher)
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    journeys = _sorted_journeys(manager)
    first_id, second_id = journeys[0]["id"], journeys[1]["id"]

    asyncio.run(manager.async_match_journey(first_id))
    assert len(matcher.calls) == 1

    merged = asyncio.run(manager.async_merge_journeys([first_id, second_id]))
    assert merged["merged"] is True
    assert merged["matching"]["legs_matched"] == 1
    assert merged["matching"]["legs_total"] == 2
    assert merged["matching"]["needs_match"] is True
    assert merged["legs"][0]["matching"]["status"] == "matched"
    assert merged["legs"][1]["matching"]["status"] == "unmatched"

    result = asyncio.run(manager.async_match_journey(merged["id"]))
    assert result["result"]["status"] == "matched"
    assert [item["status"] for item in result["result"]["legs"]] == [
        "cached",
        "matched",
    ]
    assert len(matcher.calls) == 2
    combined = result["journey"]
    assert combined["distance_m"] == 4000.0
    assert combined["electric_energy_kwh"] == 9.0
    assert combined["electric_consumption_kwh_100km"] == 225.0
    assert combined["distance_source"] == "matched"
    assert combined["raw_distance_m"] > 0

    split = asyncio.run(manager.async_split_journey(merged["id"]))
    assert len(split) == 2
    assert all(item["matching"]["all_matched"] is True for item in split)
    assert len(matcher.calls) == 2
    listed = _sorted_journeys(manager)
    assert [item["legs"][0]["matching"]["status"] for item in listed] == [
        "matched",
        "matched",
        "unmatched",
    ]


def test_match_cache_invalidates_on_track_provider_and_disable() -> None:
    client = FakeClient(_scripted_data())
    recorded: list[MatchingConfig] = []

    def factory(config: MatchingConfig) -> FakeMatcher:
        recorded.append(config)
        return matcher

    matcher = FakeMatcher(default=_match_result(3000.0))
    hass = FakeHass(
        [FakeSubentry(with_odometer=False)],
        options=dict(MATCHING_OPTIONS),
    )
    manager, _ = _manager(
        client=client,
        hass=hass,
        matcher_factory=factory,
    )
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    journey = _sorted_journeys(manager)[0]
    asyncio.run(manager.async_match_journey(journey["id"]))
    assert _sorted_journeys(manager)[0]["distance_source"] == "matched"

    # Unchanged sync keeps the cached match.
    asyncio.run(
        manager.async_sync_vehicle("vehicle-1", days=1, now=NOW + timedelta(minutes=5))
    )
    after_sync = _sorted_journeys(manager)[0]
    assert after_sync["matching"]["status"] == "matched"
    assert after_sync["distance_source"] == "matched"
    assert len(matcher.calls) == 1

    # Changing the raw track invalidates the cached match.
    client.data[ROLE_TRACKER][1] = _tracker_point(_at(10), 50.011)
    asyncio.run(
        manager.async_sync_vehicle("vehicle-1", days=1, now=NOW + timedelta(minutes=10))
    )
    changed = _sorted_journeys(manager)[0]
    assert changed["matching"]["status"] == "unmatched"
    assert changed["distance_source"] == "gps"
    assert changed["matching"]["needs_match"] is True
    assert "gps_distance_fallback" in changed["quality"]
    assert len(matcher.calls) == 1

    asyncio.run(manager.async_match_journey(changed["id"]))
    assert len(matcher.calls) == 2
    assert _sorted_journeys(manager)[0]["distance_source"] == "matched"

    # Changing provider URL makes the cached result stale.
    hass.config_entries.entry.options[CONF_MATCHING_URL] = (
        "https://other-valhalla.example.test"
    )
    stale = _sorted_journeys(manager)[0]
    assert stale["matching"]["status"] == "stale"
    assert stale["distance_source"] == "gps"
    assert len(matcher.calls) == 2

    asyncio.run(manager.async_match_journey(stale["id"]))
    assert len(matcher.calls) == 3
    assert recorded[-1].url == "https://other-valhalla.example.test"
    assert _sorted_journeys(manager)[0]["distance_source"] == "matched"

    # Disabling matching ignores cached results without sending requests.
    hass.config_entries.entry.options[CONF_MATCHING_ENABLED] = False
    disabled = _sorted_journeys(manager)[0]
    assert disabled["matching"]["status"] == "disabled"
    assert disabled["distance_source"] == "gps"
    assert "gps_distance_fallback" in disabled["quality"]
    assert len(matcher.calls) == 3

    hass.config_entries.entry.options[CONF_MATCHING_ENABLED] = True
    reenabled = _sorted_journeys(manager)[0]
    assert reenabled["matching"]["status"] == "matched"
    assert reenabled["distance_source"] == "matched"
    assert len(matcher.calls) == 3


def test_partial_failures_fallback_and_failed_rematch_keeps_cache() -> None:
    hass = FakeHass(
        [FakeSubentry(with_odometer=False)],
        options=MATCHING_OPTIONS,
    )
    matcher = FakeMatcher(
        [
            _match_result(2500.0),
            MapMatchingError("connection_failed", "offline", fatal=True),
            _match_result(1500.0),
            MapMatchingError("auth_failed", "denied", fatal=True),
        ]
    )
    manager, _ = _manager(hass=hass, matcher_factory=lambda config: matcher)
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    journeys = _sorted_journeys(manager)
    merged = asyncio.run(
        manager.async_merge_journeys([journeys[0]["id"], journeys[1]["id"]])
    )

    partial = asyncio.run(manager.async_match_journey(merged["id"]))
    assert partial["result"]["status"] == "partial"
    assert [item["status"] for item in partial["result"]["legs"]] == [
        "matched",
        "failed",
    ]
    assert partial["result"]["legs"][1]["error"] == "connection_failed"
    partial_journey = partial["journey"]
    assert partial_journey["matching"]["status"] == "partial"
    assert partial_journey["legs"][0]["matching"]["status"] == "matched"
    assert partial_journey["legs"][1]["matching"]["status"] == "unmatched"
    assert partial_journey["legs"][0]["distance_m"] == 2500.0
    assert partial_journey["legs"][1]["distance_source"] == "gps"
    assert len(matcher.calls) == 2

    retried = asyncio.run(manager.async_match_journey(merged["id"]))
    assert retried["result"]["status"] == "matched"
    assert [item["status"] for item in retried["result"]["legs"]] == [
        "cached",
        "matched",
    ]
    assert len(matcher.calls) == 3
    complete = retried["journey"]
    assert complete["distance_m"] == 4000.0
    assert complete["electric_consumption_kwh_100km"] == 225.0

    failed = asyncio.run(manager.async_match_journey(merged["id"], force=True))
    assert failed["result"]["status"] == "failed"
    assert failed["result"]["legs"][0]["error"] == "auth_failed"
    assert failed["result"]["legs"][1]["error"] == "auth_failed"
    assert len(matcher.calls) == 4
    preserved = failed["journey"]
    assert preserved["matching"]["all_matched"] is True
    assert preserved["distance_m"] == 4000.0
    assert preserved["electric_consumption_kwh_100km"] == 225.0


def test_split_leg_invalidates_old_match_and_disabled_matching_raises() -> None:
    data = {
        ROLE_TRACKER: [
            _tracker_point(_at(0), 50.0),
            _tracker_point(_at(5), 50.01),
            _tracker_point(_at(10), 50.02),
            _tracker_point(_at(15), 50.03),
            _tracker_point(_at(20), 50.04),
        ],
        ROLE_BATTERY_LEVEL: [
            _value_point(_at(0), 90.0),
            _value_point(_at(5), 88.0),
            _value_point(_at(10), 86.0),
            _value_point(_at(15), 84.0),
            _value_point(_at(20), 82.0),
        ],
    }
    hass = FakeHass(
        [FakeSubentry(with_odometer=False)],
        options=MATCHING_OPTIONS,
    )
    matcher = FakeMatcher(default=_match_result(4000.0))
    manager, _ = _manager(
        client=FakeClient(data),
        hass=hass,
        matcher_factory=lambda config: matcher,
    )
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    journey = _sorted_journeys(manager)[0]
    detail = manager.get_journey(journey["id"])
    leg = detail["legs"][0]

    asyncio.run(manager.async_match_journey(journey["id"]))
    assert manager.get_journey(journey["id"])["matching"]["all_matched"] is True

    created = asyncio.run(
        manager.async_split_leg(journey["id"], leg["id"], split_at=_at(11).isoformat())
    )
    assert len(created) == 2
    assert all(item["matching"]["status"] == "unmatched" for item in created)
    listed = _sorted_journeys(manager)
    assert all(item["matching"]["legs_matched"] == 0 for item in listed)
    assert all(item["distance_source"] == "gps" for item in listed)
    assert len(matcher.calls) == 1

    hass.config_entries.entry.options[CONF_MATCHING_ENABLED] = False
    with pytest.raises(MatchingDisabledError):
        asyncio.run(manager.async_match_journey(listed[0]["id"]))


def test_manager_matcher_passes_verify_ssl_to_home_assistant_session(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    hass = FakeHass(
        options={**MATCHING_OPTIONS, "matching_verify_ssl": False},
    )
    manager, _ = _manager(hass=hass)
    captured: dict[str, Any] = {}

    def fake_session(hass_arg: Any, verify_ssl: bool = True) -> Any:
        captured["hass"] = hass_arg
        captured["verify_ssl"] = verify_ssl
        return object()

    monkeypatch.setattr(manager_module, "async_get_clientsession", fake_session)
    config = manager._matching_config()  # noqa: SLF001
    matcher = manager._matcher(config)  # noqa: SLF001

    assert captured == {"hass": hass, "verify_ssl": False}
    assert isinstance(matcher, MapMatcher)
    assert matcher.config.verify_ssl is False


def test_match_failure_exposes_safe_details_and_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    details = {
        "check": "endpoint_drift",
        "start_drift_m": 5.2,
        "end_drift_m": 2446.2,
        "tolerance_m": 2000.0,
        "raw_distance_m": 6000.0,
        "matched_distance_m": 6000.0,
        "geometry_distance_m": 6000.0,
        "raw_points": 12,
        "geometry_points": 18,
    }
    hass = FakeHass(
        [FakeSubentry(with_odometer=False)],
        options=MATCHING_OPTIONS,
    )
    matcher = FakeMatcher(
        [
            MapMatchingError(
                "implausible_result",
                "Matched route ends too far from the raw track",
                details=details,
            )
        ]
    )
    manager, _ = _manager(hass=hass, matcher_factory=lambda config: matcher)
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    journey = _sorted_journeys(manager)[0]

    with caplog.at_level(logging.WARNING, logger="custom_components.tourmetry.manager"):
        result = asyncio.run(manager.async_match_journey(journey["id"]))

    assert result["result"]["status"] == "failed"
    leg_result = result["result"]["legs"][0]
    assert leg_result["status"] == "failed"
    assert leg_result["error"] == "implausible_result"
    assert leg_result["details"] == details
    failed_journey = result["journey"]
    assert failed_journey["matching"]["status"] == "unmatched"
    assert failed_journey["distance_source"] == "gps"
    assert failed_journey["legs"][0]["matching"]["status"] == "unmatched"
    assert "geometry" not in failed_journey["legs"][0]["matching"]

    messages = " ".join(record.getMessage() for record in caplog.records)
    assert "implausible_result" in messages
    assert "check=endpoint_drift" in messages
    assert "end_drift_m=2446.2" in messages
    assert "provider=valhalla" in messages
    assert "password" not in messages.lower()
    assert "https://" not in messages


def test_list_journeys_filters_by_date_length_and_pagination() -> None:
    manager, _ = _manager()
    asyncio.run(manager.async_load())
    asyncio.run(manager.async_sync_vehicle("vehicle-1", days=1, now=NOW))
    all_journeys = _sorted_journeys(manager)
    assert [journey["start"] for journey in all_journeys] == [
        _at(5).isoformat(),
        _at(30).isoformat(),
        _at(55).isoformat(),
    ]

    by_date = manager.list_journeys("vehicle-1", start=_at(25), end=_at(50))
    assert by_date["total"] == 1
    assert by_date["journeys"][0]["start"] == _at(30).isoformat()

    end_exclusive = manager.list_journeys("vehicle-1", end=_at(30))
    assert [journey["start"] for journey in end_exclusive["journeys"]] == [
        _at(5).isoformat()
    ]

    by_length = manager.list_journeys("vehicle-1", min_distance_m=2500)
    assert by_length["total"] == 2
    assert all(journey["distance_m"] >= 2500 for journey in by_length["journeys"])
    capped = manager.list_journeys("vehicle-1", max_distance_m=2500)
    assert [journey["distance_m"] for journey in capped["journeys"]] == [2000.0]

    combined = manager.list_journeys(
        "vehicle-1",
        start=_at(25),
        end=_at(65),
        min_distance_m=2500,
        max_distance_m=3500,
    )
    assert [journey["start"] for journey in combined["journeys"]] == [
        _at(55).isoformat(),
        _at(30).isoformat(),
    ]

    page = manager.list_journeys(
        "vehicle-1",
        limit=1,
        offset=1,
        min_distance_m=2500,
    )
    assert page["total"] == 2
    assert page["has_more"] is False
    assert page["journeys"][0]["start"] == _at(30).isoformat()

    for kwargs in (
        {"start": _at(30), "end": _at(30)},
        {"start": _at(40), "end": _at(30)},
        {"min_distance_m": -1},
        {"max_distance_m": float("nan")},
        {"min_distance_m": 5000, "max_distance_m": 1000},
    ):
        with pytest.raises(JourneyFilterError):
            manager.list_journeys("vehicle-1", **kwargs)
