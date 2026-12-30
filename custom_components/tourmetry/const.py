"""Constants for the TourMetry integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "tourmetry"
BRAND_NAME: Final = "TourMetry"
VERSION: Final = "0.3.1"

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

QUALITY_GPS_DISTANCE_FALLBACK: Final = "gps_distance_fallback"
QUALITY_ODOMETER_MISSING: Final = "odometer_missing"
QUALITY_ODOMETER_INVALID: Final = "odometer_invalid"
QUALITY_LEVEL_MISSING: Final = "level_missing"
QUALITY_CAPACITY_MISSING: Final = "capacity_missing"
QUALITY_ENERGY_DELTA_INVALID: Final = "energy_delta_invalid"
QUALITY_UNIT_UNSUPPORTED: Final = "unit_unsupported"
