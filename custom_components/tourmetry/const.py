"""Constants for the TourMetry integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "tourmetry"
BRAND_NAME: Final = "TourMetry"
VERSION: Final = "0.5.5"

REPOSITORY_URL: Final = "https://github.com/tourmetry/ha-tourmetry"

PANEL_URL_PATH: Final = "tourmetry"
PANEL_ELEMENT: Final = "tourmetry-panel"
PANEL_STATIC_URL: Final = "/tourmetry_static"
PANEL_MODULE_FILENAME: Final = "tourmetry-panel.js"
PANEL_ICON: Final = "mdi:map-marker-path"

DATA_STATIC_REGISTERED: Final = "static_registered"
DATA_PANEL_REGISTERED: Final = "panel_registered"
DATA_VIEW_REGISTERED: Final = "view_registered"

PLATFORMS: Final[tuple[str, ...]] = ()

# Map
CONF_MAP_STYLE: Final = "map_style"
CONF_MAP_CUSTOM_STYLE_URL: Final = "map_custom_style_url"
CONF_MAP_CUSTOM_ATTRIBUTION: Final = "map_custom_attribution"
MAP_STYLE_OPENFREEMAP_LIBERTY: Final = "openfreemap_liberty"
MAP_STYLE_OPENFREEMAP_POSITRON: Final = "openfreemap_positron"
MAP_STYLE_OPENFREEMAP_BRIGHT: Final = "openfreemap_bright"
MAP_STYLE_OPENFREEMAP_DARK: Final = "openfreemap_dark"
MAP_STYLE_OPENFREEMAP_FIORD: Final = "openfreemap_fiord"
MAP_STYLE_CUSTOM: Final = "custom"
MAP_STYLE_PRESETS: Final[dict[str, str]] = {
    MAP_STYLE_OPENFREEMAP_LIBERTY: "https://tiles.openfreemap.org/styles/liberty",
    MAP_STYLE_OPENFREEMAP_POSITRON: "https://tiles.openfreemap.org/styles/positron",
    MAP_STYLE_OPENFREEMAP_BRIGHT: "https://tiles.openfreemap.org/styles/bright",
    MAP_STYLE_OPENFREEMAP_DARK: "https://tiles.openfreemap.org/styles/dark",
    MAP_STYLE_OPENFREEMAP_FIORD: "https://tiles.openfreemap.org/styles/fiord",
}
MAP_STYLE_KEYS: Final[tuple[str, ...]] = (
    *MAP_STYLE_PRESETS,
    MAP_STYLE_CUSTOM,
)
DEFAULT_MAP_STYLE: Final = MAP_STYLE_OPENFREEMAP_LIBERTY
DEFAULT_MAP_ATTRIBUTION: Final = (
    "OpenFreeMap · © OpenMapTiles · Data from OpenStreetMap"
)
DEFAULT_CUSTOM_MAP_ATTRIBUTION: Final = "© OpenStreetMap contributors"

# Map matching
CONF_MATCHING_ENABLED: Final = "matching_enabled"
CONF_MATCHING_PROVIDER: Final = "matching_provider"
CONF_MATCHING_URL: Final = "matching_url"
CONF_MATCHING_USERNAME: Final = "matching_username"
CONF_MATCHING_PASSWORD: Final = "matching_password"
CONF_MATCHING_VERIFY_SSL: Final = "matching_verify_ssl"
CONF_MATCHING_TRIGGER: Final = "matching_trigger"
MATCHING_PROVIDER_VALHALLA: Final = "valhalla"
MATCHING_PROVIDER_OSRM: Final = "osrm"
MATCHING_PROVIDERS: Final[tuple[str, ...]] = (
    MATCHING_PROVIDER_VALHALLA,
    MATCHING_PROVIDER_OSRM,
)
DEFAULT_MATCHING_PROVIDER: Final = MATCHING_PROVIDER_VALHALLA
MATCHING_TRIGGER_MANUAL: Final = "manual"
MATCHING_TRIGGER_ON_OPEN: Final = "on_open"
MATCHING_TRIGGERS: Final[tuple[str, ...]] = (
    MATCHING_TRIGGER_MANUAL,
    MATCHING_TRIGGER_ON_OPEN,
)
DEFAULT_MATCHING_TRIGGER: Final = MATCHING_TRIGGER_MANUAL
DEFAULT_MATCHING_VERIFY_SSL: Final = True
MATCHING_REQUEST_TIMEOUT: Final = 30.0
MATCHING_MAX_POINTS: Final = 100
MATCHING_MAX_SEGMENT_M: Final = 1000.0
MATCHING_ROUTE_MAX_LOCATIONS: Final = 20
MATCHING_ALGORITHM_VERSION: Final = 4
MATCHING_MAX_ENDPOINT_DRIFT_M: Final = 2000.0
MATCHING_ENDPOINT_DRIFT_RATIO: Final = 0.025
MATCHING_MAX_ENDPOINT_DRIFT_CAP_M: Final = 5000.0
MATCHING_MIN_RAW_DISTANCE_RATIO: Final = 0.25
MATCHING_MAX_RAW_DISTANCE_RATIO: Final = 4.0
MATCHING_MIN_GEOMETRY_DISTANCE_RATIO: Final = 0.5
MATCHING_MAX_GEOMETRY_DISTANCE_RATIO: Final = 2.0

# InfluxDB connection
CONF_URL: Final = "url"
CONF_DATABASE: Final = "database"
CONF_USERNAME: Final = "username"
CONF_PASSWORD: Final = "password"
CONF_VERIFY_SSL: Final = "verify_ssl"
DEFAULT_DATABASE: Final = "homeassistant"
DEFAULT_VERIFY_SSL: Final = True
INFLUX_REQUEST_TIMEOUT: Final = 15.0

# Vehicles
SUBENTRY_TYPE_VEHICLE: Final = "vehicle"
CONF_NAME: Final = "name"
CONF_VEHICLE_TYPE: Final = "vehicle_type"
CONF_USABLE_BATTERY_KWH: Final = "usable_battery_kwh"
CONF_TANK_CAPACITY_L: Final = "tank_capacity_l"
CONF_ENTITY_BINDINGS: Final = "entity_bindings"

VEHICLE_TYPE_EV: Final = "ev"
VEHICLE_TYPE_ICE: Final = "ice"
VEHICLE_TYPE_PHEV: Final = "phev"
VEHICLE_TYPES: Final = (VEHICLE_TYPE_EV, VEHICLE_TYPE_ICE, VEHICLE_TYPE_PHEV)

ROLE_TRACKER: Final = "tracker"
ROLE_ODOMETER: Final = "odometer"
ROLE_BATTERY_LEVEL: Final = "battery_level"
ROLE_FUEL_LEVEL: Final = "fuel_level"

CONF_TRACKER_ENTITY_ID: Final = "tracker_entity_id"
CONF_ODOMETER_ENTITY_ID: Final = "odometer_entity_id"
CONF_BATTERY_LEVEL_ENTITY_ID: Final = "battery_level_entity_id"
CONF_FUEL_LEVEL_ENTITY_ID: Final = "fuel_level_entity_id"

ROLE_ENTITY_KEYS: Final = {
    ROLE_TRACKER: CONF_TRACKER_ENTITY_ID,
    ROLE_ODOMETER: CONF_ODOMETER_ENTITY_ID,
    ROLE_BATTERY_LEVEL: CONF_BATTERY_LEVEL_ENTITY_ID,
    ROLE_FUEL_LEVEL: CONF_FUEL_LEVEL_ENTITY_ID,
}
ENTITY_KEY_ROLES: Final = {value: key for key, value in ROLE_ENTITY_KEYS.items()}

TRACKER_FIELDS: Final = ("latitude", "longitude")
NUMERIC_FIELD: Final = "value"

PREVIEW_DAYS: Final = 30
PREVIEW_LIMIT: Final = 5

# Trip sync and detection
STORAGE_VERSION: Final = 1
DEFAULT_SYNC_DAYS: Final = 30
MAX_SYNC_DAYS: Final = 3650
DEFAULT_JOURNEY_PAGE_SIZE: Final = 20
MAX_JOURNEY_PAGE_SIZE: Final = 200
BOUNDARY_TOLERANCE_S: Final = 600.0
MOVING_MIN_DISTANCE_M: Final = 150.0
STOP_THRESHOLD_MINUTES: Final = 15
MIN_TRIP_DURATION_S: Final = 120.0
MIN_TRIP_DISTANCE_M: Final = 300.0

# Stop events and charging/refuelling detection
STOP_DETECTION_MIN_DURATION_S: Final = 120.0
STOP_CLUSTER_RADIUS_M: Final = 500.0
STOP_CLUSTER_GAP_S: Final = 300.0
MAX_STOP_EVENT_DURATION_S: Final = 4 * 3600.0
STOP_NOTABLE_MIN_DURATION_S: Final = 240.0
CHARGING_MIN_PERCENT: Final = 3.0
CHARGING_MIN_KWH: Final = 1.0
CHARGING_PCT_ONLY_MIN_PERCENT: Final = 5.0
REFUEL_MIN_PERCENT: Final = 5.0
REFUEL_MIN_LITERS: Final = 2.0
REFUEL_VOLUME_ONLY_MIN_LITERS: Final = 3.0

STOP_KIND_STOP: Final = "stop"
STOP_KIND_CHARGING: Final = "charging"
STOP_KIND_REFUELING: Final = "refueling"
STOP_KIND_BOTH: Final = "charging_refueling"

DISTANCE_SOURCE_ODOMETER: Final = "odometer"
DISTANCE_SOURCE_MATCHED: Final = "matched"
DISTANCE_SOURCE_GPS: Final = "gps"
QUALITY_GPS_DISTANCE_FALLBACK: Final = "gps_distance_fallback"
QUALITY_ODOMETER_MISSING: Final = "odometer_missing"
QUALITY_ODOMETER_INVALID: Final = "odometer_invalid"
QUALITY_LEVEL_MISSING: Final = "level_missing"
QUALITY_CAPACITY_MISSING: Final = "capacity_missing"
QUALITY_ENERGY_DELTA_INVALID: Final = "energy_delta_invalid"
QUALITY_UNIT_UNSUPPORTED: Final = "unit_unsupported"
