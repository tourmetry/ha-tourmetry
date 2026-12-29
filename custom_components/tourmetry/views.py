"""HTTP views for the TourMetry frontend."""

from __future__ import annotations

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
