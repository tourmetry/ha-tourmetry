"""Check that Home Assistant loads the TourMetry flow translations."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.translation import async_get_translations

from custom_components.tourmetry.const import DOMAIN

EXPECTED_SUBENTRY_KEYS = (
    "component.tourmetry.config_subentries.vehicle.step.user.data.name",
    "component.tourmetry.config_subentries.vehicle.step.user.data.vehicle_type",
    "component.tourmetry.config_subentries.vehicle.step.entities.data.tracker_entity_id",
    "component.tourmetry.config_subentries.vehicle.step.entities.data.odometer_entity_id",
    "component.tourmetry.config_subentries.vehicle.step.entities.data_description.tracker_entity_id",
)

EXPECTED_OPTIONS_KEYS = (
    "component.tourmetry.options.step.init.menu_options.map",
    "component.tourmetry.options.step.init.menu_options.matching",
    "component.tourmetry.options.step.matching.data.matching_enabled",
    "component.tourmetry.options.step.matching.data.matching_url",
    "component.tourmetry.options.step.matching.data.matching_username",
    "component.tourmetry.options.step.matching.data.matching_password",
    "component.tourmetry.options.step.matching.data.matching_verify_ssl",
    "component.tourmetry.options.step.matching.data.matching_trigger",
    "component.tourmetry.options.error.invalid_matching_url",
)


async def test_german_flow_translations_are_loaded(
    hass: HomeAssistant,
) -> None:
    config_translations = await async_get_translations(
        hass, "de", "config", integrations={DOMAIN}
    )
    subentry_translations = await async_get_translations(
        hass, "de", "config_subentries", integrations={DOMAIN}
    )

    assert config_translations.get(
        "component.tourmetry.config.abort.reconfigure_successful"
    )
    for key in EXPECTED_SUBENTRY_KEYS:
        assert subentry_translations.get(key), f"Missing translation: {key}"
    assert (
        subentry_translations[
            "component.tourmetry.config_subentries.vehicle.step.entities.data.tracker_entity_id"
        ]
        == "Standort-Tracker"
    )
    assert subentry_translations[
        "component.tourmetry.config_subentries.vehicle.step.entities.data_description.tracker_entity_id"
    ].startswith("Pflichtfeld")

    options_translations = await async_get_translations(
        hass, "de", "options", integrations={DOMAIN}
    )
    for key in EXPECTED_OPTIONS_KEYS:
        assert options_translations.get(key), f"Missing translation: {key}"
    assert (
        options_translations[
            "component.tourmetry.options.step.init.menu_options.matching"
        ]
        == "Map Matching"
    )
