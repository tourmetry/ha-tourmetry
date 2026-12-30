"""Map style settings for TourMetry."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlparse

from .const import (
    CONF_MAP_CUSTOM_ATTRIBUTION,
    CONF_MAP_CUSTOM_STYLE_URL,
    CONF_MAP_STYLE,
    DEFAULT_CUSTOM_MAP_ATTRIBUTION,
    DEFAULT_MAP_ATTRIBUTION,
    DEFAULT_MAP_STYLE,
    MAP_STYLE_CUSTOM,
    MAP_STYLE_PRESETS,
)


def is_valid_style_url(value: str) -> bool:
    """Return whether a custom MapLibre style URL is valid enough to use."""
    if not value or any(char.isspace() for char in value):
        return False
    parsed = urlparse(value)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def resolve_map_settings(options: Mapping[str, Any]) -> dict[str, Any]:
    """Resolve stored options into public map settings for the frontend."""
    style = str(options.get(CONF_MAP_STYLE) or DEFAULT_MAP_STYLE).strip()
    if style == MAP_STYLE_CUSTOM:
        url = str(options.get(CONF_MAP_CUSTOM_STYLE_URL) or "").strip()
        if is_valid_style_url(url):
            attribution = (
                str(options.get(CONF_MAP_CUSTOM_ATTRIBUTION) or "").strip()
                or DEFAULT_CUSTOM_MAP_ATTRIBUTION
            )
            return {
                "style": MAP_STYLE_CUSTOM,
                "style_url": url,
                "attribution": attribution,
                "provider": "custom",
                "preset": False,
            }
        style = DEFAULT_MAP_STYLE

    if style not in MAP_STYLE_PRESETS:
        style = DEFAULT_MAP_STYLE
    return {
        "style": style,
        "style_url": MAP_STYLE_PRESETS[style],
        "attribution": DEFAULT_MAP_ATTRIBUTION,
        "provider": "openfreemap",
        "preset": True,
    }
