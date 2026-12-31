"""The TourMetry integration."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from homeassistant.components import panel_custom
from homeassistant.components.frontend import async_remove_panel
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    BRAND_NAME,
    DATA_PANEL_REGISTERED,
    DATA_STATIC_REGISTERED,
    DATA_VIEW_REGISTERED,
    DOMAIN,
    PANEL_ELEMENT,
    PANEL_ICON,
    PANEL_MODULE_FILENAME,
    PANEL_STATIC_URL,
    PANEL_URL_PATH,
    PLATFORMS,
    REPOSITORY_URL,
    VERSION,
)
from .influx import InfluxDB1Client
from .manager import TourmetryManager
from .models import InfluxConfig, InvalidInfluxUrl
from .views import (
    TourmetryJourneyDetailView,
    TourmetryJourneyMatchView,
    TourmetryJourneyMergeView,
    TourmetryJourneySplitView,
    TourmetryJourneysView,
    TourmetryLegSplitView,
    TourmetrySettingsView,
    TourmetrySyncView,
    TourmetryVehiclePreviewView,
    TourmetryVehiclesView,
)

_LOGGER = logging.getLogger(__name__)

PANEL_DIR = Path(__file__).parent / "frontend" / "dist"


@dataclass
class TourmetryRuntimeData:
    """Runtime data for a TourMetry config entry."""

    client: InfluxDB1Client
    manager: TourmetryManager


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up TourMetry from a config entry."""
    try:
        config = InfluxConfig.from_mapping(entry.data)
    except InvalidInfluxUrl as err:
        raise ConfigEntryError(
            "TourMetry has no InfluxDB configuration. Remove the integration "
            "entry and add TourMetry again."
        ) from err

    client = InfluxDB1Client(
        config,
        async_get_clientsession(hass, verify_ssl=config.verify_ssl),
    )
    manager = TourmetryManager(hass, entry.entry_id, client)
    await manager.async_load()
    entry.runtime_data = TourmetryRuntimeData(client=client, manager=manager)

    runtime: dict[str, bool] = hass.data.setdefault(DOMAIN, {})

    if not runtime.get(DATA_STATIC_REGISTERED):
        if not PANEL_DIR.is_dir():
            raise RuntimeError(f"TourMetry frontend assets not found at {PANEL_DIR}")
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(
                    PANEL_STATIC_URL,
                    str(PANEL_DIR),
                    cache_headers=False,
                )
            ]
        )
        runtime[DATA_STATIC_REGISTERED] = True

    if not runtime.get(DATA_VIEW_REGISTERED):
        for view in (
            TourmetrySettingsView(),
            TourmetryVehiclesView(),
            TourmetryVehiclePreviewView(),
            TourmetryJourneysView(),
            TourmetryJourneyDetailView(),
            TourmetryJourneyMatchView(),
            TourmetrySyncView(),
            TourmetryJourneyMergeView(),
            TourmetryJourneySplitView(),
            TourmetryLegSplitView(),
        ):
            hass.http.register_view(view)
        runtime[DATA_VIEW_REGISTERED] = True

    if not runtime.get(DATA_PANEL_REGISTERED):
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_URL_PATH,
            webcomponent_name=PANEL_ELEMENT,
            sidebar_title=BRAND_NAME,
            sidebar_icon=PANEL_ICON,
            module_url=f"{PANEL_STATIC_URL}/{PANEL_MODULE_FILENAME}?v={VERSION}",
            embed_iframe=False,
            require_admin=False,
            config={"version": VERSION, "repository": REPOSITORY_URL},
        )
        runtime[DATA_PANEL_REGISTERED] = True
        _LOGGER.debug("TourMetry panel registered at /%s", PANEL_URL_PATH)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a TourMetry config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unload_ok:
        return False

    runtime: dict[str, bool] | None = hass.data.get(DOMAIN)
    if runtime and runtime.get(DATA_PANEL_REGISTERED):
        async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
        runtime[DATA_PANEL_REGISTERED] = False

    return True
