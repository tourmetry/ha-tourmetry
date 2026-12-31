"""Tests for map settings and the public settings view."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

from custom_components.tourmetry.const import (
    CONF_MAP_CUSTOM_ATTRIBUTION,
    CONF_MAP_CUSTOM_STYLE_URL,
    CONF_MAP_STYLE,
    DEFAULT_CUSTOM_MAP_ATTRIBUTION,
    DEFAULT_MAP_ATTRIBUTION,
    DEFAULT_MAP_STYLE,
    DOMAIN,
    MAP_STYLE_CUSTOM,
    MAP_STYLE_OPENFREEMAP_DARK,
    MAP_STYLE_PRESETS,
)
from custom_components.tourmetry.map_settings import (
    is_valid_style_url,
    resolve_map_settings,
)
from custom_components.tourmetry.views import TourmetrySettingsView


def test_resolve_map_settings_defaults_to_openfreemap_liberty() -> None:
    result = resolve_map_settings({})

    assert result == {
        "style": DEFAULT_MAP_STYLE,
        "style_url": MAP_STYLE_PRESETS[DEFAULT_MAP_STYLE],
        "attribution": DEFAULT_MAP_ATTRIBUTION,
        "provider": "openfreemap",
        "preset": True,
    }


def test_resolve_map_settings_presets_and_custom() -> None:
    dark = resolve_map_settings({CONF_MAP_STYLE: MAP_STYLE_OPENFREEMAP_DARK})
    assert dark["style_url"] == "https://tiles.openfreemap.org/styles/dark"
    assert dark["preset"] is True

    custom = resolve_map_settings(
        {
            CONF_MAP_STYLE: MAP_STYLE_CUSTOM,
            CONF_MAP_CUSTOM_STYLE_URL: "https://maps.example.test/style.json",
            CONF_MAP_CUSTOM_ATTRIBUTION: "© Example Maps",
        }
    )
    assert custom == {
        "style": MAP_STYLE_CUSTOM,
        "style_url": "https://maps.example.test/style.json",
        "attribution": "© Example Maps",
        "provider": "custom",
        "preset": False,
    }

    fallback_attribution = resolve_map_settings(
        {
            CONF_MAP_STYLE: MAP_STYLE_CUSTOM,
            CONF_MAP_CUSTOM_STYLE_URL: "https://maps.example.test/style.json",
        }
    )
    assert fallback_attribution["attribution"] == DEFAULT_CUSTOM_MAP_ATTRIBUTION


def test_resolve_map_settings_falls_back_for_invalid_custom_or_unknown() -> None:
    invalid_custom = resolve_map_settings(
        {
            CONF_MAP_STYLE: MAP_STYLE_CUSTOM,
            CONF_MAP_CUSTOM_STYLE_URL: "ftp://invalid",
        }
    )
    assert invalid_custom["style"] == DEFAULT_MAP_STYLE
    assert invalid_custom["preset"] is True

    unknown = resolve_map_settings({CONF_MAP_STYLE: "unknown-style"})
    assert unknown["style"] == DEFAULT_MAP_STYLE
    assert unknown["style_url"] == MAP_STYLE_PRESETS[DEFAULT_MAP_STYLE]


def test_is_valid_style_url() -> None:
    assert is_valid_style_url("https://maps.example.test/style.json")
    assert is_valid_style_url("http://192.168.1.10/style.json")
    assert not is_valid_style_url("")
    assert not is_valid_style_url("ftp://maps.example.test/style.json")
    assert not is_valid_style_url("https://maps.example.test/style json")
    assert not is_valid_style_url("maps.example.test/style.json")


def test_settings_view_returns_resolved_map_settings_without_secrets() -> None:
    entry = SimpleNamespace(
        options={
            CONF_MAP_STYLE: MAP_STYLE_OPENFREEMAP_DARK,
            "password": "secret-should-not-leak",
        }
    )
    hass = SimpleNamespace(
        config_entries=SimpleNamespace(
            async_entries=lambda domain: [entry] if domain == DOMAIN else []
        )
    )
    request = SimpleNamespace(app={"hass": hass})

    result = asyncio.run(
        TourmetrySettingsView().get(request)  # type: ignore[arg-type]
    )

    assert result == {
        "map": {
            "style": MAP_STYLE_OPENFREEMAP_DARK,
            "style_url": "https://tiles.openfreemap.org/styles/dark",
            "attribution": DEFAULT_MAP_ATTRIBUTION,
            "provider": "openfreemap",
            "preset": True,
        },
        "matching": {
            "enabled": False,
            "configured": False,
            "provider": "valhalla",
            "trigger": "manual",
        },
    }
    assert "secret" not in str(result).lower()


def test_settings_view_without_entry_returns_defaults() -> None:
    hass = SimpleNamespace(
        config_entries=SimpleNamespace(async_entries=lambda domain: [])
    )
    request = SimpleNamespace(app={"hass": hass})

    result = asyncio.run(
        TourmetrySettingsView().get(request)  # type: ignore[arg-type]
    )

    assert result["map"]["style_url"] == MAP_STYLE_PRESETS[DEFAULT_MAP_STYLE]
    assert isinstance(result, dict)
