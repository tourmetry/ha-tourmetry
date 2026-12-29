# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.4] - 2026-12-29

### Added

- Live data preview in the TourMetry panel for each configured vehicle (`/api/tourmetry/vehicles/{id}/preview`)
- First vehicle setup starts automatically after the InfluxDB connection is saved
- Explicit translated success message after reconfiguring the InfluxDB connection
- Field labels and info descriptions for the vehicle flows, verified by Home Assistant translation tests

### Changed

- Vehicle setup is split into vehicle type, type-specific entities and confirmation steps
- EV, ICE and PHEV only show the entity and capacity fields that apply to the selected type; required fields are marked as such
- InfluxDB add-on detection no longer depends on the hassio component being loaded and falls back to the add-on list cache when detailed info is not ready

### Fixed

- Empty closing message after the InfluxDB setup/reconfigure flow

## [0.1.3] - 2026-12-29

### Fixed

- Declared the optional `hassio` after-dependency so hassfest accepts the Supervisor add-on detection import

## [0.1.2] - 2026-12-29

### Added

- Auto-suggest the internal InfluxDB add-on URL (`http://<addon-hostname>:8086`) in the InfluxDB config flow when running under the Home Assistant Supervisor with the InfluxDB 1.x add-on installed
- Reconfigure flow for the InfluxDB connection; configured vehicles are preserved and an empty password keeps the stored password

## [0.1.1] - 2026-12-29

### Fixed

- Removed URL literals from translation strings so hassfest accepts the InfluxDB config flow translations

## [0.1.0] - 2026-12-29

### Added

- Read-only InfluxDB 1.x client with async InfluxQL queries, connection validation and error handling
- InfluxDB config flow (URL, database, credentials, SSL verification) with connection test
- Vehicle subentry flow for EV, ICE and PHEV profiles with optional manual battery/tank capacities
- Automatic entity-to-measurement discovery for tracker, odometer, battery level and fuel level
- Mapping preview with the latest InfluxDB samples before saving a vehicle
- Authenticated `/api/tourmetry/vehicles` API endpoint without credentials
- Panel now lists configured vehicles and reflects the M1 data connection
- Real Home Assistant integration tests (`tests_ha`) and a dedicated CI job

### Changed

- Upgrading from 0.0.x requires removing the old TourMetry config entry and adding it again, because the config entry now stores the InfluxDB connection.

## [0.0.3] - 2026-12-29

### Fixed

- Re-rendered `icon.png`, `logo.png` and `dark_logo.png` at 1× resolution instead of accidentally shipping a cropped top-left corner
- Added image-content tests that compare every 1× brand image against its downscaled `@2x` counterpart

## [0.0.2] - 2026-12-29

### Added

- Local brand images for Home Assistant and the Marketplace (`icon`, `logo`, `dark_logo` and `@2x` variants)
- TourMetry brand mark, horizontal logo and GitHub avatar/social-preview sources
- Brand assets in the README

### Changed

- HACS validation now checks the shipped brand images as well

## [0.0.1] - 2026-12-29

Initial M0 foundation release:

- Home Assistant integration skeleton (`tourmetry` domain, single-instance config flow)
- Sidebar panel placeholder built with Lit, TypeScript and Vite
- HACS metadata, README, MIT license, contribution and security guides
- CI for Ruff, pytest, frontend typecheck/build, hassfest and HACS validation
