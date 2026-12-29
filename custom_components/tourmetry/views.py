"""HTTP views for the TourMetry frontend."""

from __future__ import annotations

import asyncio
from typing import Any

from homeassistant.components.http import HomeAssistantView

from .const import (
    CONF_ENTITY_BINDINGS,
    CONF_TANK_CAPACITY_L,
    CONF_USABLE_BATTERY_KWH,
    CONF_VEHICLE_TYPE,
    DOMAIN,
    SUBENTRY_TYPE_VEHICLE,
)
from .influx import InfluxError
from .models import EntityBinding


def _find_vehicle(hass: Any, vehicle_id: str) -> tuple[Any, Any] | None:
    """Return the parent config entry and vehicle subentry for an ID."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        for subentry in entry.get_subentries_of_type(SUBENTRY_TYPE_VEHICLE):
            if subentry.subentry_id == vehicle_id:
                return entry, subentry
    return None


def _binding_summary(binding: EntityBinding) -> dict[str, Any]:
    return {
        "entity_id": binding.entity_id,
        "measurement": binding.measurement,
        "fields": list(binding.fields),
        "unit": binding.unit,
    }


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
