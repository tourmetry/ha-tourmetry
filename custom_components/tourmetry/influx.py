"""Async InfluxDB 1.x client and schema discovery for TourMetry."""

from __future__ import annotations

import asyncio
import base64
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import aiohttp

from .const import (
    INFLUX_REQUEST_TIMEOUT,
    NUMERIC_FIELD,
    PREVIEW_DAYS,
    PREVIEW_LIMIT,
    ROLE_TRACKER,
    TRACKER_FIELDS,
)
from .models import (
    EntityBinding,
    InfluxConfig,
    PreviewPoint,
    RolePreview,
)

_NUMERIC_FIELD_TYPES = frozenset({"float", "integer", "unsigned"})


class InfluxError(Exception):
    """Base error for InfluxDB operations."""


class InfluxConnectionError(InfluxError):
    """Raised when InfluxDB cannot be reached."""


class InfluxAuthError(InfluxError):
    """Raised when InfluxDB rejects the credentials."""


class InfluxDatabaseError(InfluxError):
    """Raised when the configured database does not exist."""


class InfluxQueryError(InfluxError):
    """Raised when an InfluxQL query fails."""


class InfluxMappingError(InfluxError):
    """Raised when no suitable InfluxDB mapping exists for an entity."""


@dataclass(frozen=True)
class InfluxSeries:
    """A parsed InfluxDB series."""

    name: str
    tags: dict[str, str]
    columns: tuple[str, ...]
    values: tuple[tuple[Any, ...], ...]


def quote_identifier(value: str) -> str:
    """Quote an InfluxQL identifier (measurement, field, tag key)."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def quote_literal(value: str) -> str:
    """Quote an InfluxQL string literal."""
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


class InfluxDB1Client:
    """Small read-only InfluxDB 1.x HTTP client."""

    def __init__(
        self,
        config: InfluxConfig,
        session: aiohttp.ClientSession,
        *,
        timeout: float = INFLUX_REQUEST_TIMEOUT,
    ) -> None:
        self.config = config
        self._session = session
        self._timeout = timeout
        self._field_cache: dict[str, dict[str, str]] = {}

    @property
    def query_url(self) -> str:
        """Return the InfluxQL query endpoint."""
        return f"{self.config.url}/query"

    def _headers(self) -> dict[str, str]:
        if not self.config.username:
            return {}
        credentials = f"{self.config.username}:{self.config.password}".encode()
        token = base64.b64encode(credentials).decode("ascii")
        return {"Authorization": f"Basic {token}"}

    async def async_query(
        self, query: str, *, database: str | None = None
    ) -> list[InfluxSeries]:
        """Execute an InfluxQL query and return parsed series."""
        params: dict[str, str] = {"epoch": "ms"}
        selected_database = self.config.database if database is None else database
        if selected_database:
            params["db"] = selected_database

        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.post(
                    self.query_url,
                    params=params,
                    data={"q": query},
                    headers=self._headers(),
                ) as response:
                    status = response.status
                    text = await response.text()
        except TimeoutError as err:
            raise InfluxConnectionError("Timed out connecting to InfluxDB") from err
        except aiohttp.ClientError as err:
            raise InfluxConnectionError("Unable to connect to InfluxDB") from err

        if status in (401, 403):
            raise InfluxAuthError("InfluxDB rejected the credentials")
        if status >= 400:
            detail = self._extract_error(text) or f"HTTP {status}"
            raise InfluxQueryError(f"InfluxDB query failed: {detail}")

        try:
            payload = json.loads(text)
        except ValueError as err:
            raise InfluxQueryError("InfluxDB returned invalid JSON") from err

        return self._parse_payload(payload)

    @staticmethod
    def _extract_error(text: str) -> str | None:
        try:
            payload = json.loads(text)
        except ValueError:
            return None
        if isinstance(payload, dict):
            error = payload.get("error")
            if isinstance(error, str):
                return error
        return None

    @staticmethod
    def _parse_payload(payload: Any) -> list[InfluxSeries]:
        if not isinstance(payload, dict):
            raise InfluxQueryError("InfluxDB returned an unexpected response")

        if error := payload.get("error"):
            raise InfluxQueryError(f"InfluxDB error: {error}")

        results = payload.get("results")
        if not isinstance(results, list):
            raise InfluxQueryError("InfluxDB response contains no results")

        parsed: list[InfluxSeries] = []
        for result in results:
            if not isinstance(result, dict):
                continue
            if error := result.get("error"):
                raise InfluxQueryError(f"InfluxDB error: {error}")

            for series in result.get("series") or []:
                if not isinstance(series, dict):
                    continue
                columns = tuple(str(column) for column in series.get("columns") or [])
                values: list[tuple[Any, ...]] = []
                for raw_row in series.get("values") or []:
                    row: list[Any] = []
                    for column, value in zip(columns, raw_row, strict=False):
                        if column == "time" and isinstance(value, (int, float)):
                            row.append(datetime.fromtimestamp(value / 1000, tz=UTC))
                        else:
                            row.append(value)
                    values.append(tuple(row))

                tags = {
                    str(key): str(value)
                    for key, value in (series.get("tags") or {}).items()
                }
                parsed.append(
                    InfluxSeries(
                        name=str(series.get("name") or ""),
                        tags=tags,
                        columns=columns,
                        values=tuple(values),
                    )
                )
        return parsed

    async def async_validate_connection(self) -> None:
        """Verify that InfluxDB is reachable, credentials work and DB exists."""
        series = await self.async_query("SHOW DATABASES", database="")
        databases = [
            str(row[0])
            for item in series
            for row in item.values
            if row and row[0] is not None
        ]
        if self.config.database not in databases:
            raise InfluxDatabaseError(
                f"Database {self.config.database!r} does not exist"
            )

    async def async_find_measurements(self, object_id: str) -> list[str]:
        """Return measurements that contain the entity_id tag for an entity."""
        query = (
            'SHOW TAG VALUES FROM /.*/ WITH KEY = "entity_id" '
            f'WHERE "entity_id" = {quote_literal(object_id)}'
        )
        series = await self.async_query(query)
        return sorted({item.name for item in series if item.name})

    async def async_get_field_keys(self, measurement: str) -> dict[str, str]:
        """Return {field: type} for an InfluxDB measurement (cached)."""
        if measurement in self._field_cache:
            return self._field_cache[measurement]

        series = await self.async_query(
            f"SHOW FIELD KEYS FROM {quote_identifier(measurement)}"
        )
        fields: dict[str, str] = {}
        for item in series:
            for row in item.values:
                if len(row) >= 2 and row[0] is not None:
                    fields[str(row[0])] = str(row[1])
        self._field_cache[measurement] = fields
        return fields

    async def async_discover_binding(
        self,
        *,
        role: str,
        entity_id: str,
        unit_hint: str | None = None,
    ) -> EntityBinding:
        """Discover the InfluxDB measurement and fields for an entity."""
        if "." not in entity_id:
            raise InfluxMappingError(f"Invalid entity ID: {entity_id}")
        domain, object_id = entity_id.split(".", 1)

        measurements = await self.async_find_measurements(object_id)
        if not measurements:
            raise InfluxMappingError(f"No InfluxDB measurement found for {entity_id}")

        candidates: list[tuple[int, str, tuple[str, ...]]] = []
        for measurement in measurements:
            fields = await self.async_get_field_keys(measurement)

            if role == ROLE_TRACKER:
                if not all(
                    field in fields and fields[field] in _NUMERIC_FIELD_TYPES
                    for field in TRACKER_FIELDS
                ):
                    continue
                selected_fields = TRACKER_FIELDS
            else:
                if (
                    NUMERIC_FIELD not in fields
                    or fields[NUMERIC_FIELD] not in _NUMERIC_FIELD_TYPES
                ):
                    continue
                selected_fields = (NUMERIC_FIELD,)

            score = 0
            if unit_hint and measurement == unit_hint:
                score += 20
            if measurement == entity_id:
                score += 10
            candidates.append((score, measurement, selected_fields))

        if not candidates:
            raise InfluxMappingError(
                f"No compatible InfluxDB fields found for {entity_id}"
            )

        candidates.sort(key=lambda item: (-item[0], item[1]))
        _, measurement, fields = candidates[0]
        return EntityBinding.create(
            role=role,
            entity_id=entity_id,
            measurement=measurement,
            fields=fields,
            unit=unit_hint,
        )

    @staticmethod
    def _points_from_series(
        series: list[InfluxSeries], fields: tuple[str, ...]
    ) -> list[PreviewPoint]:
        points: list[PreviewPoint] = []
        for item in series:
            for row in item.values:
                data = dict(zip(item.columns, row, strict=False))
                timestamp = data.pop("time", None)
                if not isinstance(timestamp, datetime):
                    continue
                points.append(
                    PreviewPoint(
                        timestamp=timestamp,
                        values={field: data.get(field) for field in fields},
                    )
                )
        return points

    async def async_preview_binding(
        self,
        binding: EntityBinding,
        *,
        days: int = PREVIEW_DAYS,
        limit: int = PREVIEW_LIMIT,
    ) -> RolePreview:
        """Return the most recent InfluxDB samples for a binding."""
        selected_fields = ", ".join(quote_identifier(field) for field in binding.fields)
        query = (
            f"SELECT {selected_fields} "
            f"FROM {quote_identifier(binding.measurement)} "
            f'WHERE "entity_id" = {quote_literal(binding.object_id)} '
            f"AND time >= now() - {int(days)}d "
            f"ORDER BY time DESC LIMIT {int(limit)}"
        )
        series = await self.async_query(query)

        points = self._points_from_series(series, binding.fields)
        points.sort(key=lambda point: point.timestamp, reverse=True)
        return RolePreview(binding=binding, points=tuple(points))

    async def async_fetch_binding(
        self,
        binding: EntityBinding,
        start: datetime,
        end: datetime,
    ) -> list[PreviewPoint]:
        """Fetch all samples for a binding in a time range, ascending."""
        selected_fields = ", ".join(quote_identifier(field) for field in binding.fields)
        start_literal = quote_literal(
            start.astimezone(UTC).isoformat().replace("+00:00", "Z")
        )
        end_literal = quote_literal(
            end.astimezone(UTC).isoformat().replace("+00:00", "Z")
        )
        query = (
            f"SELECT {selected_fields} "
            f"FROM {quote_identifier(binding.measurement)} "
            f'WHERE "entity_id" = {quote_literal(binding.object_id)} '
            f"AND time >= {start_literal} AND time < {end_literal} "
            "ORDER BY time ASC"
        )
        series = await self.async_query(query)
        points = self._points_from_series(series, binding.fields)
        points.sort(key=lambda point: point.timestamp)
        return points
