"""Config flow for TourMetry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    SOURCE_USER,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    FlowType,
    OptionsFlow,
    SubentryFlowContext,
    SubentryFlowResult,
)
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    BRAND_NAME,
    CONF_BATTERY_LEVEL_ENTITY_ID,
    CONF_DATABASE,
    CONF_ENTITY_BINDINGS,
    CONF_FUEL_LEVEL_ENTITY_ID,
    CONF_MAP_CUSTOM_ATTRIBUTION,
    CONF_MAP_CUSTOM_STYLE_URL,
    CONF_MAP_STYLE,
    CONF_MATCHING_ENABLED,
    CONF_MATCHING_PASSWORD,
    CONF_MATCHING_PROVIDER,
    CONF_MATCHING_TRIGGER,
    CONF_MATCHING_URL,
    CONF_MATCHING_USERNAME,
    CONF_MATCHING_VERIFY_SSL,
    CONF_NAME,
    CONF_ODOMETER_ENTITY_ID,
    CONF_PASSWORD,
    CONF_TANK_CAPACITY_L,
    CONF_TRACKER_ENTITY_ID,
    CONF_URL,
    CONF_USABLE_BATTERY_KWH,
    CONF_USERNAME,
    CONF_VEHICLE_TYPE,
    CONF_VERIFY_SSL,
    DEFAULT_DATABASE,
    DEFAULT_MAP_STYLE,
    DEFAULT_MATCHING_PROVIDER,
    DEFAULT_MATCHING_TRIGGER,
    DEFAULT_MATCHING_VERIFY_SSL,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
    MAP_STYLE_CUSTOM,
    MAP_STYLE_KEYS,
    MATCHING_PROVIDERS,
    MATCHING_TRIGGERS,
    ROLE_ENTITY_KEYS,
    ROLE_TRACKER,
    SUBENTRY_TYPE_VEHICLE,
    VEHICLE_TYPE_EV,
    VEHICLE_TYPE_ICE,
    VEHICLE_TYPE_PHEV,
    VEHICLE_TYPES,
)
from .influx import (
    InfluxAuthError,
    InfluxConnectionError,
    InfluxDatabaseError,
    InfluxDB1Client,
    InfluxError,
)
from .influx_addon import async_suggest_influx_addon
from .map_matching import InvalidMatchingUrl, normalize_matching_url
from .map_settings import is_valid_style_url
from .models import EntityBinding, InfluxConfig, InvalidInfluxUrl, RolePreview
from .vehicle_setup import (
    VehicleSetupError,
    async_preview_vehicle,
    format_preview_summary,
)

_ALLOWED_ROLE_KEYS: dict[str, frozenset[str]] = {
    VEHICLE_TYPE_EV: frozenset(
        {
            CONF_TRACKER_ENTITY_ID,
            CONF_ODOMETER_ENTITY_ID,
            CONF_BATTERY_LEVEL_ENTITY_ID,
        }
    ),
    VEHICLE_TYPE_ICE: frozenset(
        {
            CONF_TRACKER_ENTITY_ID,
            CONF_ODOMETER_ENTITY_ID,
            CONF_FUEL_LEVEL_ENTITY_ID,
        }
    ),
    VEHICLE_TYPE_PHEV: frozenset(
        {
            CONF_TRACKER_ENTITY_ID,
            CONF_ODOMETER_ENTITY_ID,
            CONF_BATTERY_LEVEL_ENTITY_ID,
            CONF_FUEL_LEVEL_ENTITY_ID,
        }
    ),
}

_ALLOWED_CAPACITY_KEYS: dict[str, frozenset[str]] = {
    VEHICLE_TYPE_EV: frozenset({CONF_USABLE_BATTERY_KWH}),
    VEHICLE_TYPE_ICE: frozenset({CONF_TANK_CAPACITY_L}),
    VEHICLE_TYPE_PHEV: frozenset({CONF_USABLE_BATTERY_KWH, CONF_TANK_CAPACITY_L}),
}


def _influx_schema() -> vol.Schema:
    """Return the schema for the InfluxDB connection step."""
    return vol.Schema(
        {
            vol.Required(CONF_URL): selector.TextSelector(),
            vol.Required(
                CONF_DATABASE, default=DEFAULT_DATABASE
            ): selector.TextSelector(),
            vol.Optional(CONF_USERNAME): selector.TextSelector(),
            vol.Optional(CONF_PASSWORD): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            ),
            vol.Optional(
                CONF_VERIFY_SSL, default=DEFAULT_VERIFY_SSL
            ): selector.BooleanSelector(),
        }
    )


def _capacity_selector(minimum: float, maximum: float) -> vol.All:
    """Return a numeric selector for a vehicle capacity."""
    return vol.All(
        selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=minimum,
                max=maximum,
                step=0.1,
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
        vol.Coerce(float),
    )


def _sensor_selector() -> selector.EntitySelector:
    return selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))


def _vehicle_type_schema() -> vol.Schema:
    """Return the first vehicle step: name and vehicle type."""
    return vol.Schema(
        {
            vol.Required(CONF_NAME): selector.TextSelector(),
            vol.Required(
                CONF_VEHICLE_TYPE, default=VEHICLE_TYPE_EV
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(VEHICLE_TYPES),
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    translation_key="vehicle_type",
                )
            ),
        }
    )


def _vehicle_entities_schema(vehicle_type: str) -> vol.Schema:
    """Return the vehicle entity step with only type-appropriate fields."""
    fields: dict[Any, Any] = {
        vol.Required(CONF_TRACKER_ENTITY_ID): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="device_tracker")
        ),
        vol.Optional(CONF_ODOMETER_ENTITY_ID): _sensor_selector(),
    }

    if vehicle_type in (VEHICLE_TYPE_EV, VEHICLE_TYPE_PHEV):
        fields[vol.Optional(CONF_BATTERY_LEVEL_ENTITY_ID)] = _sensor_selector()
        fields[vol.Optional(CONF_USABLE_BATTERY_KWH)] = _capacity_selector(0.1, 1000)

    if vehicle_type in (VEHICLE_TYPE_ICE, VEHICLE_TYPE_PHEV):
        fields[vol.Optional(CONF_FUEL_LEVEL_ENTITY_ID)] = _sensor_selector()
        fields[vol.Optional(CONF_TANK_CAPACITY_L)] = _capacity_selector(1, 2000)

    return vol.Schema(fields)


def _clean_vehicle_input(
    user_input: dict[str, Any], vehicle_type: str
) -> dict[str, Any]:
    """Normalize visible vehicle input before validating and storing it."""
    data: dict[str, Any] = {CONF_VEHICLE_TYPE: vehicle_type}
    allowed_keys = (
        _ALLOWED_ROLE_KEYS[vehicle_type] | _ALLOWED_CAPACITY_KEYS[vehicle_type]
    )

    for conf_key in ROLE_ENTITY_KEYS.values():
        if conf_key not in allowed_keys:
            continue
        entity_id = str(user_input.get(conf_key) or "").strip()
        if entity_id:
            data[conf_key] = entity_id

    for conf_key in (
        CONF_USABLE_BATTERY_KWH,
        CONF_TANK_CAPACITY_L,
    ):
        if conf_key not in allowed_keys:
            continue
        raw_value = user_input.get(conf_key)
        if raw_value not in (None, ""):
            data[conf_key] = float(raw_value)

    return data


def _reconfigure_suggestions(
    entry_data: dict[str, Any], user_input: dict[str, Any] | None
) -> dict[str, Any]:
    """Return form suggestions for reconfiguring without echoing the password."""
    suggestions: dict[str, Any] = {
        CONF_URL: entry_data.get(CONF_URL, ""),
        CONF_DATABASE: entry_data.get(CONF_DATABASE, DEFAULT_DATABASE),
        CONF_USERNAME: entry_data.get(CONF_USERNAME, ""),
        CONF_VERIFY_SSL: bool(entry_data.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)),
    }
    if user_input:
        for key, value in user_input.items():
            if key != CONF_PASSWORD and value not in (None, ""):
                suggestions[key] = value
    return suggestions


def _collect_unit_hints(
    hass: Any, requested_entities: dict[str, Any]
) -> dict[str, str | None]:
    """Collect HA unit_of_measurement hints for selected sensor entities."""
    hints: dict[str, str | None] = {}
    states = getattr(hass, "states", None)
    if states is None:
        return hints

    for conf_key in ROLE_ENTITY_KEYS.values():
        if conf_key == CONF_TRACKER_ENTITY_ID:
            continue
        entity_id = requested_entities.get(conf_key)
        if not entity_id:
            continue
        state = states.get(str(entity_id))
        if state is None:
            continue
        unit = state.attributes.get("unit_of_measurement")
        hints[str(entity_id)] = str(unit) if unit else None
    return hints


@dataclass
class _PendingVehicle:
    """Vehicle data waiting for the confirmation step."""

    name: str
    data: dict[str, Any]
    bindings: dict[str, EntityBinding]
    previews: dict[str, RolePreview]

    def as_subentry_data(self) -> dict[str, Any]:
        """Return the JSON-serializable data stored in the subentry."""
        return {
            **self.data,
            CONF_ENTITY_BINDINGS: {
                role: binding.as_dict() for role, binding in self.bindings.items()
            },
        }


class TourmetryConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the TourMetry config flow."""

    VERSION = 1

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Return subentry types supported by TourMetry."""
        del config_entry
        return {SUBENTRY_TYPE_VEHICLE: VehicleSubentryFlow}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow for map settings."""
        del config_entry
        return TourmetryOptionsFlow()

    async def _async_validate_influx_config(
        self, config: InfluxConfig
    ) -> dict[str, str]:
        """Validate an InfluxDB configuration and return form errors."""
        client = InfluxDB1Client(
            config,
            async_get_clientsession(self.hass, verify_ssl=config.verify_ssl),
        )
        try:
            await client.async_validate_connection()
        except InfluxAuthError:
            return {"base": "invalid_auth"}
        except InfluxDatabaseError:
            return {CONF_DATABASE: "database_not_found"}
        except InfluxConnectionError:
            return {"base": "cannot_connect"}
        except InfluxError:
            return {"base": "unknown"}
        return {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure the InfluxDB connection."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                config = InfluxConfig.from_mapping(user_input)
            except InvalidInfluxUrl:
                errors[CONF_URL] = "invalid_url"
            else:
                errors = await self._async_validate_influx_config(config)
                if not errors:
                    return self.async_create_entry(
                        title=BRAND_NAME,
                        data=config.as_dict(),
                    )

        schema = _influx_schema()
        if user_input is not None:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        elif suggestion := async_suggest_influx_addon(self.hass):
            schema = self.add_suggested_values_to_schema(
                schema,
                {
                    CONF_URL: suggestion.url,
                    CONF_DATABASE: suggestion.database,
                },
            )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    async def async_on_create_entry(self, result: ConfigFlowResult) -> ConfigFlowResult:
        """Continue directly with adding the first vehicle."""
        entry = result.get("result")
        if entry is None:
            return result

        subentry_result = await self.hass.config_entries.subentries.async_init(
            (entry.entry_id, SUBENTRY_TYPE_VEHICLE),
            context=SubentryFlowContext(source=SOURCE_USER),
        )
        result["next_flow"] = (
            FlowType.CONFIG_SUBENTRIES_FLOW,
            subentry_result["flow_id"],
        )
        return result

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the InfluxDB connection while keeping configured vehicles."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            input_data = dict(user_input)
            if not input_data.get(CONF_PASSWORD):
                input_data[CONF_PASSWORD] = str(entry.data.get(CONF_PASSWORD) or "")
            try:
                config = InfluxConfig.from_mapping(input_data)
            except InvalidInfluxUrl:
                errors[CONF_URL] = "invalid_url"
            else:
                errors = await self._async_validate_influx_config(config)
                if not errors:
                    return self.async_update_reload_and_abort(
                        entry,
                        data=config.as_dict(),
                        reason="reconfigure_successful",
                    )

        schema = _influx_schema()
        schema = self.add_suggested_values_to_schema(
            schema, _reconfigure_suggestions(entry.data, user_input)
        )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=schema,
            errors=errors,
        )


class TourmetryOptionsFlow(OptionsFlow):
    """Configure map display and map matching options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose which TourMetry settings to edit."""
        del user_input
        return self.async_show_menu(
            step_id="init",
            menu_options=["map", "matching"],
        )

    async def async_step_map(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose a map style preset or a custom style URL."""
        errors: dict[str, str] = {}
        if user_input is not None:
            map_style = str(user_input.get(CONF_MAP_STYLE) or DEFAULT_MAP_STYLE)
            custom_url = str(user_input.get(CONF_MAP_CUSTOM_STYLE_URL) or "").strip()
            custom_attribution = str(
                user_input.get(CONF_MAP_CUSTOM_ATTRIBUTION) or ""
            ).strip()
            if map_style not in MAP_STYLE_KEYS:
                errors[CONF_MAP_STYLE] = "invalid_map_style"
            if map_style == MAP_STYLE_CUSTOM and not is_valid_style_url(custom_url):
                errors[CONF_MAP_CUSTOM_STYLE_URL] = "invalid_custom_url"

            if not errors:
                options = dict(self.config_entry.options)
                options.update(
                    {
                        CONF_MAP_STYLE: map_style,
                        CONF_MAP_CUSTOM_STYLE_URL: custom_url,
                        CONF_MAP_CUSTOM_ATTRIBUTION: custom_attribution,
                    }
                )
                return self.async_create_entry(title="", data=options)

        source = user_input or self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_MAP_STYLE,
                    default=source.get(CONF_MAP_STYLE, DEFAULT_MAP_STYLE),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=list(MAP_STYLE_KEYS),
                        mode=selector.SelectSelectorMode.DROPDOWN,
                        translation_key="map_style",
                    )
                ),
                vol.Optional(
                    CONF_MAP_CUSTOM_STYLE_URL,
                    default=source.get(CONF_MAP_CUSTOM_STYLE_URL, ""),
                ): selector.TextSelector(),
                vol.Optional(
                    CONF_MAP_CUSTOM_ATTRIBUTION,
                    default=source.get(CONF_MAP_CUSTOM_ATTRIBUTION, ""),
                ): selector.TextSelector(),
            }
        )
        return self.async_show_form(
            step_id="map",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_matching(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure self-hosted map matching and optional Basic Auth."""
        existing = dict(self.config_entry.options)
        errors: dict[str, str] = {}
        if user_input is not None:
            enabled = bool(
                user_input.get(
                    CONF_MATCHING_ENABLED,
                    existing.get(CONF_MATCHING_ENABLED, False),
                )
            )
            provider = str(
                user_input.get(CONF_MATCHING_PROVIDER) or DEFAULT_MATCHING_PROVIDER
            )
            trigger = str(
                user_input.get(CONF_MATCHING_TRIGGER) or DEFAULT_MATCHING_TRIGGER
            )
            raw_url = str(user_input.get(CONF_MATCHING_URL) or "").strip()
            username = str(user_input.get(CONF_MATCHING_USERNAME) or "").strip()
            password_input = str(user_input.get(CONF_MATCHING_PASSWORD) or "")
            verify_ssl = bool(
                user_input.get(
                    CONF_MATCHING_VERIFY_SSL,
                    existing.get(CONF_MATCHING_VERIFY_SSL, DEFAULT_MATCHING_VERIFY_SSL),
                )
            )

            if provider not in MATCHING_PROVIDERS:
                errors[CONF_MATCHING_PROVIDER] = "invalid_matching_provider"
            if trigger not in MATCHING_TRIGGERS:
                errors[CONF_MATCHING_TRIGGER] = "invalid_matching_trigger"

            url = ""
            if raw_url:
                try:
                    url = normalize_matching_url(raw_url)
                except InvalidMatchingUrl:
                    errors[CONF_MATCHING_URL] = "invalid_matching_url"
            elif enabled:
                errors[CONF_MATCHING_URL] = "matching_url_required"

            if not username:
                password = ""
            elif password_input:
                password = password_input
            elif existing.get(CONF_MATCHING_PASSWORD):
                password = str(existing.get(CONF_MATCHING_PASSWORD) or "")
            else:
                password = ""
                errors[CONF_MATCHING_PASSWORD] = "matching_password_required"

            if not errors:
                options = dict(existing)
                options.update(
                    {
                        CONF_MATCHING_ENABLED: enabled,
                        CONF_MATCHING_PROVIDER: provider,
                        CONF_MATCHING_URL: url,
                        CONF_MATCHING_USERNAME: username,
                        CONF_MATCHING_PASSWORD: password,
                        CONF_MATCHING_VERIFY_SSL: verify_ssl,
                        CONF_MATCHING_TRIGGER: trigger,
                    }
                )
                return self.async_create_entry(title="", data=options)

        source = user_input or existing
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_MATCHING_ENABLED,
                    default=bool(source.get(CONF_MATCHING_ENABLED, False)),
                ): selector.BooleanSelector(),
                vol.Required(
                    CONF_MATCHING_PROVIDER,
                    default=source.get(
                        CONF_MATCHING_PROVIDER, DEFAULT_MATCHING_PROVIDER
                    ),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=list(MATCHING_PROVIDERS),
                        mode=selector.SelectSelectorMode.DROPDOWN,
                        translation_key="matching_provider",
                    )
                ),
                vol.Optional(
                    CONF_MATCHING_URL,
                    default=source.get(CONF_MATCHING_URL, ""),
                ): selector.TextSelector(),
                vol.Optional(
                    CONF_MATCHING_USERNAME,
                    default=source.get(CONF_MATCHING_USERNAME, ""),
                ): selector.TextSelector(),
                vol.Optional(CONF_MATCHING_PASSWORD, default=""): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Required(
                    CONF_MATCHING_VERIFY_SSL,
                    default=bool(
                        source.get(
                            CONF_MATCHING_VERIFY_SSL, DEFAULT_MATCHING_VERIFY_SSL
                        )
                    ),
                ): selector.BooleanSelector(),
                vol.Required(
                    CONF_MATCHING_TRIGGER,
                    default=source.get(CONF_MATCHING_TRIGGER, DEFAULT_MATCHING_TRIGGER),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=list(MATCHING_TRIGGERS),
                        mode=selector.SelectSelectorMode.DROPDOWN,
                        translation_key="matching_trigger",
                    )
                ),
            }
        )
        return self.async_show_form(
            step_id="matching",
            data_schema=schema,
            errors=errors,
        )


class VehicleSubentryFlow(ConfigSubentryFlow):
    """Add and configure a vehicle below the TourMetry config entry."""

    _vehicle_name: str | None = None
    _vehicle_type: str | None = None
    _pending: _PendingVehicle | None = None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Choose the vehicle name and type first."""
        errors: dict[str, str] = {}

        if user_input is not None:
            name = str(user_input.get(CONF_NAME) or "").strip()
            vehicle_type = str(user_input.get(CONF_VEHICLE_TYPE) or "")
            if not name:
                errors[CONF_NAME] = "invalid_name"
            if vehicle_type not in VEHICLE_TYPES:
                errors[CONF_VEHICLE_TYPE] = "invalid_vehicle_type"

            self._vehicle_name = name or None
            self._vehicle_type = vehicle_type if vehicle_type in VEHICLE_TYPES else None
            if not errors:
                return await self.async_step_entities()

        schema = _vehicle_type_schema()
        if user_input is not None:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        elif self._vehicle_name or self._vehicle_type:
            schema = self.add_suggested_values_to_schema(
                schema,
                {
                    CONF_NAME: self._vehicle_name or "",
                    CONF_VEHICLE_TYPE: self._vehicle_type or VEHICLE_TYPE_EV,
                },
            )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_entities(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Select type-appropriate entities and capacity values."""
        if self._vehicle_name is None or self._vehicle_type not in VEHICLE_TYPES:
            return await self.async_step_user()

        vehicle_type = self._vehicle_type
        errors: dict[str, str] = {}

        if user_input is not None:
            data = _clean_vehicle_input(user_input, vehicle_type)

            for role, conf_key in ROLE_ENTITY_KEYS.items():
                entity_id = data.get(conf_key)
                if not entity_id:
                    continue
                expected_domain = "device_tracker" if role == ROLE_TRACKER else "sensor"
                if not str(entity_id).startswith(f"{expected_domain}."):
                    errors[conf_key] = "invalid_entity"

            if not errors:
                entry = self._get_entry()
                try:
                    influx_config = InfluxConfig.from_mapping(entry.data)
                    client = InfluxDB1Client(
                        influx_config,
                        async_get_clientsession(
                            self.hass, verify_ssl=influx_config.verify_ssl
                        ),
                    )
                    unit_hints = _collect_unit_hints(self.hass, data)
                    bindings, previews = await async_preview_vehicle(
                        client, data, unit_hints
                    )
                except VehicleSetupError as err:
                    errors[ROLE_ENTITY_KEYS[err.role]] = "mapping_not_found"
                except InvalidInfluxUrl:
                    errors["base"] = "invalid_influx_config"
                except InfluxAuthError:
                    errors["base"] = "invalid_auth"
                except InfluxDatabaseError:
                    errors["base"] = "database_not_found"
                except InfluxConnectionError:
                    errors["base"] = "cannot_connect"
                except InfluxError:
                    errors["base"] = "unknown"
                else:
                    self._pending = _PendingVehicle(
                        name=self._vehicle_name,
                        data=data,
                        bindings=bindings,
                        previews=previews,
                    )
                    return await self.async_step_confirm()

        schema = _vehicle_entities_schema(vehicle_type)
        if user_input is not None:
            schema = self.add_suggested_values_to_schema(schema, user_input)

        return self.async_show_form(
            step_id="entities",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Show the discovered InfluxDB mappings and save on confirmation."""
        if self._pending is None:
            if self._vehicle_type in VEHICLE_TYPES:
                return await self.async_step_entities()
            return await self.async_step_user()

        if user_input is not None:
            entry = self._get_entry()
            tracker_binding = self._pending.bindings[ROLE_TRACKER]
            for existing in entry.get_subentries_of_type(SUBENTRY_TYPE_VEHICLE):
                if existing.unique_id == tracker_binding.entity_id:
                    return self.async_abort(reason="already_configured")

            return self.async_create_entry(
                title=self._pending.name,
                data=self._pending.as_subentry_data(),
                unique_id=tracker_binding.entity_id,
            )

        hass_config = getattr(self.hass, "config", None)
        language = str(getattr(hass_config, "language", "en") or "en")
        summary = format_preview_summary(
            self._pending.bindings, self._pending.previews, language
        )
        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema({}),
            description_placeholders={
                "name": self._pending.name,
                "summary": summary,
            },
        )
