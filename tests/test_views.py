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
from custom_components.tourmetry.influx import (
    InfluxConnectionError,
)
from custom_components.tourmetry.manager import (
    JourneyNotFoundError,
    JourneyOperationError,
    MatchingDisabledError,
    MatchingInProgressError,
    MatchingNotConfiguredError,
    VehicleNotFoundError,
)
from custom_components.tourmetry.models import PreviewPoint, RolePreview
from custom_components.tourmetry.views import (
    TourmetryJourneyDetailView,
    TourmetryJourneyMatchView,
    TourmetryJourneyMergeView,
    TourmetryJourneySplitView,
    TourmetryJourneysView,
    TourmetryLegSplitView,
    TourmetrySyncView,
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


class FakeManager:
    """Scriptable manager double for view tests."""

    def __init__(self) -> None:
        self.calls: list[tuple[Any, ...]] = []
        self.journeys_result: Any = {"journeys": [], "last_sync": None}
        self.journey_result: Any = {"id": "journey-1"}
        self.sync_result: Any = {"vehicle_id": "vehicle-1", "legs": 1}
        self.merge_result: Any = {"id": "journey-1", "merged": True}
        self.split_result: Any = [{"id": "journey-2"}]
        self.leg_split_result: Any = [{"id": "journey-2"}, {"id": "journey-3"}]
        self.match_result: Any = {
            "journey": {"id": "journey-1", "matching": {"all_matched": True}},
            "result": {"status": "matched", "legs": []},
        }
        self.error: Exception | None = None

    def list_journeys(
        self,
        vehicle_id: str | None = None,
        *,
        limit: int = 20,
        offset: int = 0,
        start: datetime | None = None,
        end: datetime | None = None,
        min_distance_m: float | None = None,
        max_distance_m: float | None = None,
    ) -> Any:
        self.calls.append(
            (
                "list",
                vehicle_id,
                limit,
                offset,
                start,
                end,
                min_distance_m,
                max_distance_m,
            )
        )
        if self.error:
            raise self.error
        return self.journeys_result

    def get_journey(self, journey_id: str) -> Any:
        self.calls.append(("get", journey_id))
        if self.error:
            raise self.error
        return self.journey_result

    async def async_sync_vehicle(self, vehicle_id: str, *, days: int = 30) -> Any:
        self.calls.append(("sync", vehicle_id, days))
        if self.error:
            raise self.error
        return self.sync_result

    async def async_merge_journeys(self, journey_ids: list[str]) -> Any:
        self.calls.append(("merge", list(journey_ids)))
        if self.error:
            raise self.error
        return self.merge_result

    async def async_split_journey(self, journey_id: str) -> Any:
        self.calls.append(("split", journey_id))
        if self.error:
            raise self.error
        return self.split_result

    async def async_split_leg(
        self,
        journey_id: str,
        leg_id: str,
        *,
        stop_id: str | None = None,
        split_at: str | None = None,
    ) -> Any:
        self.calls.append(("split_leg", journey_id, leg_id, stop_id, split_at))
        if self.error:
            raise self.error
        return self.leg_split_result

    async def async_match_journey(self, journey_id: str, *, force: bool = False) -> Any:
        self.calls.append(("match", journey_id, force))
        if self.error:
            raise self.error
        return self.match_result


def _journey_hass(manager: FakeManager | None = None) -> Any:
    subentry = _preview_subentry()
    entry = FakeEntry(
        [subentry],
        runtime_data=SimpleNamespace(client=FakePreviewClient({}), manager=manager),
    )
    return SimpleNamespace(config_entries=FakeConfigEntries([entry]))


class FakeRequest:
    def __init__(
        self,
        hass: Any,
        *,
        query: dict[str, str] | None = None,
        payload: Any = None,
    ) -> None:
        self.app = {"hass": hass}
        self.query = query or {}
        self.payload = payload

    async def json(self) -> Any:
        return self.payload


def test_journeys_view_returns_journeys_and_vehicle_info() -> None:
    manager = FakeManager()
    manager.journeys_result = {
        "journeys": [{"id": "journey-1"}],
        "last_sync": "2026-12-27T12:00:00+00:00",
    }
    hass = _journey_hass(manager)
    view = TourmetryJourneysView()
    request = FakeRequest(hass)

    result = asyncio.run(view.get(request, "vehicle-1"))  # type: ignore[arg-type]

    assert result["journeys"] == [{"id": "journey-1"}]
    assert result["last_sync"] == "2026-12-27T12:00:00+00:00"
    assert result["vehicle"] == {
        "id": "vehicle-1",
        "name": "ZIG-LO 10 E",
        "vehicle_type": "ev",
    }
    assert manager.calls == [("list", "vehicle-1", 20, 0, None, None, None, None)]

    paged = asyncio.run(
        view.get(  # type: ignore[arg-type]
            FakeRequest(hass, query={"limit": "5", "offset": "10"}),
            "vehicle-1",
        )
    )
    assert paged["journeys"] == [{"id": "journey-1"}]
    assert manager.calls[-1] == ("list", "vehicle-1", 5, 10, None, None, None, None)

    filtered = asyncio.run(
        view.get(
            FakeRequest(
                hass,
                query={
                    "from": "2026-12-01T00:00:00Z",
                    "to": "2026-12-05T00:00:00Z",
                    "min_distance_m": "1000",
                    "max_distance_m": "50000",
                },
            ),
            "vehicle-1",
        )
    )
    assert filtered["journeys"] == [{"id": "journey-1"}]
    assert manager.calls[-1] == (
        "list",
        "vehicle-1",
        20,
        0,
        datetime(2026, 12, 1, tzinfo=UTC),
        datetime(2026, 12, 5, tzinfo=UTC),
        1000.0,
        50000.0,
    )

    for query in (
        {"from": "not-a-date"},
        {"to": "2026-12-05T00:00:00Z", "from": "2026-12-01T00:00:00Z"},
        {"min_distance_m": "-1"},
        {"max_distance_m": "nan"},
        {"min_distance_m": "abc"},
    ):
        if "from" in query and "to" in query:
            query = {"from": query["to"], "to": query["from"]}
        manager.error = None
        invalid_filter = asyncio.run(
            view.get(FakeRequest(hass, query=query), "vehicle-1")
        )
        assert invalid_filter == {"error": "invalid_filter"}

    for query in (
        {"limit": "0"},
        {"limit": "201"},
        {"limit": "abc"},
        {"offset": "-1"},
        {"offset": "abc"},
    ):
        invalid = asyncio.run(
            view.get(  # type: ignore[arg-type]
                FakeRequest(hass, query=query), "vehicle-1"
            )
        )
        assert invalid == {"error": "invalid_pagination"}

    unknown = asyncio.run(view.get(request, "unknown"))  # type: ignore[arg-type]
    assert unknown == {"error": "vehicle_not_found"}

    manager.error = VehicleNotFoundError("vehicle-1")
    missing = asyncio.run(view.get(request, "vehicle-1"))  # type: ignore[arg-type]
    assert missing == {"error": "vehicle_not_found"}


def test_journey_detail_view_and_not_found() -> None:
    manager = FakeManager()
    manager.journey_result = {"id": "journey-1", "legs": []}
    hass = _journey_hass(manager)
    request = FakeRequest(hass)
    view = TourmetryJourneyDetailView()

    result = asyncio.run(view.get(request, "journey-1"))  # type: ignore[arg-type]
    assert result == {"id": "journey-1", "legs": []}
    assert manager.calls == [("get", "journey-1")]

    manager.error = JourneyNotFoundError("journey-1")
    missing = asyncio.run(view.get(request, "journey-1"))  # type: ignore[arg-type]
    assert missing == {"error": "journey_not_found"}


def test_sync_view_handles_days_and_errors() -> None:
    manager = FakeManager()
    hass = _journey_hass(manager)
    view = TourmetrySyncView()

    result = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, query={"days": "7"}), "vehicle-1"
        )
    )
    assert result == {
        "status": "ok",
        "vehicle_id": "vehicle-1",
        "legs": 1,
    }
    assert manager.calls == [("sync", "vehicle-1", 7)]

    invalid = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, query={"days": "abc"}), "vehicle-1"
        )
    )
    assert invalid == {"error": "invalid_days"}

    manager.error = JourneyOperationError("bad days")
    operation_error = asyncio.run(
        view.post(FakeRequest(hass), "vehicle-1")  # type: ignore[arg-type]
    )
    assert operation_error == {"error": "bad days"}

    manager.error = InfluxConnectionError("offline")
    connection_error = asyncio.run(
        view.post(FakeRequest(hass), "vehicle-1")  # type: ignore[arg-type]
    )
    assert connection_error == {"error": "offline"}

    unknown = asyncio.run(
        view.post(FakeRequest(hass), "unknown")  # type: ignore[arg-type]
    )
    assert unknown == {"error": "vehicle_not_found"}


def test_merge_view_validates_payload_and_handles_manager_errors() -> None:
    manager = FakeManager()
    hass = _journey_hass(manager)
    view = TourmetryJourneyMergeView()

    result = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, payload={"journey_ids": ["a", "b"]})
        )
    )
    assert result == {"journey": {"id": "journey-1", "merged": True}}
    assert manager.calls == [("merge", ["a", "b"])]

    for payload in (
        None,
        {},
        {"journey_ids": "a"},
        {"journey_ids": []},
        {"journey_ids": ["a", 2]},
    ):
        invalid = asyncio.run(
            view.post(FakeRequest(hass, payload=payload))  # type: ignore[arg-type]
        )
        assert invalid == {"error": "invalid_journey_ids"}

    manager.error = JourneyOperationError("Only adjacent journeys can be merged")
    operation_error = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, payload={"journey_ids": ["a", "b"]})
        )
    )
    assert operation_error == {"error": "Only adjacent journeys can be merged"}

    manager.error = JourneyNotFoundError("a")
    missing = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, payload={"journey_ids": ["a", "b"]})
        )
    )
    assert missing == {"error": "journey_not_found"}


def test_split_view_handles_result_and_errors() -> None:
    manager = FakeManager()
    hass = _journey_hass(manager)
    view = TourmetryJourneySplitView()

    result = asyncio.run(view.post(FakeRequest(hass), "journey-1"))  # type: ignore[arg-type]
    assert result == {"journeys": [{"id": "journey-2"}]}
    assert manager.calls == [("split", "journey-1")]

    manager.error = JourneyOperationError("Journey has only one leg")
    operation_error = asyncio.run(view.post(FakeRequest(hass), "journey-1"))  # type: ignore[arg-type]
    assert operation_error == {"error": "Journey has only one leg"}

    manager.error = JourneyNotFoundError("journey-1")
    missing = asyncio.run(view.post(FakeRequest(hass), "journey-1"))  # type: ignore[arg-type]
    assert missing == {"error": "journey_not_found"}


def test_split_leg_view_validates_payload_and_handles_errors() -> None:
    manager = FakeManager()
    hass = _journey_hass(manager)
    view = TourmetryLegSplitView()

    result = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, payload={"leg_id": "leg-1", "stop_id": "stop-1"}),
            "journey-1",
        )
    )
    assert result == {"journeys": [{"id": "journey-2"}, {"id": "journey-3"}]}
    assert manager.calls == [("split_leg", "journey-1", "leg-1", "stop-1", None)]

    point_result = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(
                hass,
                payload={"leg_id": "leg-1", "split_at": "2026-12-12T10:00:00Z"},
            ),
            "journey-1",
        )
    )
    assert point_result["journeys"] == [{"id": "journey-2"}, {"id": "journey-3"}]
    assert manager.calls[-1] == (
        "split_leg",
        "journey-1",
        "leg-1",
        None,
        "2026-12-12T10:00:00Z",
    )

    for payload, error in (
        (None, "invalid_body"),
        ({}, "invalid_leg_id"),
        ({"leg_id": "leg-1"}, "missing_split_point"),
        ({"leg_id": "leg-1", "stop_id": 2}, "invalid_stop_id"),
        ({"leg_id": "leg-1", "split_at": 123}, "invalid_split_at"),
    ):
        invalid = asyncio.run(
            view.post(  # type: ignore[arg-type]
                FakeRequest(hass, payload=payload), "journey-1"
            )
        )
        assert invalid == {"error": error}

    manager.error = JourneyOperationError("Stop is not inside the selected leg")
    operation_error = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, payload={"leg_id": "leg-1", "stop_id": "stop-1"}),
            "journey-1",
        )
    )
    assert operation_error == {"error": "Stop is not inside the selected leg"}

    manager.error = InfluxConnectionError("offline")
    influx_error = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, payload={"leg_id": "leg-1", "stop_id": "stop-1"}),
            "journey-1",
        )
    )
    assert influx_error == {"error": "offline"}

    manager.error = JourneyNotFoundError("journey-1")
    missing = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, payload={"leg_id": "leg-1", "stop_id": "stop-1"}),
            "journey-1",
        )
    )
    assert missing == {"error": "journey_not_found"}


def test_match_view_validates_payload_and_maps_errors() -> None:
    manager = FakeManager()
    hass = _journey_hass(manager)
    view = TourmetryJourneyMatchView()

    result = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, payload={"force": True}), "journey-1"
        )
    )
    assert result == manager.match_result
    assert manager.calls == [("match", "journey-1", True)]

    default_force = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, payload={}), "journey-1"
        )
    )
    assert default_force == manager.match_result
    assert manager.calls[-1] == ("match", "journey-1", False)

    for payload in (None, [], {"force": "yes"}):
        invalid = asyncio.run(
            view.post(  # type: ignore[arg-type]
                FakeRequest(hass, payload=payload), "journey-1"
            )
        )
        assert invalid == {
            "error": "invalid_force" if isinstance(payload, dict) else "invalid_body"
        }

    for error, expected in (
        (MatchingDisabledError("disabled"), "matching_disabled"),
        (MatchingNotConfiguredError("missing"), "matching_not_configured"),
        (MatchingInProgressError("running"), "matching_in_progress"),
    ):
        manager.error = error
        response = asyncio.run(
            view.post(  # type: ignore[arg-type]
                FakeRequest(hass, payload={}), "journey-1"
            )
        )
        assert response == {"error": expected}

    manager.error = JourneyNotFoundError("journey-1")
    missing = asyncio.run(
        view.post(  # type: ignore[arg-type]
            FakeRequest(hass, payload={}), "journey-1"
        )
    )
    assert missing == {"error": "journey_not_found"}
