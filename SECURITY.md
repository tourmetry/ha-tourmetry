# Security Policy

TourMetry handles sensitive data: vehicle locations, trip history and InfluxDB access credentials. Please help keep users safe.

## Reporting a vulnerability

Do not open a public issue for security problems.

Use GitHub's private vulnerability reporting:

1. Open the repository's **Security** tab.
2. Choose **Report a vulnerability**.
3. Describe the affected version, impact and reproduction steps.

Please allow time for a fix before public disclosure. We will credit reporters unless you prefer to stay anonymous.

## Scope and handling of secrets

- InfluxDB credentials belong in the Home Assistant config entry and must never be sent to the browser or written to logs.
- Use a read-only InfluxDB user. TourMetry does not need write access.
- Real trip data, credentials, tokens and `.env` files must never be committed to this repository.
- Map matching is disabled by default and contacts only the self-hosted Valhalla or OSRM base URL configured by the user. Coordinates are sent only after explicit configuration and a manual or configured on-open match request.
- Map matching Basic Auth credentials belong in the Home Assistant config entry options and are never returned by the settings or journey APIs or written to logs. Credentials must not be embedded in the base URL.
- TLS certificate verification is enabled by default. Disabling it is an explicit user choice for a trusted local instance only.
- Cached match results and raw GPS tracks stay in Home Assistant local storage; TourMetry includes no cloud map-matching provider and no telemetry.
