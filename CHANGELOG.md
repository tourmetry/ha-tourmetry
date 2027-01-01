# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.7.0] - 2027-01-01

### Added

- Server-side trip filters in the panel: date range from/to and length range from/to, combined with AND
- Date filter uses local calendar days of the journey start (inclusive boundaries converted to UTC)
- Length filter uses the effective total journey distance: merged journeys are filtered by their whole distance, single-leg journeys by their leg distance
- Filter bar with **Apply** and **Reset**, metric/imperial input units, validation messages and a dedicated no-matches state
- Filtered pagination: `total`, `has_more` and “load more” respect active filters; changing filters reloads from page 1 and keeps filters across vehicle switches
- `GET /api/tourmetry/vehicles/{vehicle_id}/journeys` accepts `from`, `to`, `min_distance_m` and `max_distance_m`; invalid values return `400 invalid_filter`

### Tests

- Manager, API and real Home Assistant tests for date, length, combined filters, pagination and invalid filter values
- Frontend filter bar covered by TypeScript build and smoke testing

## [0.6.0] - 2027-01-01

### Added

- Interactive map splitting: a leg's **Split leg** section now offers **Split on map**, which activates a crosshair map mode and highlights the selected leg while dimming other legs
- Clicking near the selected leg's raw track computes the closest point and interpolated timestamp on the raw track, shows a split marker and preview time, and offers **Split leg here** or **Cancel**
- Map split mode supports fullscreen, cancels with Escape without closing the map fullscreen, ignores clicks too far from the route or too close to leg boundaries, and reuses the existing `/split-leg` API
- Map legend shows the split marker while a split point is selected
- New German/English panel labels for the map split workflow

## [0.5.7] - 2027-01-01

### Fixed

- Map matching now sends the real GPS timestamps and travel headings to Valhalla (`time`, `heading`) and OSRM (`bearings`, plus `timestamps` when consecutive samples are at most 60 seconds apart), improving carriageway and parallel-road selection at the beginning of a leg
- Neighbouring chunks now overlap by five real raw points instead of one; shared samples keep the same globally computed heading and timestamp
- Overlapping chunk results are stitched at the matched position of the last shared raw point, so overlap distances are not counted twice and no straight connector is drawn across the overlap
- A chunk seam whose matched endpoints differ by more than 150 m is rejected with a `chunk_seam_gap` diagnostic instead of saving a straight off-road connector
- Matching algorithm version bumped so existing matches created before the time/heading and seam handling changes are invalidated automatically

### Added

- Optional **Show raw data / Hide raw data** toggle in the trip detail; the raw GPS track is drawn as a thin dashed overlay while the matched route stays visible, and the legend reflects both route layers
- Tests for timestamps and headings, OSRM timestamps/bearings, five-point chunk overlap, seam stitching and seam-gap rejection

## [0.5.6] - 2027-01-01

### Changed

- Removed the provider routing (`/route`) fallback entirely; TourMetry no longer invents road routes between sparse GPS points or draws routes that were not driven
- Map matching now sends only real raw GPS points in overlapping chunks of at most 100 points, without synthetic straight-line interpolation; tracks with more than 400 raw points are downsampled before chunking to keep the number of requests bounded
- Fragmented or incomplete map matching results are rejected and the raw track stays visible with a specific per-leg diagnostic instead of a fallback route
- Discontinuity diagnostics include `max_point_gap_m`; the panel names the largest GPS gap and points to Valhalla's `meili.default.breakage_distance` setting
- Matching algorithm version bumped so routes created with the removed routing fallback or synthetic densification are invalidated automatically

### Documentation

- README documents increasing Valhalla's `meili.default.breakage_distance` in `custom_files/valhalla.json` (for example to 20000 m) and restarting the container without rebuilding tiles

## [0.5.5] - 2027-01-01

### Fixed

- Routing fallback waypoints now carry the direction of travel from the raw track: Valhalla locations use `heading`/`heading_tolerance` and intermediate locations use `type: through` to prevent U-turns; OSRM requests use `bearings`, avoiding wrong-carriageway snapping and exit/rejoin/backtrack loops on motorways
- Shared chunk-boundary waypoints keep the same globally computed heading, so adjacent routing chunks snap to the same road
- Fragmented `trace_route` results with discontinuities are no longer accepted as finished routes; TourMetry falls back to the continuous routing API instead of drawing straight off-road connectors between fragments
- Matching cache now records the successful source (`trace_route` or `route_fallback`) and matching algorithm version was bumped to invalidate older cached routes

### Added

- Tests for Valhalla headings and `through` waypoints, OSRM bearings, discontinuous trace fallback and route source metadata

## [0.5.4] - 2027-01-01

### Fixed

- When Valhalla or OSRM map matching still returns only incomplete fragmented routes for sparse GPS tracks, TourMetry now falls back to the provider's routing API (`/route`) using the real raw GPS points as waypoints in overlapping chunks
- Routing fallback runs only after an implausible matching result or provider no-match error, never after authentication, connection, timeout or rate-limit errors; the same plausibility checks apply
- Failure diagnostics now identify `source=trace_route` or `source=route_fallback` (plus `fallback_from` when both stages fail)
- Matching algorithm version bumped so older incomplete cached matches are invalidated automatically

### Added

- Tests for Valhalla and OSRM routing fallback, waypoint chunking, authentication without fallback and chunk combination

## [0.5.3] - 2027-01-01

### Fixed

- Long and sparse GPS traces are now densified before map matching so consecutive request points are at most 1 km apart, staying below Valhalla's default breakage distance instead of returning only isolated fragments
- Tracks longer than the provider limit are split into overlapping requests of at most 100 points each; returned geometries and distances are combined into one leg match
- Matching algorithm version bumped so older incomplete cached matches are invalidated automatically

### Added

- Tests for point densification, overlapping provider chunks and combining multi-request Valhalla results

## [0.5.2] - 2027-01-01

### Fixed

- Valhalla map matching now reads all discontinuity paths returned in `alternates[*].trip` in addition to the first path in `trip`, so long or sparse GPS traces no longer fail with only a tiny first fragment matched
- Geometry plausibility checks use the summed length of the matched path fragments and exclude straight gaps between discontinuities; merged journey distances and map geometry include all recovered paths

### Added

- Diagnostic details include the number of Valhalla path fragments
- Unit test covering Valhalla responses with a main path and alternate discontinuity paths

## [0.5.1] - 2026-12-31

### Fixed

- Endpoint drift plausibility check now scales with long trip lengths (2 km base tolerance, 2.5 % of matched distance, capped at 5 km) so stale tracker endpoints and GPS jumps no longer reject valid long-distance matches

### Added

- Detailed, privacy-safe map matching failure diagnostics (failed check plus raw/matched/geometry distances and endpoint drift values, without coordinates, URLs or credentials) in the API and panel, shown per leg for merged journeys
- Warning log entry for failed map matching requests with the same non-sensitive metrics

## [0.5.0] - 2026-12-31

### Added

- Optional self-hosted map matching for Valhalla (`/trace_route`) and OSRM (`/match/v1/driving/...`) with provider abstraction, track downsampling and plausibility checks
- Per-leg match cache in Home Assistant storage with track fingerprint and provider/URL invalidation; merge, split and repeated syncs reuse valid matches, leg splits invalidate the affected match
- New journey action **Match route / Re-match route** and configurable trigger **When opening a trip**; matching is disabled by default and never runs for the whole history
- Matched route geometry on the map with raw GPS fallback and route-source legend; matching errors leave the raw route visible
- Map matching distance source: odometer stays authoritative, otherwise matched distance replaces GPS distance and recalculates electric and fuel consumption per leg and for merged journeys
- Map matching options with provider, base URL, optional Basic Auth, TLS verification switch and secret-safe settings API
- Authenticated `POST /api/tourmetry/journeys/{journey_id}/match` endpoint with optional `force`
- Unit tests for matching providers, cache/invalidation and metrics plus real Home Assistant tests for options and API behaviour

## [0.4.3] - 2026-12-30

### Fixed

- Map fullscreen now uses the native browser Fullscreen API with a CSS overlay fallback, keeping the close button above the Home Assistant sidebar instead of behind it
- Fullscreen close, zoom and attribution controls respect mobile safe-area insets so they remain usable below the status bar and battery indicator
- Escape and browser-driven fullscreen exits synchronize the expanded map state

### Changed

- Map legend is now built from the markers and route actually present on the selected trip and hides unused stop types
- Added distinct **Start** and **Destination** legend entries with the same icons/colors used on the map
- README documents fullscreen safe-area handling and the dynamic legend

## [0.4.2] - 2026-12-30

### Changed

- Replaced the text **Expand map** button with an icon-only fullscreen button; the expanded map shows a clear close icon in the top-left corner, and Escape also exits fullscreen
- README documents the icon fullscreen and close behaviour

## [0.4.1] - 2026-12-30

### Changed

- Reworked the panel into a map dashboard: wider page, large sticky map with a scrollable trip list on desktop and map above the list on narrow screens
- Removed the "Already in place" and "What comes next" milestone cards as well as the panel's live vehicle preview; configured vehicles are now a compact pill switcher in the trips card
- Added an **Expand map** button that opens the map in a viewport-sized overlay and refits the route
- The trip shown on the map is now visibly active in the list with a highlight and **Map** badge, independent of whether its details are expanded

### Fixed

- The map now fits the selected route on every journey change and after container resize changes, with responsive padding and maximum zoom, until the user manually pans or zooms
- Initial map preview and list highlight are synchronized so no unmarked route is shown

## [0.4.0] - 2026-12-30

### Added

- MapLibre map bundled with the panel including its worker asset; responsive trip layout with list and map side by side on desktop and map above the list on narrow screens
- Route display for the selected/newest trip with start/end markers, charging/refuelling/generic stop markers, clickable stop popups and a legend
- Fallback to a plain map background with route and markers plus a visible notice if the map style cannot be loaded
- Integration options flow for map styles: five OpenFreeMap presets (Liberty default, Positron, Bright, Dark, Fiord) or a custom MapLibre style URL and attribution
- Authenticated `/api/tourmetry/settings` endpoint exposing resolved public map settings without secrets
- Unit tests for map style resolution/settings view and real Home Assistant tests for the options flow and settings API

### Changed

- Panel updated to M3 with map display, new copy in German and English, and route/stop legend
- README documents map layout, OpenFreeMap presets and attribution, custom/self-hosted styles, privacy and fallback behaviour
- Frontend build uses the `/tourmetry_static/` base so the MapLibre worker asset resolves inside Home Assistant

## [0.3.2] - 2026-12-30

### Changed

- Between separate trips, only charging and refuelling stops are shown as stop rows; generic stops are hidden in the day list
- Merged journeys continue to show all detected stops between their legs in the timeline, including generic stops
- Generic stops inside a single leg are no longer rendered as timeline rows; notable internal stops are offered as split points inside the collapsible **Split leg** section alongside the track point selector
- README and panel copy updated for the refined stop visibility rules

## [0.3.1] - 2026-12-30

### Added

- Trip details now expand inline directly below the clicked trip in an accordion; clicking the same trip closes it again, and loading/errors and action status appear inside the expanded card

### Fixed

- Stop rows between trips and merged legs are only shown for actual detected stop records; the generic gap-based fallback was removed so manual point splits no longer create phantom stops when the GPS sample gap is several minutes long

### Changed

- README documents inline details and the stop-row visibility rules

## [0.3.0] - 2026-12-30

### Added

- Stop events detected from stationary dwells with nearby-stop clustering (500 m radius, 5 min gap); internal and inter-trip stops are persisted and shown in the panel
- Charging and refuelling stop detection from battery/fuel level rises, including added kWh/litres, percentage gain and approximate charging power; detected level stops split trips even below the 15-minute stop threshold
- Manual leg splitting in the trip timeline at a detected stop or arbitrary stored track point; split legs become independent trips, are persisted as overrides and are re-applied on later syncs
- Server-side pagination for `/api/tourmetry/vehicles/{id}/journeys` with `limit`, `offset`, `total`, `has_more` and neighbor journey IDs; panel loads 20 trips at a time with **Load more trips**
- Detected charging/refuelling stops shown as event rows between trips; merged journey timelines show stop kinds, gains, duration and power
- New endpoint `POST /api/tourmetry/journeys/{journey_id}/split-leg`

### Changed

- Journey detail responses now include previous/next journey IDs, a previous stop before the journey, internal leg stops and leg track points for the split point selector
- Level boundary sampling uses directional start sampling without the odometer lookback, while stop end sampling allows a 30-second lookahead for readings written alongside arrival
- Panel updated to M2.1 with stop badges, split controls, pagination and load-more state
- README documents stop clustering, charging/refuelling thresholds, manual leg splitting and pagination

## [0.2.0] - 2026-12-30

### Added

- Read-only InfluxDB trip sync for configured vehicles with a local Home Assistant Store cache; the first sync reads the last 30 days and refreshes on demand
- Trip detection from tracker data with duplicate-coordinate compression, sparse-point tolerance and configurable default thresholds (150 m movement radius, 15 min stop split, 2 min / 300 m minimum leg)
- Per-leg metrics: distance from odometer delta with raw GPS fallback and quality flags, total and driving duration, and separate electric/fuel energy and consumption for EV, ICE and PHEV
- PHEV support with separate electric and fuel metrics; merged journeys sum leg energy over total distance instead of averaging averages
- Journey merging of adjacent trips, splitting merged journeys back into their legs, and preservation of merge decisions across syncs and restarts
- New authenticated API endpoints: `/api/tourmetry/vehicles/{id}/journeys`, `/api/tourmetry/journeys/{id}`, `/api/tourmetry/vehicles/{id}/sync`, `/api/tourmetry/journeys/merge` and `/api/tourmetry/journeys/{id}/split`
- Panel trip list grouped by day with vehicle selection, manual sync, metrics detail, legs/stops timeline, quality notes, merge/split actions and metric/imperial display units
- Unit tests for trip detection, EV/ICE/PHEV metrics, boundary sampling, manager sync/persistence/merge/split and new API views; real Home Assistant integration test for sync, merge, split and reload persistence

### Changed

- Panel milestone and feature copy updated to M2; the vehicle button now opens both trips and the live data preview
- README documents trip detection defaults, metric calculation, merge/split behavior and InfluxDB schema expectations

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
