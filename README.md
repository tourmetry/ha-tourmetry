<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/tourmetry/brand/dark_logo@2x.png">
    <img src="custom_components/tourmetry/brand/logo@2x.png" alt="TourMetry" width="440">
  </picture>
</p>

**TourMetry** is a Home Assistant custom integration that turns vehicle location history from InfluxDB into a clear trip log: routes on a map, duration, distance and average consumption for electric, combustion and plug-in hybrid vehicles.

> **Status: M0 – foundation.** The integration skeleton, sidebar panel and CI are in place. InfluxDB connection, trip detection and metrics follow in M1–M3. Do not use this version for production trip logging yet.

## Planned features

- Sidebar panel for desktop and the Home Assistant Companion App
- Read-only InfluxDB 1.x integration (2.x/3.x adapters later)
- Multiple vehicles per installation: EV, ICE and PHEV
- Automatic trip detection from device tracker history
- MapLibre map with optional road map matching (self-hosted Valhalla/OSRM or an external provider)
- Distance, total/driving duration and average consumption with transparent data sources
- Merge adjacent legs into one journey, e.g. when a longer trip includes a charging or refuelling stop
- German and English UI; metric and imperial display units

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

M0 only registers the integration and the placeholder panel. InfluxDB credentials, vehicle profiles and entity mappings will be configured through the Home Assistant config flow in M1.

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
npm run dev        # local browser preview of the panel placeholder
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

The M0 tests run without a full Home Assistant installation. CI additionally runs `hassfest` and HACS validation.

## Repository layout

```text
custom_components/tourmetry/   Home Assistant integration (Python, built panel assets, brand images)
frontend/                      Lit + TypeScript + Vite source for the sidebar panel
docs/assets/                   Brand sources and GitHub avatar/social-preview images
tests/                         Unit tests for bootstrap, config flow and repository metadata
.github/workflows/ci.yml       Lint, tests, frontend build, hassfest and HACS validation
hacs.json                      HACS metadata
```

## Privacy and security

- Never commit InfluxDB credentials, Home Assistant secrets or real trip/location data.
- Use a read-only InfluxDB user for TourMetry.
- Report security issues privately as described in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © 2026 TourMetry contributors.

Map data and map matching providers will be credited in the app when they are integrated. OpenStreetMap data is © OpenStreetMap contributors.
