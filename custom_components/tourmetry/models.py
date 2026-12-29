"""Data models for TourMetry."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from .const import (
    CONF_DATABASE,
    CONF_PASSWORD,
    CONF_URL,
    CONF_USERNAME,
    CONF_VERIFY_SSL,
    DEFAULT_DATABASE,
    DEFAULT_VERIFY_SSL,
)


class InvalidInfluxUrl(ValueError):
    """Raised when the InfluxDB URL is invalid."""


def normalize_influx_url(raw_url: str) -> str:
    """Validate and normalize an InfluxDB base URL."""
    url = raw_url.strip()
    if not url:
        raise InvalidInfluxUrl("The URL must not be empty")

    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise InvalidInfluxUrl("The URL must start with http:// or https://")

    if parts.username is not None or parts.password is not None:
        raise InvalidInfluxUrl("Credentials must not be part of the URL")
    if parts.query or parts.fragment:
        raise InvalidInfluxUrl("The URL must not contain a query or fragment")

    try:
        _ = parts.port
    except ValueError as err:
        raise InvalidInfluxUrl("The URL contains an invalid port") from err

    path = parts.path.rstrip("/")
    return urlunsplit((parts.scheme, parts.netloc, path, "", ""))


@dataclass(frozen=True)
class InfluxConfig:
    """Connection settings for an InfluxDB 1.x instance."""

    url: str
    database: str
    username: str = ""
    password: str = ""
    verify_ssl: bool = True

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> InfluxConfig:
        """Create a config from a config entry data mapping."""
        database = str(data.get(CONF_DATABASE) or "").strip() or DEFAULT_DATABASE
        return cls(
            url=normalize_influx_url(str(data.get(CONF_URL) or "")),
            database=database,
            username=str(data.get(CONF_USERNAME) or ""),
            password=str(data.get(CONF_PASSWORD) or ""),
            verify_ssl=bool(data.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)),
        )

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable mapping for config entry storage."""
        return {
            CONF_URL: self.url,
            CONF_DATABASE: self.database,
            CONF_USERNAME: self.username,
            CONF_PASSWORD: self.password,
            CONF_VERIFY_SSL: self.verify_ssl,
        }


@dataclass(frozen=True)
class EntityBinding:
    """Mapping of a Home Assistant entity to an InfluxDB measurement."""

    role: str
    entity_id: str
    domain: str
    object_id: str
    measurement: str
    fields: tuple[str, ...]
    unit: str | None = None

    @classmethod
    def create(
        cls,
        *,
        role: str,
        entity_id: str,
        measurement: str,
        fields: tuple[str, ...],
        unit: str | None = None,
    ) -> EntityBinding:
        """Create a binding from an entity ID and discovered schema."""
        if "." not in entity_id:
            raise ValueError(f"Invalid entity ID: {entity_id}")
        domain, object_id = entity_id.split(".", 1)
        return cls(
            role=role,
            entity_id=entity_id,
            domain=domain,
            object_id=object_id,
            measurement=measurement,
            fields=fields,
            unit=unit,
        )

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable mapping for config entry storage."""
        return {
            "role": self.role,
            "entity_id": self.entity_id,
            "domain": self.domain,
            "object_id": self.object_id,
            "measurement": self.measurement,
            "fields": list(self.fields),
            "unit": self.unit,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> EntityBinding:
        """Create a binding from stored config entry data."""
        return cls(
            role=str(data["role"]),
            entity_id=str(data["entity_id"]),
            domain=str(data["domain"]),
            object_id=str(data["object_id"]),
            measurement=str(data["measurement"]),
            fields=tuple(str(field) for field in data["fields"]),
            unit=str(data["unit"]) if data.get("unit") is not None else None,
        )


@dataclass(frozen=True)
class PreviewPoint:
    """A single sample returned by the InfluxDB preview query."""

    timestamp: datetime
    values: dict[str, Any]


@dataclass(frozen=True)
class RolePreview:
    """Recent InfluxDB samples for one entity binding."""

    binding: EntityBinding
    points: tuple[PreviewPoint, ...]
