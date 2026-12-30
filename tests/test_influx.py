"""Tests for the InfluxDB 1.x client."""

from __future__ import annotations

import asyncio
import base64
import json
from datetime import UTC, datetime
from typing import Any

import aiohttp
import pytest

from custom_components.tourmetry.const import (
    ROLE_BATTERY_LEVEL,
    ROLE_ODOMETER,
    ROLE_TRACKER,
)
from custom_components.tourmetry.influx import (
    InfluxAuthError,
    InfluxConnectionError,
    InfluxDatabaseError,
    InfluxDB1Client,
    InfluxMappingError,
    InfluxQueryError,
    quote_identifier,
    quote_literal,
)
from custom_components.tourmetry.models import EntityBinding, InfluxConfig


class FakeResponse:
    """Async context manager mimicking an aiohttp response."""

    def __init__(self, status: int, text: str) -> None:
        self.status = status
        self._text = text

    async def __aenter__(self) -> FakeResponse:
        return self

    async def __aexit__(self, *args: Any) -> bool:
        return False

    async def text(self) -> str:
        return self._text


class FakeSession:
    """Fake aiohttp session returning scripted responses."""

    def __init__(
        self,
        responses: list[FakeResponse] | None = None,
        *,
        error: Exception | None = None,
    ) -> None:
        self._responses = list(responses or [])
        self._error = error
        self.calls: list[dict[str, Any]] = []

    def post(
        self,
        url: str,
        *,
        params: dict[str, str] | None = None,
        data: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> FakeResponse:
        self.calls.append(
            {
                "url": url,
                "params": params or {},
                "data": data or {},
                "headers": headers or {},
            }
        )
        if self._error is not None:
            raise self._error
        response = self._responses.pop(0)
        if isinstance(response, dict):
            return _json_response(response)
        return response


def _json_response(payload: Any, status: int = 200) -> FakeResponse:
    return FakeResponse(status, json.dumps(payload))


def _series_payload(
    name: str, columns: list[str], values: list[list[Any]]
) -> dict[str, Any]:
    return {
        "results": [
            {
                "statement_id": 0,
                "series": [{"name": name, "columns": columns, "values": values}],
            }
        ]
    }


def _tag_values_payload(measurements: list[str], object_id: str) -> dict[str, Any]:
    return {
        "results": [
            {
                "statement_id": 0,
                "series": [
                    {
                        "name": measurement,
                        "columns": ["key", "value"],
                        "values": [["entity_id", object_id]],
                    }
                    for measurement in measurements
                ],
            }
        ]
    }


def _field_keys_payload(measurement: str, fields: dict[str, str]) -> dict[str, Any]:
    return _series_payload(
        measurement,
        ["fieldKey", "fieldType"],
        [[field, field_type] for field, field_type in fields.items()],
    )


def _client(session: FakeSession, **overrides: Any) -> InfluxDB1Client:
    config = InfluxConfig(
        url="http://influx.local:8086",
        database="homeassistant",
        username="road",
        password="secret",
        **overrides,
    )
    return InfluxDB1Client(config, session)  # type: ignore[arg-type]


def test_validate_connection_success() -> None:
    session = FakeSession(
        [
            _series_payload(
                "databases",
                ["name"],
                [["homeassistant"], ["_internal"]],
            )
        ]
    )
    client = _client(session)

    asyncio.run(client.async_validate_connection())

    assert len(session.calls) == 1
    call = session.calls[0]
    assert call["url"] == "http://influx.local:8086/query"
    assert call["params"] == {"epoch": "ms"}
    assert call["data"] == {"q": "SHOW DATABASES"}
    assert call["headers"]["Authorization"].startswith("Basic ")
    encoded = call["headers"]["Authorization"].split(" ", 1)[1]
    assert base64.b64decode(encoded).decode() == "road:secret"


def test_validate_connection_auth_error() -> None:
    session = FakeSession([FakeResponse(401, '{"error":"authorization failed"}')])
    client = _client(session)

    with pytest.raises(InfluxAuthError):
        asyncio.run(client.async_validate_connection())


def test_validate_connection_missing_database() -> None:
    session = FakeSession([_series_payload("databases", ["name"], [["_internal"]])])
    client = _client(session)

    with pytest.raises(InfluxDatabaseError):
        asyncio.run(client.async_validate_connection())


def test_connection_error() -> None:
    session = FakeSession(error=aiohttp.ClientConnectionError("offline"))
    client = _client(session)

    with pytest.raises(InfluxConnectionError):
        asyncio.run(client.async_validate_connection())


def test_query_error_in_result() -> None:
    session = FakeSession(
        [
            _json_response(
                {"results": [{"statement_id": 0, "error": "database not found"}]}
            )
        ]
    )
    client = _client(session)

    with pytest.raises(InfluxQueryError, match="database not found"):
        asyncio.run(client.async_validate_connection())


def test_query_without_auth_sends_no_auth() -> None:
    session = FakeSession([_series_payload("databases", ["name"], [["homeassistant"]])])
    client = InfluxDB1Client(
        InfluxConfig(url="http://influx.local:8086", database="homeassistant"),
        session,  # type: ignore[arg-type]
    )

    asyncio.run(client.async_validate_connection())

    assert session.calls[0]["headers"] == {}


def test_discover_tracker_binding() -> None:
    entity_id = "device_tracker.grundstuck_zig_lo_10_e_device_tracker"
    object_id = entity_id.split(".", 1)[1]
    session = FakeSession(
        [
            _series_payload(entity_id, ["key", "value"], [["entity_id", object_id]]),
            _field_keys_payload(
                entity_id,
                {
                    "gps_accuracy": "float",
                    "latitude": "float",
                    "longitude": "float",
                    "state": "string",
                },
            ),
        ]
    )
    client = _client(session)

    binding = asyncio.run(
        client.async_discover_binding(role=ROLE_TRACKER, entity_id=entity_id)
    )

    assert binding.measurement == entity_id
    assert binding.fields == ("latitude", "longitude")
    assert binding.unit is None
    assert session.calls[0]["data"]["q"] == (
        'SHOW TAG VALUES FROM /.*/ WITH KEY = "entity_id" '
        f"WHERE \"entity_id\" = '{object_id}'"
    )
    assert session.calls[1]["data"]["q"] == (f'SHOW FIELD KEYS FROM "{entity_id}"')


def test_discover_numeric_prefers_unit_hint_and_caches_fields() -> None:
    session = FakeSession(
        [
            _tag_values_payload(["%", "state"], "car_soc"),
            _field_keys_payload("%", {"value": "float"}),
            _field_keys_payload("state", {"value": "float"}),
            _tag_values_payload(["%", "state"], "car_soc"),
        ]
    )
    client = _client(session)

    binding = asyncio.run(
        client.async_discover_binding(
            role=ROLE_BATTERY_LEVEL,
            entity_id="sensor.car_soc",
            unit_hint="%",
        )
    )

    assert binding.measurement == "%"
    assert binding.fields == ("value",)
    assert binding.unit == "%"

    # A second discovery reuses the cached field keys.
    second = asyncio.run(
        client.async_discover_binding(
            role=ROLE_BATTERY_LEVEL,
            entity_id="sensor.car_soc",
            unit_hint="%",
        )
    )
    assert second == binding
    assert len(session.calls) == 4


def test_discover_numeric_without_measurement_raises() -> None:
    session = FakeSession([{"results": [{"statement_id": 0}]}])
    client = _client(session)

    with pytest.raises(InfluxMappingError):
        asyncio.run(
            client.async_discover_binding(
                role=ROLE_ODOMETER, entity_id="sensor.car_odometer"
            )
        )


def test_discover_numeric_requires_numeric_value_field() -> None:
    session = FakeSession(
        [
            _series_payload("state", ["key", "value"], [["entity_id", "car_state"]]),
            _field_keys_payload("state", {"value": "string"}),
        ]
    )
    client = _client(session)

    with pytest.raises(InfluxMappingError):
        asyncio.run(
            client.async_discover_binding(
                role=ROLE_ODOMETER, entity_id="sensor.car_state"
            )
        )


def test_preview_binding_parses_samples_newest_first() -> None:
    binding = EntityBinding.create(
        role=ROLE_TRACKER,
        entity_id="device_tracker.car",
        measurement="device_tracker.car",
        fields=("latitude", "longitude"),
    )
    session = FakeSession(
        [
            _series_payload(
                "device_tracker.car",
                ["time", "latitude", "longitude"],
                [
                    [1798531200000, 50.1, 9.1],
                    [1798534800000, 50.2, 9.2],
                ],
            )
        ]
    )
    client = _client(session)

    preview = asyncio.run(client.async_preview_binding(binding))

    assert len(preview.points) == 2
    assert preview.points[0].timestamp == datetime.fromtimestamp(1798534800, tz=UTC)
    assert preview.points[0].values == {"latitude": 50.2, "longitude": 9.2}
    query = session.calls[0]["data"]["q"]
    assert query.startswith('SELECT "latitude", "longitude" FROM "device_tracker.car"')
    assert "ORDER BY time DESC LIMIT 5" in query


def test_preview_binding_without_rows_returns_empty() -> None:
    binding = EntityBinding.create(
        role=ROLE_ODOMETER,
        entity_id="sensor.odometer",
        measurement="km",
        fields=("value",),
        unit="km",
    )
    session = FakeSession([{"results": [{"statement_id": 0}]}])
    client = _client(session)

    preview = asyncio.run(client.async_preview_binding(binding))

    assert preview.points == ()


def test_fetch_binding_uses_time_range_and_sorts_ascending() -> None:
    binding = EntityBinding.create(
        role=ROLE_TRACKER,
        entity_id="device_tracker.car",
        measurement="device_tracker.car",
        fields=("latitude", "longitude"),
    )
    session = FakeSession(
        [
            _series_payload(
                "device_tracker.car",
                ["time", "latitude", "longitude"],
                [
                    [1798534800000, 50.2, 9.2],
                    [1798531200000, 50.1, 9.1],
                ],
            )
        ]
    )
    client = _client(session)
    start = datetime(2026, 12, 1, tzinfo=UTC)
    end = datetime(2026, 12, 31, tzinfo=UTC)

    points = asyncio.run(client.async_fetch_binding(binding, start, end))

    assert [point.values["latitude"] for point in points] == [50.1, 50.2]
    assert points[0].timestamp == datetime.fromtimestamp(1798531200, tz=UTC)
    query = session.calls[0]["data"]["q"]
    assert query.startswith('SELECT "latitude", "longitude" FROM "device_tracker.car"')
    assert "time >= '2026-12-01T00:00:00Z'" in query
    assert "time < '2026-12-31T00:00:00Z'" in query
    assert "ORDER BY time ASC" in query


def test_influxql_quoting() -> None:
    assert quote_identifier('weird"name\\') == '"weird\\"name\\\\"'
    assert quote_literal("O'Brien\\") == "'O\\'Brien\\\\'"
