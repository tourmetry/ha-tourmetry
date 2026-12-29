"""Detect the Home Assistant InfluxDB add-on via the Supervisor."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .const import DEFAULT_DATABASE

INFLUXDB_ADDON_PORT = 8086


@dataclass(frozen=True)
class InfluxAddonSuggestion:
    """Suggested connection values derived from an installed add-on."""

    url: str
    database: str
    addon_name: str


def _is_influxdb_v1_addon(slug: str, name: str) -> bool:
    """Return True for InfluxDB 1.x add-ons, ignoring v2 add-ons."""
    compact = "".join(
        character for character in f"{slug} {name}".lower() if character.isalnum()
    )
    return "influxdb" in compact and "influxdbv2" not in compact


def async_suggest_influx_addon(hass: Any) -> InfluxAddonSuggestion | None:
    """Suggest an internal URL when the InfluxDB add-on is installed.

    This only reads the public add-on metadata (slug, name, hostname). Credentials
    and add-on options are never accessed.
    """
    config = getattr(hass, "config", None)
    components = getattr(config, "components", None) or set()
    if "hassio" not in components:
        return None

    try:
        from homeassistant.components import hassio
    except ImportError:
        return None

    try:
        addons = hassio.get_addons_info(hass)
    except hassio.HassioNotReadyError:
        return None

    candidates: list[tuple[str, str, str]] = []
    for slug, info in (addons or {}).items():
        if not isinstance(info, dict):
            continue
        name = str(info.get("name") or "")
        if not _is_influxdb_v1_addon(slug, name):
            continue
        hostname = str(info.get("hostname") or "").strip()
        if not hostname:
            hostname = hassio.hostname_from_addon_slug(slug)
        if not hostname:
            continue
        candidates.append((slug, hostname, name or "InfluxDB"))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0])
    _, hostname, name = candidates[0]
    return InfluxAddonSuggestion(
        url=f"http://{hostname}:{INFLUXDB_ADDON_PORT}",
        database=DEFAULT_DATABASE,
        addon_name=name,
    )
