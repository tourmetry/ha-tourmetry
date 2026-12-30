<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/tourmetry/brand/dark_logo@2x.png">
    <img src="custom_components/tourmetry/brand/logo@2x.png" alt="TourMetry" width="440">
  </picture>
</p>

**TourMetry** is a Home Assistant custom integration that turns vehicle location history from InfluxDB into a clear trip log: routes on a map, duration, distance and average consumption for electric, combustion and plug-in hybrid vehicles.

> **Status: M3 – map & route display.** TourMetry connects read-only to InfluxDB 1.x, configures vehicles with automatic entity-to-measurement discovery, detects trips with legs and stops, recognises charging and refuelling stops from level changes, calculates distance, duration and consumption, and shows trip routes on an interactive MapLibre map. Optional road map matching and interactive map splitting follow in the next M3 step. This is still a pre-beta version; do not rely on it as your only trip log yet.

## Features

**Available now (M3):**

- Sidebar panel for desktop and the Home Assistant Companion App
- Read-only InfluxDB 1.x connection with connection test and schema discovery
- Multiple vehicles per installation: EV, ICE and PHEV
- Automatic InfluxDB mapping for tracker, odometer, battery level and fuel level
- Preview of discovered measurements, fields and latest samples before saving a vehicle
- Optional manual battery/tank capacities (no default capacities are assumed)
- Automatic trip detection from tracker data with segmentation into legs at longer stops
- Local Home Assistant cache for derived trips (30-day refresh window, no writes to InfluxDB)
- Trip list grouped by day with “load more” pagination (20 trips per page) and expandable inline details (accordion) with metrics, legs, stops and data-quality notes
- Stop events with dwell clustering; charging and refuelling stops are detected from battery/fuel level rises while parked and shown with duration, added energy/fuel and estimated charging power
- Merge adjacent trips, split merged journeys into their legs again, and split an individual leg at a detected stop or any track point into two independent trips
- Interactive MapLibre map with the selected trip route, start/end and stop markers, a legend and automatic OpenFreeMap attribution; list and map side by side on desktop and map above the list on narrow screens
- Map style options: five built-in OpenFreeMap presets (Liberty default, Positron, Bright, Dark, Fiord) without API key, or a custom/self-hosted MapLibre style URL with attribution
- If map tiles cannot be loaded, the route stays visible on a plain background with a fallback notice
- Distance source transparency: odometer delta first, raw GPS track as fallback
- Separate electric and fuel consumption for PHEVs; merged journeys sum leg energy over total distance
- German and English UI; metric and imperial display units

**Planned:**

- Optional road map matching (OSRM, Valhalla, Mapbox) with explicit external-provider opt-in and raw-track fallback (next M3 step)
- Interactive map splitting and stop popups (next M3 step)
- InfluxDB 2.x/3.x adapters and public beta polish (after M3)
- Configurable per-vehicle detection thresholds

## Installation

TourMetry is not yet available in the default HACS store.

1. Install [HACS](https://hacs.xyz/) if it is not installed already.
2. Open **HACS → Integrations**, open the three-dot menu and choose **Custom repositories**.
3. Add `https://github.com/tourmetry/ha-tourmetry` as an **Integration**.
4. Install **TourMetry** from HACS and restart Home Assistant if prompted.
5. In Home Assistant go to **Settings → Devices & services → Add integration** and add **TourMetry**.
6. A **TourMetry** entry appears in the sidebar.

Manual installation: copy `custom_components/tourmetry` into your Home Assistant configuration directory and restart Home Assistant.

## Configuration

1. Add **TourMetry** under **Settings → Devices & services → Add integration**.
2. Enter the InfluxDB 1.x URL, database, an optional read-only username/password and whether to verify TLS certificates. TourMetry checks the connection and that the database exists.

   When TourMetry runs under the Home Assistant Supervisor and the InfluxDB 1.x add-on is installed, the config flow suggests its internal URL, for example `http://a0d7b954-influxdb:8086`. That hostname only resolves inside Home Assistant and avoids using a LAN IP. The credentials still have to be entered manually; add-on options are never read.
3. After saving the connection, TourMetry continues directly with **Add vehicle** (it can be reopened later from the integration entry).
4. Choose a name and the vehicle type first. The next step only shows matching fields:
   - **EV:** location tracker (required), odometer, battery level, usable battery capacity
   - **Combustion vehicle:** location tracker (required), odometer, fuel level, tank capacity
   - **Plug-in hybrid:** all of the above
   Usable battery capacity and tank capacity are optional and have no default values.
5. TourMetry looks up matching measurements by the `entity_id` tag, picks fields containing the expected values and shows the discovered mappings together with the latest samples.
6. Confirm to save the vehicle. The panel opens the trip dashboard, selects the vehicle and loads its trips; the first trip analysis runs automatically from InfluxDB.

### Trip detection and metrics

- **Detection defaults:** consecutive tracker points more than 150 m apart count as movement. Movement phases are grouped into a leg while stops are shorter than 15 minutes; longer stops split the trip into separate legs. Episodes shorter than 2 minutes or 300 metres are ignored. Repeated identical coordinates are collapsed while keeping their dwell time.
- **Stop events:** stationary dwells of at least 2 minutes are detected. Nearby dwells within 500 m and 5 minutes of each other are clustered into one stop, so a short stop with a parking manoeuvre is not fragmented. Stops shorter than 4 hours are stored with duration and position.
- **Charging and refuelling stops:** for EV/PHEV battery level and ICE/PHEV fuel level, TourMetry compares readings at the start and end of a stop. A battery rise of at least 3 % and 1 kWh (or 5 % without a configured capacity) marks a charging stop; a fuel rise of at least 5 % and 2 litres (or 3 litres with direct volume units) marks a refuelling stop. Such stops split the trip even when they are shorter than 15 minutes. The panel shows duration, added kWh/litres and, for charging, an approximate average charging power. Generic stops inside a leg are not shown as timeline rows; notable ones (from 4 minutes) are offered as split points inside **Split leg**.
- **Stop rows:** between separate trips, only charging and refuelling stops are shown as stop rows. When trips are merged, all real detected stops between the merged legs – including generic stops from 4 minutes – are shown in the merged timeline. A single leg does not show generic stops as rows; they remain available as split points. A manual split at an arbitrary track point therefore does not create a phantom stop row, even if the GPS sampling gap is several minutes long. Home location is not evaluated.
- **Sync:** the first sync reads the last 30 days from InfluxDB. Each manual **Sync now** refreshes that window, re-detects legs and stops and stores derived trips in Home Assistant's local storage. Merge/split decisions and manual leg splits are kept across syncs and restarts. No raw history is written back to InfluxDB.
- **Distance:** TourMetry prefers the difference between odometer readings around the leg boundaries. If no plausible odometer delta is available, it falls back to the summed GPS track distance and adds a visible quality note. Road-matched distance joins as an additional source in M3.
- **Consumption:** for level sensors in `%`, the drop between leg boundaries is multiplied by the manually configured usable battery capacity (kWh) or tank capacity (litres). Direct energy (`kWh`, `Wh`) and volume (`L`, `gal`) units are also supported. Daily counter entities are never used as per-trip values.
- **Merged journeys:** energy and distance are summed across the merged legs; consumption is total energy divided by total distance, never an average of averages. For PHEVs electric and fuel metrics stay separate.
- **Merge/split:** open a trip in the panel to merge it with the chronologically previous or next trip, or split a merged journey back into its detected legs. In a leg's detail view, **Split leg** lists notable internal stops and a track point selector; choosing **Split leg here** or **Split at this point** produces two independent trips, which can be merged again if desired. Split points are saved as overrides and re-applied during later syncs.
- **Pagination:** trips are loaded 20 at a time; **Load more trips** appends older trips while keeping day groups, previous/next merge relationships and detected stops between trips intact.

### Map and tile settings

- **Dashboard layout:** The trips area is the main view of the panel. On desktop the page is wider and shows a scrollable trip list (about 400 px) next to a large sticky MapLibre map; on narrow screens the map is on top of the list. The earlier milestone cards and the panel's live vehicle preview were removed from the main dashboard; the setup flow still previews discovered mappings and samples before saving.
- **Map/list sync:** The map shows the newest visible trip on first load, and that row is highlighted and marked **Map** in the list even while its details stay collapsed. Opening another trip moves the marker highlight and map; closing the details keeps the route active. The fullscreen icon button (top-left of the map) uses the browser Fullscreen API with a full-viewport CSS fallback; the close icon in the top-left or the Escape key exits fullscreen. Close and zoom controls respect the mobile safe-area insets so they stay clear of the status bar and Home Assistant chrome. The legend only lists symbols actually present on the current route, including distinct start and destination markers.
- **Auto-fit:** Every route change fits all route points and markers into the map with responsive padding and a sensible maximum zoom. Container size changes (including expanding the map) refit automatically until you pan or zoom the map yourself; a new route resets that behaviour. Start/end, charging/refuelling stops and generic stops between merged legs are marked; charging/refuelling/generic stop markers open a short popup on click.
- **Built-in tiles:** The style presets use the public [OpenFreeMap](https://openfreemap.org/) instance with OpenStreetMap data. OpenFreeMap is free, requires no API key, sets no cookies and has no request limits; attribution is added automatically by MapLibre and must remain visible. The public OpenStreetMap demo tile server is not used.
- **Custom style:** Under **Settings → Devices & services → TourMetry → Configure** you can choose a preset or enter a custom/self-hosted MapLibre style URL and attribution. The attribution field is shown on the map and must cover the required map data attribution if the style itself does not contain it.
- **Privacy:** With the default presets your browser requests map tiles for the visible map area from OpenFreeMap; route coordinates are not sent as part of the tile URL. TourMetry itself collects no telemetry. Choose a custom/self-hosted style if you do not want requests to the public tile instance.
- **Fallback:** If the style or tiles cannot be loaded within the configured timeout, the map falls back to a plain background and keeps showing the route and markers with a visible notice.
- **No map matching yet:** M3 first displays the stored GPS tracks. Routing the points to roads with OSRM/Valhalla/Mapbox, external opt-in and map-click splitting are the next M3 steps; matching will default to manual and be configurable.

### InfluxDB requirements

TourMetry expects the standard schema written by the Home Assistant **InfluxDB** integration:

- Device tracker: fields `latitude` and `longitude` (measurement is usually the entity ID)
- Sensors: numeric field `value`, usually in a measurement named after the unit (`km`, `%`, `L`, …) with the `entity_id` tag set to the entity ID without its domain
- Odometer and level entities should be cumulative distance and current level (not daily counters)
- A read-only InfluxDB user is sufficient; TourMetry never writes to InfluxDB
- Sparse tracker updates are tolerated; a long gap can result in separate legs that you can merge in the panel

### Changing the connection later

Use **Reconfigure** on the TourMetry integration entry to change the InfluxDB URL or credentials. Configured vehicles are kept. Leave the password field empty to keep the stored password.

### Upgrading from 0.0.x

Versions before 0.1.0 did not store any InfluxDB settings. After updating, remove the old TourMetry integration entry under **Settings → Devices & services** and add TourMetry again. The sidebar panel and brand images stay the same.

TourMetry never writes to InfluxDB. All raw trip data stays in your Home Assistant / InfluxDB installation. No telemetry is collected.

## Development

### Prerequisites

- Home Assistant 2026.6.0 or newer (for running the integration)
- Python 3.13+ for local tests and linting (CI uses Python 3.14)
- Node.js 22+ and npm for the frontend

### Frontend

```bash
cd frontend
npm ci
npm run dev        # local browser preview of the panel
npm run typecheck
npm run build      # writes custom_components/tourmetry/frontend/dist/tourmetry-panel.js
```

The built bundle is committed because HACS installs from the repository without a build step.

### Python tests and linting

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements_test.txt -r requirements_lint.txt
ruff check .
ruff format . --check
pytest
```

The tests in `tests/` run without a full Home Assistant installation. CI additionally runs `hassfest`, HACS validation and real Home Assistant integration tests.

### Real Home Assistant integration tests

`tests_ha/` runs config and subentry flows, trip sync/merge/split API calls and storage persistence against a real Home Assistant core. The test plugin currently targets Home Assistant 2026.10.x and needs Python 3.14:

```bash
python3.14 -m venv .venv-ha
# Windows: .venv-ha\Scripts\activate
# Linux/macOS: source .venv-ha/bin/activate
pip install -r requirements_ha_test.txt
pytest tests_ha
```

On Linux CI this runs unchanged. On Windows the Home Assistant test plugin needs a POSIX environment; WSL or Linux is recommended for `tests_ha`.

## Repository layout

```text
custom_components/tourmetry/   Home Assistant integration (Python, panel assets, brand images)
frontend/                      Lit + TypeScript + Vite source for the sidebar panel
docs/assets/                   Brand sources and GitHub avatar/social-preview images
tests/                         Fast unit tests with lightweight Home Assistant stubs
tests_ha/                      Integration tests against a real Home Assistant core
.github/workflows/ci.yml       Lint, unit tests, HA tests, frontend, hassfest, HACS validation
hacs.json                      HACS metadata
```

## Privacy and security

- Never commit InfluxDB credentials, Home Assistant secrets or real trip/location data.
- Use a read-only InfluxDB user for TourMetry.
- Report security issues privately as described in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © 2026 TourMetry contributors.

Map data and map matching providers will be credited in the app when they are integrated. OpenStreetMap data is © OpenStreetMap contributors.
