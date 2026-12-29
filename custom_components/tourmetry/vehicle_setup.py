"""Helpers for vehicle setup, discovery and preview formatting."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .const import (
    PREVIEW_DAYS,
    ROLE_BATTERY_LEVEL,
    ROLE_ENTITY_KEYS,
    ROLE_FUEL_LEVEL,
    ROLE_ODOMETER,
    ROLE_TRACKER,
)
from .influx import InfluxDB1Client, InfluxMappingError
from .models import EntityBinding, RolePreview

_ROLE_LABELS: dict[str, dict[str, str]] = {
    "de": {
        ROLE_TRACKER: "Tracker",
        ROLE_ODOMETER: "Kilometerstand",
        ROLE_BATTERY_LEVEL: "Akkustand",
        ROLE_FUEL_LEVEL: "Tankfüllung",
    },
    "en": {
        ROLE_TRACKER: "Tracker",
        ROLE_ODOMETER: "Odometer",
        ROLE_BATTERY_LEVEL: "Battery level",
        ROLE_FUEL_LEVEL: "Fuel level",
    },
}

_NO_SAMPLES = {
    "de": "keine Messpunkte in den letzten {days} Tagen",
    "en": "no samples in the last {days} days",
}


class VehicleSetupError(Exception):
    """Raised when one selected vehicle entity cannot be mapped."""

    def __init__(self, role: str, message: str) -> None:
        super().__init__(message)
        self.role = role
        self.message = message


async def async_preview_vehicle(
    client: InfluxDB1Client,
    requested_entities: Mapping[str, Any],
    unit_hints: Mapping[str, str | None],
) -> tuple[dict[str, EntityBinding], dict[str, RolePreview]]:
    """Discover bindings and fetch previews for all selected vehicle entities."""
    bindings: dict[str, EntityBinding] = {}
    previews: dict[str, RolePreview] = {}

    for role, conf_key in ROLE_ENTITY_KEYS.items():
        entity_id = requested_entities.get(conf_key)
        if not entity_id:
            continue
        entity_id = str(entity_id)
        try:
            binding = await client.async_discover_binding(
                role=role,
                entity_id=entity_id,
                unit_hint=unit_hints.get(entity_id),
            )
            preview = await client.async_preview_binding(binding)
        except InfluxMappingError as err:
            raise VehicleSetupError(role, str(err)) from err

        bindings[role] = binding
        previews[role] = preview

    return bindings, previews


def format_preview_summary(
    bindings: Mapping[str, EntityBinding],
    previews: Mapping[str, RolePreview],
    language: str = "en",
) -> str:
    """Format a human-readable summary of discovered mappings and samples."""
    lang = "de" if language.lower().startswith("de") else "en"
    role_labels = _ROLE_LABELS[lang]
    lines: list[str] = []

    for role in ROLE_ENTITY_KEYS:
        binding = bindings.get(role)
        preview = previews.get(role)
        if binding is None or preview is None:
            continue

        fields = ", ".join(f"`{field}`" for field in binding.fields)
        lines.append(
            f"- **{role_labels[role]}:** `{binding.entity_id}` → "
            f"`{binding.measurement}` ({fields})"
        )

        if not preview.points:
            lines.append("  " + _NO_SAMPLES[lang].format(days=PREVIEW_DAYS))
            continue

        for point in preview.points[:3]:
            timestamp = point.timestamp.astimezone().strftime("%d.%m.%Y %H:%M")
            if role == ROLE_TRACKER:
                latitude = point.values.get("latitude")
                longitude = point.values.get("longitude")
                if isinstance(latitude, (int, float)) and isinstance(
                    longitude, (int, float)
                ):
                    value_text = f"{latitude:.5f}, {longitude:.5f}"
                else:
                    value_text = "–"
            else:
                raw_value = point.values.get("value")
                if isinstance(raw_value, (int, float)):
                    value_text = f"{raw_value:g}"
                else:
                    value_text = "–" if raw_value is None else str(raw_value)
                if binding.unit:
                    value_text = f"{value_text} {binding.unit}"

            lines.append(f"  {timestamp} · {value_text}")

    return "\n".join(lines)
