"""HTTP views for the TourMetry frontend."""

from __future__ import annotations

import asyncio
import math
from datetime import UTC, datetime
from typing import Any

from homeassistant.components.http import HomeAssistantView

from .const import (
    CONF_ENTITY_BINDINGS,
    CONF_TANK_CAPACITY_L,
    CONF_USABLE_BATTERY_KWH,
    CONF_VEHICLE_TYPE,
    DEFAULT_JOURNEY_PAGE_SIZE,
    DEFAULT_SYNC_DAYS,
    DOMAIN,
    MAX_JOURNEY_PAGE_SIZE,
    SUBENTRY_TYPE_VEHICLE,
)
from .influx import InfluxError
from .manager import (
    JourneyFilterError,
    JourneyNotFoundError,
    JourneyOperationError,
    MatchingDisabledError,
    MatchingInProgressError,
    MatchingNotConfiguredError,
    TourmetryManager,
    VehicleNotFoundError,
)
from .map_matching import resolve_matching_settings
from .map_settings import resolve_map_settings
from .models import EntityBinding


def _parse_filter_timestamp(value: str) -> datetime:
    """Parse an ISO timestamp query parameter into an aware UTC datetime."""
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError) as err:
        raise JourneyFilterError("Invalid date filter") from err
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _parse_filter_distance(value: str, name: str) -> float:
    """Parse a non-negative finite distance filter in meters."""
    try:
        parsed = float(value)
    except (TypeError, ValueError) as err:
        raise JourneyFilterError(f"Invalid {name}") from err
    if not math.isfinite(parsed) or parsed < 0:
        raise JourneyFilterError(f"Invalid {name}")
    return parsed


def _find_vehicle(hass: Any, vehicle_id: str) -> tuple[Any, Any] | None:
    """Return the parent config entry and vehicle subentry for an ID."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        for subentry in entry.get_subentries_of_type(SUBENTRY_TYPE_VEHICLE):
            if subentry.subentry_id == vehicle_id:
                return entry, subentry
    return None


def _manager_for_entry(entry: Any) -> TourmetryManager | None:
    runtime_data = getattr(entry, "runtime_data", None)
    return getattr(runtime_data, "manager", None)


def _binding_summary(binding: EntityBinding) -> dict[str, Any]:
    return {
        "entity_id": binding.entity_id,
        "measurement": binding.measurement,
        "fields": list(binding.fields),
        "unit": binding.unit,
    }


class TourmetrySettingsView(HomeAssistantView):
    """Return public frontend settings without any secrets."""

    url = "/api/tourmetry/settings"
    name = "api:tourmetry:settings"
    requires_auth = True

    async def get(self, request: Any) -> Any:
        """Return resolved map and map matching settings without secrets."""
        hass = request.app["hass"]
        entries = hass.config_entries.async_entries(DOMAIN)
        options = entries[0].options if entries else {}
        return self.json(
            {
                "map": resolve_map_settings(options),
                "matching": resolve_matching_settings(options),
            }
        )


class TourmetryVehiclesView(HomeAssistantView):
    """Return the configured TourMetry vehicles without any secrets."""

    url = "/api/tourmetry/vehicles"
    name = "api:tourmetry:vehicles"
    requires_auth = True

    async def get(self, request: Any) -> Any:
        """Return configured vehicles and their role mappings."""
        hass = request.app["hass"]
        vehicles: list[dict[str, Any]] = []

        for entry in hass.config_entries.async_entries(DOMAIN):
            for subentry in entry.get_subentries_of_type(SUBENTRY_TYPE_VEHICLE):
                data = subentry.data
                bindings = data.get(CONF_ENTITY_BINDINGS, {})
                vehicles.append(
                    {
                        "id": subentry.subentry_id,
                        "name": subentry.title,
                        "vehicle_type": data.get(CONF_VEHICLE_TYPE),
                        "usable_battery_kwh": data.get(CONF_USABLE_BATTERY_KWH),
                        "tank_capacity_l": data.get(CONF_TANK_CAPACITY_L),
                        "roles": {
                            role: {
                                "entity_id": binding.get("entity_id"),
                                "measurement": binding.get("measurement"),
                            }
                            for role, binding in bindings.items()
                        },
                    }
                )

        return self.json({"vehicles": vehicles})


class TourmetryVehiclePreviewView(HomeAssistantView):
    """Return the latest live InfluxDB samples for one vehicle."""

    url = "/api/tourmetry/vehicles/{vehicle_id}/preview"
    name = "api:tourmetry:vehicle_preview"
    requires_auth = True

    async def _preview_role(
        self, client: Any, binding: EntityBinding
    ) -> dict[str, Any]:
        result = {"role": binding.role, **_binding_summary(binding)}
        try:
            preview = await client.async_preview_binding(binding)
        except InfluxError as err:
            return {
                **result,
                "samples": [],
                "error": str(err),
            }

        return {
            **result,
            "samples": [
                {
                    "timestamp": point.timestamp.isoformat(),
                    "values": point.values,
                }
                for point in preview.points
            ],
            "error": None,
        }

    async def get(self, request: Any, vehicle_id: str) -> Any:
        """Return live preview samples for the vehicle's mapped entities."""
        hass = request.app["hass"]
        found = _find_vehicle(hass, vehicle_id)
        if found is None:
            return self.json({"error": "vehicle_not_found"}, status_code=404)

        entry, subentry = found
        runtime_data = getattr(entry, "runtime_data", None)
        client = getattr(runtime_data, "client", None)
        if client is None:
            return self.json({"error": "influx_not_ready"}, status_code=503)

        bindings_data = subentry.data.get(CONF_ENTITY_BINDINGS, {})
        bindings = [
            EntityBinding.from_dict(binding_data)
            for binding_data in bindings_data.values()
            if isinstance(binding_data, dict)
        ]
        roles = await asyncio.gather(
            *(self._preview_role(client, binding) for binding in bindings)
        )

        return self.json(
            {
                "vehicle": {
                    "id": subentry.subentry_id,
                    "name": subentry.title,
                    "vehicle_type": subentry.data.get(CONF_VEHICLE_TYPE),
                },
                "roles": list(roles),
            }
        )


class TourmetryJourneysView(HomeAssistantView):
    """Return journeys for one vehicle."""

    url = "/api/tourmetry/vehicles/{vehicle_id}/journeys"
    name = "api:tourmetry:journeys"
    requires_auth = True

    async def get(self, request: Any, vehicle_id: str) -> Any:
        """Return journeys and sync metadata for a vehicle."""
        hass = request.app["hass"]
        found = _find_vehicle(hass, vehicle_id)
        if found is None:
            return self.json({"error": "vehicle_not_found"}, status_code=404)
        entry, subentry = found
        manager = _manager_for_entry(entry)
        if manager is None:
            return self.json({"error": "manager_not_ready"}, status_code=503)

        try:
            limit = int(request.query.get("limit", DEFAULT_JOURNEY_PAGE_SIZE))
            offset = int(request.query.get("offset", 0))
        except (TypeError, ValueError):
            return self.json({"error": "invalid_pagination"}, status_code=400)
        if not 1 <= limit <= MAX_JOURNEY_PAGE_SIZE or offset < 0:
            return self.json({"error": "invalid_pagination"}, status_code=400)

        try:
            raw_from = request.query.get("from")
            raw_to = request.query.get("to")
            raw_min = request.query.get("min_distance_m")
            raw_max = request.query.get("max_distance_m")
            start = _parse_filter_timestamp(raw_from) if raw_from else None
            end = _parse_filter_timestamp(raw_to) if raw_to else None
            min_distance_m = (
                _parse_filter_distance(raw_min, "min_distance_m")
                if raw_min not in (None, "")
                else None
            )
            max_distance_m = (
                _parse_filter_distance(raw_max, "max_distance_m")
                if raw_max not in (None, "")
                else None
            )
            if start is not None and end is not None and start >= end:
                raise JourneyFilterError("Date filter start must be before end")
            if (
                min_distance_m is not None
                and max_distance_m is not None
                and min_distance_m > max_distance_m
            ):
                raise JourneyFilterError(
                    "Minimum distance must not exceed maximum distance"
                )
        except JourneyFilterError:
            return self.json({"error": "invalid_filter"}, status_code=400)

        try:
            result = manager.list_journeys(
                vehicle_id,
                limit=limit,
                offset=offset,
                start=start,
                end=end,
                min_distance_m=min_distance_m,
                max_distance_m=max_distance_m,
            )
        except VehicleNotFoundError:
            return self.json({"error": "vehicle_not_found"}, status_code=404)
        except JourneyFilterError:
            return self.json({"error": "invalid_filter"}, status_code=400)
        except JourneyOperationError:
            return self.json({"error": "invalid_pagination"}, status_code=400)

        result["vehicle"] = {
            "id": subentry.subentry_id,
            "name": subentry.title,
            "vehicle_type": subentry.data.get(CONF_VEHICLE_TYPE),
        }
        return self.json(result)


class TourmetryJourneyDetailView(HomeAssistantView):
    """Return one journey with legs, stops and metrics."""

    url = "/api/tourmetry/journeys/{journey_id}"
    name = "api:tourmetry:journey_detail"
    requires_auth = True

    async def get(self, request: Any, journey_id: str) -> Any:
        """Return a journey by ID."""
        hass = request.app["hass"]
        for entry in hass.config_entries.async_entries(DOMAIN):
            manager = _manager_for_entry(entry)
            if manager is None:
                continue
            try:
                return self.json(manager.get_journey(journey_id))
            except JourneyNotFoundError:
                continue
        return self.json({"error": "journey_not_found"}, status_code=404)


class TourmetryJourneyMatchView(HomeAssistantView):
    """Map-match the legs of one journey through the configured provider."""

    url = "/api/tourmetry/journeys/{journey_id}/match"
    name = "api:tourmetry:journey_match"
    requires_auth = True

    async def post(self, request: Any, journey_id: str) -> Any:
        """Run map matching for the selected journey."""
        hass = request.app["hass"]
        try:
            payload = await request.json()
        except Exception:
            return self.json({"error": "invalid_json"}, status_code=400)
        if not isinstance(payload, dict):
            return self.json({"error": "invalid_body"}, status_code=400)
        force = payload.get("force", False)
        if not isinstance(force, bool):
            return self.json({"error": "invalid_force"}, status_code=400)

        for entry in hass.config_entries.async_entries(DOMAIN):
            manager = _manager_for_entry(entry)
            if manager is None:
                continue
            try:
                result = await manager.async_match_journey(journey_id, force=force)
            except JourneyNotFoundError:
                continue
            except MatchingDisabledError:
                return self.json({"error": "matching_disabled"}, status_code=400)
            except MatchingNotConfiguredError:
                return self.json({"error": "matching_not_configured"}, status_code=400)
            except MatchingInProgressError:
                return self.json({"error": "matching_in_progress"}, status_code=409)
            except JourneyOperationError as err:
                return self.json({"error": str(err)}, status_code=400)
            return self.json(result)

        return self.json({"error": "journey_not_found"}, status_code=404)


class TourmetrySyncView(HomeAssistantView):
    """Trigger a read-only InfluxDB sync for one vehicle."""

    url = "/api/tourmetry/vehicles/{vehicle_id}/sync"
    name = "api:tourmetry:sync"
    requires_auth = True

    async def post(self, request: Any, vehicle_id: str) -> Any:
        """Sync a vehicle and return the number of detected trips."""
        hass = request.app["hass"]
        found = _find_vehicle(hass, vehicle_id)
        if found is None:
            return self.json({"error": "vehicle_not_found"}, status_code=404)
        entry, _ = found
        manager = _manager_for_entry(entry)
        if manager is None:
            return self.json({"error": "manager_not_ready"}, status_code=503)

        try:
            days = int(request.query.get("days", DEFAULT_SYNC_DAYS))
        except (TypeError, ValueError):
            return self.json({"error": "invalid_days"}, status_code=400)

        try:
            result = await manager.async_sync_vehicle(vehicle_id, days=days)
        except VehicleNotFoundError:
            return self.json({"error": "vehicle_not_found"}, status_code=404)
        except JourneyOperationError as err:
            return self.json({"error": str(err)}, status_code=400)
        except InfluxError as err:
            return self.json({"error": str(err)}, status_code=502)
        return self.json({"status": "ok", **result})


class TourmetryJourneyMergeView(HomeAssistantView):
    """Merge adjacent journeys of one vehicle."""

    url = "/api/tourmetry/journeys/merge"
    name = "api:tourmetry:journey_merge"
    requires_auth = True

    async def post(self, request: Any) -> Any:
        """Merge the provided adjacent journey IDs."""
        hass = request.app["hass"]
        try:
            payload = await request.json()
        except Exception:
            return self.json({"error": "invalid_json"}, status_code=400)
        journey_ids = payload.get("journey_ids") if isinstance(payload, dict) else None
        if (
            not isinstance(journey_ids, list)
            or not journey_ids
            or not all(isinstance(item, str) for item in journey_ids)
        ):
            return self.json({"error": "invalid_journey_ids"}, status_code=400)

        for entry in hass.config_entries.async_entries(DOMAIN):
            manager = _manager_for_entry(entry)
            if manager is None:
                continue
            try:
                result = await manager.async_merge_journeys(journey_ids)
            except JourneyNotFoundError:
                continue
            except JourneyOperationError as err:
                return self.json({"error": str(err)}, status_code=400)
            return self.json({"journey": result})

        return self.json({"error": "journey_not_found"}, status_code=404)


class TourmetryJourneySplitView(HomeAssistantView):
    """Split a merged journey back into single-leg journeys."""

    url = "/api/tourmetry/journeys/{journey_id}/split"
    name = "api:tourmetry:journey_split"
    requires_auth = True

    async def post(self, request: Any, journey_id: str) -> Any:
        """Split one journey into its legs."""
        hass = request.app["hass"]
        for entry in hass.config_entries.async_entries(DOMAIN):
            manager = _manager_for_entry(entry)
            if manager is None:
                continue
            try:
                result = await manager.async_split_journey(journey_id)
            except JourneyNotFoundError:
                continue
            except JourneyOperationError as err:
                return self.json({"error": str(err)}, status_code=400)
            return self.json({"journeys": result})

        return self.json({"error": "journey_not_found"}, status_code=404)


class TourmetryLegSplitView(HomeAssistantView):
    """Split one leg at a stop or timestamp into independent journeys."""

    url = "/api/tourmetry/journeys/{journey_id}/split-leg"
    name = "api:tourmetry:leg_split"
    requires_auth = True

    async def post(self, request: Any, journey_id: str) -> Any:
        """Split a leg inside a journey."""
        hass = request.app["hass"]
        try:
            payload = await request.json()
        except Exception:
            return self.json({"error": "invalid_json"}, status_code=400)
        if not isinstance(payload, dict):
            return self.json({"error": "invalid_body"}, status_code=400)

        leg_id = payload.get("leg_id")
        stop_id = payload.get("stop_id")
        split_at = payload.get("split_at")
        if not isinstance(leg_id, str) or not leg_id:
            return self.json({"error": "invalid_leg_id"}, status_code=400)
        if stop_id is not None and not isinstance(stop_id, str):
            return self.json({"error": "invalid_stop_id"}, status_code=400)
        if split_at is not None and not isinstance(split_at, str):
            return self.json({"error": "invalid_split_at"}, status_code=400)
        if stop_id is None and split_at is None:
            return self.json({"error": "missing_split_point"}, status_code=400)

        for entry in hass.config_entries.async_entries(DOMAIN):
            manager = _manager_for_entry(entry)
            if manager is None:
                continue
            try:
                result = await manager.async_split_leg(
                    journey_id,
                    leg_id,
                    stop_id=stop_id,
                    split_at=split_at,
                )
            except JourneyNotFoundError:
                continue
            except JourneyOperationError as err:
                return self.json({"error": str(err)}, status_code=400)
            except InfluxError as err:
                return self.json({"error": str(err)}, status_code=502)
            return self.json({"journeys": result})

        return self.json({"error": "journey_not_found"}, status_code=404)
