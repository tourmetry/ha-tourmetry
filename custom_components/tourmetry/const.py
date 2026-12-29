"""Constants for the TourMetry integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "tourmetry"
BRAND_NAME: Final = "TourMetry"
VERSION: Final = "0.0.2"

REPOSITORY_URL: Final = "https://github.com/tourmetry/ha-tourmetry"

PANEL_URL_PATH: Final = "tourmetry"
PANEL_ELEMENT: Final = "tourmetry-panel"
PANEL_STATIC_URL: Final = "/tourmetry_static"
PANEL_MODULE_FILENAME: Final = "tourmetry-panel.js"
PANEL_ICON: Final = "mdi:map-marker-path"

DATA_STATIC_REGISTERED: Final = "static_registered"
DATA_PANEL_REGISTERED: Final = "panel_registered"

PLATFORMS: Final[tuple[str, ...]] = ()
