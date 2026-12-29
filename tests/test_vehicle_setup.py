"""Tests for vehicle preview helpers."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest

from custom_components.tourmetry.const import (
    CONF_BATTERY_LEVEL_ENTITY_ID,
    CONF_ODOMETER_ENTITY_ID,
    CONF_TRACKER_ENTITY_ID,
    ROLE_BATTERY_LEVEL,
    ROLE_ODOMETER,
    ROLE_TRACKER,
)
from custom_components.tourmetry.influx import InfluxMappingError
from custom_components.tourmetry.models import (
    EntityBinding,
    PreviewPoint,
    RolePreview,
)
from custom_components.tourmetry.vehicle_setup import (
    VehicleSetupError,
    async_preview_vehicle,
    format_preview_summary,
)


class FakeClient:
    """Fake discovery client returning scripted bindings and previews."""

    def __init__(self, *, fail_role: str | None = None) -> None:
        self.fail_role = fail_role
        self.calls: list[tuple[str, str, str | None]] = []

    async def async_discover_binding(
        self, *, role: str, entity_id: str, unit_hint: str | None = None
    ) -> EntityBinding:
        self.calls.append((role, entity_id, unit_hint))
        if role == self.fail_role:
            raise InfluxMappingError(f"no mapping for {entity_id}")
        if role == ROLE_TRACKER:
            return EntityBinding.create(
                role=role,
                entity_id=entity_id,
                measurement=entity_id,
                fields=("latitude", "longitude"),
            )
        units = {ROLE_ODOMETER: "km", ROLE_BATTERY_LEVEL: "%"}
        return EntityBinding.create(
            role=role,
            entity_id=entity_id,
            measurement=units[role],
            fields=("value",),
            unit=unit_hint,
        )

    async def async_preview_binding(self, binding: EntityBinding) -> RolePreview:
        if binding.role == ROLE_TRACKER:
            values = {"latitude": 50.879, "longitude": 9.14078}
        else:
            values = {"value": 16855 if binding.role == ROLE_ODOMETER else 30}
        return RolePreview(
            binding=binding,
            points=(
                PreviewPoint(
                    timestamp=datetime(2026, 12, 27, 8, 47, tzinfo=UTC),
                    values=values,
                ),
            ),
        )


def test_preview_vehicle_discovers_only_selected_roles() -> None:
    client = FakeClient()
    requested = {
        CONF_TRACKER_ENTITY_ID: "device_tracker.car",
        CONF_ODOMETER_ENTITY_ID: "sensor.car_odometer",
        CONF_BATTERY_LEVEL_ENTITY_ID: "sensor.car_battery",
    }
    hints = {
        "sensor.car_odometer": "km",
        "sensor.car_battery": "%",
    }

    bindings, previews = asyncio.run(
        async_preview_vehicle(client, requested, hints)  # type: ignore[arg-type]
    )

    assert set(bindings) == {ROLE_TRACKER, ROLE_ODOMETER, ROLE_BATTERY_LEVEL}
    assert set(previews) == set(bindings)
    assert client.calls == [
        (ROLE_TRACKER, "device_tracker.car", None),
        (ROLE_ODOMETER, "sensor.car_odometer", "km"),
        (ROLE_BATTERY_LEVEL, "sensor.car_battery", "%"),
    ]


def test_preview_vehicle_wraps_mapping_error_with_role() -> None:
    client = FakeClient(fail_role=ROLE_ODOMETER)
    requested = {
        CONF_TRACKER_ENTITY_ID: "device_tracker.car",
        CONF_ODOMETER_ENTITY_ID: "sensor.car_odometer",
    }

    with pytest.raises(VehicleSetupError) as exc_info:
        asyncio.run(
            async_preview_vehicle(
                client,
                requested,
                {},  # type: ignore[arg-type]
            )
        )

    assert exc_info.value.role == ROLE_ODOMETER
    assert "sensor.car_odometer" in exc_info.value.message


def test_format_preview_summary_english() -> None:
    client = FakeClient()
    requested = {
        CONF_TRACKER_ENTITY_ID: "device_tracker.car",
        CONF_ODOMETER_ENTITY_ID: "sensor.car_odometer",
    }
    bindings, previews = asyncio.run(
        async_preview_vehicle(client, requested, {})  # type: ignore[arg-type]
    )

    summary = format_preview_summary(bindings, previews, "en")

    assert "**Tracker:** `device_tracker.car`" in summary
    assert "`device_tracker.car` (`latitude`, `longitude`)" in summary
    assert "50.87900, 9.14078" in summary
    assert "**Odometer:** `sensor.car_odometer` → `km` (`value`)" in summary
    assert "16855" in summary


def test_format_preview_summary_german_and_empty_preview() -> None:
    binding = EntityBinding.create(
        role=ROLE_BATTERY_LEVEL,
        entity_id="sensor.car_battery",
        measurement="%",
        fields=("value",),
        unit="%",
    )
    preview = RolePreview(binding=binding, points=())

    summary = format_preview_summary(
        {ROLE_BATTERY_LEVEL: binding},
        {ROLE_BATTERY_LEVEL: preview},
        "de",
    )

    assert "**Akkustand:**" in summary
    assert "keine Messpunkte in den letzten 30 Tagen" in summary
