"""Trip synchronization, storage and journey management for TourMetry."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import (
    DEFAULT_SYNC_DAYS,
    DOMAIN,
    MAX_SYNC_DAYS,
    ROLE_BATTERY_LEVEL,
    ROLE_FUEL_LEVEL,
    ROLE_ODOMETER,
    ROLE_TRACKER,
    STORAGE_VERSION,
    SUBENTRY_TYPE_VEHICLE,
)
from .influx import InfluxDB1Client, InfluxError
from .models import PreviewPoint, VehicleConfig
from .trip_engine import (
    TimedValue,
    TrackPoint,
    build_leg,
    detect_legs,
)


class TourmetryManagerError(Exception):
    """Base error for trip management operations."""


class VehicleNotFoundError(TourmetryManagerError):
    """Raised when a vehicle subentry cannot be found."""


class JourneyNotFoundError(TourmetryManagerError):
    """Raised when a journey cannot be found."""


class JourneyOperationError(TourmetryManagerError):
    """Raised when a journey operation is not allowed."""


def _parse_timestamp(value: Any) -> datetime:
    parsed = datetime.fromisoformat(str(value))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _to_track_points(points: list[PreviewPoint]) -> list[TrackPoint]:
    result: list[TrackPoint] = []
    for point in points:
        latitude = point.values.get("latitude")
        longitude = point.values.get("longitude")
        if _is_number(latitude) and _is_number(longitude):
            result.append(
                TrackPoint(
                    timestamp=point.timestamp,
                    latitude=float(latitude),
                    longitude=float(longitude),
                )
            )
    return result


def _to_timed_values(points: list[PreviewPoint]) -> list[TimedValue]:
    result: list[TimedValue] = []
    for point in points:
        value = point.values.get("value")
        if _is_number(value):
            result.append(TimedValue(timestamp=point.timestamp, value=float(value)))
    result.sort(key=lambda sample: sample.timestamp)
    return result


class TourmetryManager:
    """Synchronize InfluxDB data, persist trips and manage journeys."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        client: InfluxDB1Client,
        *,
        store: Store[dict[str, Any]] | None = None,
    ) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self.client = client
        self._store = store or Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")
        self._data: dict[str, Any] = {
            "version": STORAGE_VERSION,
            "vehicles": {},
        }
        self._lock = asyncio.Lock()

    async def async_load(self) -> None:
        """Load stored trips from Home Assistant storage."""
        loaded = await self._store.async_load()
        if isinstance(loaded, dict) and isinstance(loaded.get("vehicles"), dict):
            self._data = {
                "version": STORAGE_VERSION,
                "vehicles": loaded["vehicles"],
            }

    async def async_save(self) -> None:
        """Persist the current trip store."""
        await self._store.async_save(self._data)

    def _get_entry(self) -> Any:
        return self.hass.config_entries.async_get_entry(self.entry_id)

    def _get_vehicles(self) -> dict[str, VehicleConfig]:
        entry = self._get_entry()
        if entry is None:
            return {}
        vehicles: dict[str, VehicleConfig] = {}
        for subentry in entry.get_subentries_of_type(SUBENTRY_TYPE_VEHICLE):
            vehicle = VehicleConfig.from_subentry(subentry)
            vehicles[vehicle.vehicle_id] = vehicle
        return vehicles

    def _get_vehicle(self, vehicle_id: str) -> VehicleConfig:
        vehicle = self._get_vehicles().get(vehicle_id)
        if vehicle is None:
            raise VehicleNotFoundError(vehicle_id)
        return vehicle

    @staticmethod
    def _journey_id_for_leg(leg_id: str) -> str:
        return leg_id.replace("-leg-", "-journey-", 1)

    @staticmethod
    def _empty_vehicle_state() -> dict[str, Any]:
        return {"last_sync": None, "legs": {}, "journeys": []}

    def _vehicle_state(self, vehicle_id: str) -> dict[str, Any] | None:
        state = self._data["vehicles"].get(vehicle_id)
        if not isinstance(state, dict):
            return None
        if not isinstance(state.get("legs"), dict):
            state["legs"] = {}
        if not isinstance(state.get("journeys"), list):
            state["journeys"] = []
        return state

    async def _async_fetch_role(
        self,
        vehicle: VehicleConfig,
        role: str,
        start: datetime,
        end: datetime,
    ) -> list[PreviewPoint]:
        binding = vehicle.bindings.get(role)
        if binding is None:
            return []
        return await self.client.async_fetch_binding(binding, start, end)

    async def _async_build_legs(
        self, vehicle: VehicleConfig, start: datetime, end: datetime
    ) -> list[dict[str, Any]]:
        tracker_binding = vehicle.bindings.get(ROLE_TRACKER)
        if tracker_binding is None:
            raise JourneyOperationError(
                f"Vehicle {vehicle.name!r} has no tracker binding"
            )

        roles = [
            role
            for role in (
                ROLE_TRACKER,
                ROLE_ODOMETER,
                ROLE_BATTERY_LEVEL,
                ROLE_FUEL_LEVEL,
            )
            if role in vehicle.bindings
        ]
        fetched = await asyncio.gather(
            *(self._async_fetch_role(vehicle, role, start, end) for role in roles)
        )
        by_role = dict(zip(roles, fetched, strict=True))

        track_points = _to_track_points(by_role.get(ROLE_TRACKER, []))
        odometer_series = _to_timed_values(by_role.get(ROLE_ODOMETER, []))
        battery_series = _to_timed_values(by_role.get(ROLE_BATTERY_LEVEL, []))
        fuel_series = _to_timed_values(by_role.get(ROLE_FUEL_LEVEL, []))

        legs: list[dict[str, Any]] = []
        for detected in detect_legs(track_points):
            leg_id = (
                f"{vehicle.vehicle_id}-leg-{int(detected.start.timestamp() * 1000)}"
            )
            legs.append(
                build_leg(
                    vehicle,
                    leg_id,
                    detected,
                    odometer_series=odometer_series,
                    battery_series=battery_series,
                    fuel_series=fuel_series,
                )
            )
        return legs

    def _reconcile_journeys(
        self, old_journeys: list[Any], legs: dict[str, dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Preserve existing journey groups whose legs still exist."""
        groups: list[dict[str, Any]] = []
        used: set[str] = set()

        for group in old_journeys:
            if not isinstance(group, dict):
                continue
            leg_ids = [
                leg_id
                for leg_id in group.get("leg_ids", [])
                if leg_id in legs and leg_id not in used
            ]
            if not leg_ids:
                continue
            leg_ids = sorted(
                dict.fromkeys(leg_ids), key=lambda leg_id: legs[leg_id]["start"]
            )
            groups.append(
                {
                    "id": str(group.get("id") or self._journey_id_for_leg(leg_ids[0])),
                    "leg_ids": leg_ids,
                    "merged": len(leg_ids) > 1,
                }
            )
            used.update(leg_ids)

        for leg in sorted(legs.values(), key=lambda item: item["start"]):
            if leg["id"] not in used:
                groups.append(
                    {
                        "id": self._journey_id_for_leg(leg["id"]),
                        "leg_ids": [leg["id"]],
                        "merged": False,
                    }
                )

        groups.sort(key=lambda group: legs[group["leg_ids"][0]]["start"])
        return groups

    async def async_sync_vehicle(
        self,
        vehicle_id: str,
        *,
        days: int = DEFAULT_SYNC_DAYS,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Read InfluxDB for one vehicle, detect legs and persist results."""
        if not 1 <= days <= MAX_SYNC_DAYS:
            raise JourneyOperationError(
                f"Sync days must be between 1 and {MAX_SYNC_DAYS}"
            )

        async with self._lock:
            vehicle = self._get_vehicle(vehicle_id)
            end = (now or datetime.now(UTC)).astimezone(UTC)
            start = end - timedelta(days=days)

            try:
                built_legs = await self._async_build_legs(vehicle, start, end)
            except InfluxError:
                raise
            except JourneyOperationError:
                raise

            previous = self._vehicle_state(vehicle_id) or self._empty_vehicle_state()
            legs = {leg["id"]: leg for leg in built_legs}
            journeys = self._reconcile_journeys(previous.get("journeys", []), legs)
            self._data["vehicles"][vehicle_id] = {
                "last_sync": end.isoformat(),
                "legs": legs,
                "journeys": journeys,
            }
            await self.async_save()

            return {
                "vehicle_id": vehicle_id,
                "legs": len(legs),
                "journeys": len(journeys),
                "last_sync": end.isoformat(),
            }

    @staticmethod
    def _strip_leg(leg: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in leg.items() if key != "track"}

    @staticmethod
    def _carrier_totals(
        legs: list[dict[str, Any]],
        *,
        energy_key: str,
        consumption_key: str,
        estimated_key: str,
        distance_m: float | None,
    ) -> tuple[float | None, float | None, bool]:
        if not legs or any(leg.get(energy_key) is None for leg in legs):
            return None, None, False
        total = sum(float(leg[energy_key]) for leg in legs)
        estimated = any(bool(leg.get(estimated_key)) for leg in legs)
        consumption = None
        if distance_m is not None and distance_m > 0:
            consumption = round(total / (distance_m / 1000.0) * 100.0, 1)
        return round(total, 3), consumption, estimated

    def _build_journey(
        self,
        vehicle: VehicleConfig,
        group: dict[str, Any],
        legs_map: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        legs = sorted(
            (
                legs_map[leg_id]
                for leg_id in group.get("leg_ids", [])
                if leg_id in legs_map
            ),
            key=lambda leg: leg["start"],
        )
        if not legs:
            raise JourneyNotFoundError(str(group.get("id")))

        start = _parse_timestamp(legs[0]["start"])
        end = _parse_timestamp(legs[-1]["end"])
        total_duration_s = round((end - start).total_seconds(), 1)
        driving_duration_s = round(sum(leg["duration_s"] for leg in legs), 1)

        stops: list[dict[str, Any]] = []
        for previous, current in zip(legs, legs[1:], strict=False):
            stop_start = _parse_timestamp(previous["end"])
            stop_end = _parse_timestamp(current["start"])
            if stop_end > stop_start:
                stops.append(
                    {
                        "start": stop_start.isoformat(),
                        "end": stop_end.isoformat(),
                        "duration_s": round((stop_end - stop_start).total_seconds(), 1),
                    }
                )

        if all(leg.get("distance_m") is not None for leg in legs):
            distance_m: float | None = round(
                sum(float(leg["distance_m"]) for leg in legs), 1
            )
        else:
            distance_m = None

        sources = {
            leg.get("distance_source") for leg in legs if leg.get("distance_source")
        }
        if len(sources) == 1:
            distance_source = next(iter(sources))
        elif sources:
            distance_source = "mixed"
        else:
            distance_source = None

        electric_energy, electric_consumption, electric_estimated = (
            self._carrier_totals(
                legs,
                energy_key="electric_energy_kwh",
                consumption_key="electric_consumption_kwh_100km",
                estimated_key="electric_estimated",
                distance_m=distance_m,
            )
        )
        fuel_consumed, fuel_consumption, fuel_estimated = self._carrier_totals(
            legs,
            energy_key="fuel_consumed_l",
            consumption_key="fuel_consumption_l_100km",
            estimated_key="fuel_estimated",
            distance_m=distance_m,
        )

        quality = sorted({code for leg in legs for code in leg.get("quality", [])})

        return {
            "id": group["id"],
            "vehicle_id": vehicle.vehicle_id,
            "vehicle_name": vehicle.name,
            "vehicle_type": vehicle.vehicle_type,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "total_duration_s": total_duration_s,
            "driving_duration_s": driving_duration_s,
            "distance_m": distance_m,
            "distance_source": distance_source,
            "raw_distance_m": round(
                sum(float(leg.get("raw_distance_m") or 0) for leg in legs), 1
            ),
            "electric_energy_kwh": electric_energy,
            "electric_consumption_kwh_100km": electric_consumption,
            "electric_estimated": electric_estimated,
            "fuel_consumed_l": fuel_consumed,
            "fuel_consumption_l_100km": fuel_consumption,
            "fuel_estimated": fuel_estimated,
            "quality": quality,
            "merged": len(legs) > 1,
            "stops": stops,
            "legs": [self._strip_leg(leg) for leg in legs],
        }

    def list_vehicles_state(self) -> list[dict[str, Any]]:
        """Return per-vehicle sync metadata for configured vehicles."""
        result: list[dict[str, Any]] = []
        for vehicle in self._get_vehicles().values():
            state = self._vehicle_state(vehicle.vehicle_id) or {}
            result.append(
                {
                    "vehicle_id": vehicle.vehicle_id,
                    "name": vehicle.name,
                    "last_sync": state.get("last_sync"),
                }
            )
        return result

    def list_journeys(self, vehicle_id: str | None = None) -> dict[str, Any]:
        """Return journeys (newest first) for one or all vehicles."""
        vehicles = self._get_vehicles()
        if vehicle_id is not None and vehicle_id not in vehicles:
            raise VehicleNotFoundError(vehicle_id)

        journeys: list[dict[str, Any]] = []
        selected_vehicles = (
            [vehicles[vehicle_id]] if vehicle_id else list(vehicles.values())
        )
        for vehicle in selected_vehicles:
            state = self._vehicle_state(vehicle.vehicle_id)
            if state is None:
                continue
            legs = state.get("legs", {})
            for group in state.get("journeys", []):
                try:
                    journeys.append(self._build_journey(vehicle, group, legs))
                except JourneyNotFoundError:
                    continue

        journeys.sort(key=lambda journey: journey["start"], reverse=True)
        result: dict[str, Any] = {"journeys": journeys}
        if vehicle_id is not None:
            state = self._vehicle_state(vehicle_id) or {}
            result["vehicle_id"] = vehicle_id
            result["last_sync"] = state.get("last_sync")
        return result

    def get_journey(self, journey_id: str) -> dict[str, Any]:
        """Return one journey by ID."""
        for vehicle in self._get_vehicles().values():
            state = self._vehicle_state(vehicle.vehicle_id)
            if state is None:
                continue
            for group in state.get("journeys", []):
                if group.get("id") == journey_id:
                    return self._build_journey(vehicle, group, state.get("legs", {}))
        raise JourneyNotFoundError(journey_id)

    def _locate_journey(
        self, journey_id: str
    ) -> tuple[VehicleConfig, dict[str, Any], int]:
        for vehicle in self._get_vehicles().values():
            state = self._vehicle_state(vehicle.vehicle_id)
            if state is None:
                continue
            for index, group in enumerate(state.get("journeys", [])):
                if group.get("id") == journey_id:
                    return vehicle, state, index
        raise JourneyNotFoundError(journey_id)

    async def async_merge_journeys(self, journey_ids: list[str]) -> dict[str, Any]:
        """Merge adjacent journeys of one vehicle into a single journey."""
        unique_ids = list(dict.fromkeys(journey_ids))
        if len(unique_ids) < 2:
            raise JourneyOperationError("At least two journeys are required to merge")

        async with self._lock:
            located = [self._locate_journey(jid) for jid in unique_ids]
            if len({item[0].vehicle_id for item in located}) > 1:
                raise JourneyOperationError(
                    "All journeys must belong to the same vehicle"
                )
            vehicle, state, _ = located[0]

            legs_map = state["legs"]
            ordered_groups = sorted(
                state["journeys"],
                key=lambda group: legs_map[group["leg_ids"][0]]["start"],
            )
            selected = set(unique_ids)
            positions = [
                index
                for index, group in enumerate(ordered_groups)
                if group.get("id") in selected
            ]
            if positions != list(range(min(positions), max(positions) + 1)):
                raise JourneyOperationError("Only adjacent journeys can be merged")

            first_position = min(positions)
            last_position = max(positions)
            combined_leg_ids: list[str] = []
            for group in ordered_groups[first_position : last_position + 1]:
                combined_leg_ids.extend(group["leg_ids"])
            combined_leg_ids.sort(key=lambda leg_id: legs_map[leg_id]["start"])

            merged_group = {
                "id": ordered_groups[first_position]["id"],
                "leg_ids": combined_leg_ids,
                "merged": True,
            }
            new_groups = ordered_groups[:first_position]
            new_groups.append(merged_group)
            new_groups.extend(ordered_groups[last_position + 1 :])
            state["journeys"] = new_groups
            await self.async_save()

            return self._build_journey(vehicle, merged_group, legs_map)

    async def async_split_journey(self, journey_id: str) -> list[dict[str, Any]]:
        """Split a merged journey back into single-leg journeys."""
        async with self._lock:
            vehicle, state, index = self._locate_journey(journey_id)
            group = state["journeys"][index]
            leg_ids = sorted(
                group.get("leg_ids", []),
                key=lambda leg_id: state["legs"][leg_id]["start"],
            )
            if len(leg_ids) < 2:
                raise JourneyOperationError(
                    "Journey has only one leg and cannot be split"
                )

            new_groups: list[dict[str, Any]] = []
            for current_index, current_group in enumerate(state["journeys"]):
                if current_index != index:
                    new_groups.append(current_group)
                    continue
                for leg_id in leg_ids:
                    new_groups.append(
                        {
                            "id": self._journey_id_for_leg(leg_id),
                            "leg_ids": [leg_id],
                            "merged": False,
                        }
                    )

            legs_map = state["legs"]
            new_groups.sort(key=lambda group: legs_map[group["leg_ids"][0]]["start"])
            state["journeys"] = new_groups
            await self.async_save()

            return [
                self._build_journey(vehicle, group_item, legs_map)
                for group_item in new_groups
                if group_item["id"]
                in {self._journey_id_for_leg(leg_id) for leg_id in leg_ids}
            ]
