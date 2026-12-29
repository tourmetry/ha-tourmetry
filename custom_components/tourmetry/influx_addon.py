"""Detect the Home Assistant InfluxDB add-on via the Supervisor."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from .const import DEFAULT_DATABASE

INFLUXDB_ADDON_PORT = 8086
KNOWN_INFLUXDB_SLUGS = frozenset({"a0d7b954-influxdb"})

_LOGGER = logging.getLogger(__name__)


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
    if "influxdb" not in compact:
        return False
    return "influxdbv2" not in compact and "influxdb2" not in compact


def _collect_addons(
    hass: Any,
) -> tuple[Any, dict[str, dict[str, str]]] | None:
    """Collect installed add-on metadata from hassio's caches."""
    try:
        from homeassistant.components import hassio
    except ImportError:
        return None

    metadata: dict[str, dict[str, str]] = {}

    try:
        addons_info = hassio.get_addons_info(hass)
    except hassio.HassioNotReadyError:
        addons_info = {}
    for slug, info in (addons_info or {}).items():
        if not isinstance(info, dict):
            continue
        metadata[str(slug)] = {
            "name": str(info.get("name") or ""),
            "hostname": str(info.get("hostname") or "").strip(),
        }

    # The add-on list can be available before the detailed info cache is filled.
    try:
        addons_list = hassio.get_addons_list(hass)
    except hassio.HassioNotReadyError:
        addons_list = []
    for info in addons_list or []:
        if not isinstance(info, dict) or not info.get("slug"):
            continue
        slug = str(info["slug"])
        entry = metadata.setdefault(slug, {"name": "", "hostname": ""})
        if not entry["name"]:
            entry["name"] = str(info.get("name") or "")
        if not entry["hostname"]:
            entry["hostname"] = str(info.get("hostname") or "").strip()

    return hassio, metadata


def async_suggest_influx_addon(hass: Any) -> InfluxAddonSuggestion | None:
    """Suggest an internal URL when the InfluxDB add-on is installed.

    This only reads public add-on metadata (slug, name, hostname). Credentials
    and add-on options are never accessed.
    """
    collected = _collect_addons(hass)
    if collected is None:
        return None
    hassio, metadata = collected

    candidates: list[tuple[int, str, str, str]] = []
    for slug, info in metadata.items():
        name = info["name"]
        if not _is_influxdb_v1_addon(slug, name):
            continue
        hostname = info["hostname"] or hassio.hostname_from_addon_slug(slug)
        if not hostname:
            continue
        if slug in KNOWN_INFLUXDB_SLUGS:
            priority = 0
        elif name.strip().lower() == "influxdb":
            priority = 1
        else:
            priority = 2
        candidates.append((priority, slug, hostname, name or "InfluxDB"))

    if not candidates:
        _LOGGER.debug(
            "InfluxDB add-on detection found no matching add-on among: %s",
            {slug: info["name"] for slug, info in metadata.items()},
        )
        return None

    candidates.sort(key=lambda item: (item[0], item[1]))
    _, slug, hostname, name = candidates[0]
    _LOGGER.debug(
        "InfluxDB add-on detection selected add-on %s (%s) at %s",
        slug,
        name,
        hostname,
    )
    return InfluxAddonSuggestion(
        url=f"http://{hostname}:{INFLUXDB_ADDON_PORT}",
        database=DEFAULT_DATABASE,
        addon_name=name,
    )
