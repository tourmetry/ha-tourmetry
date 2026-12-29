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
- External map matching providers receive coordinates only after explicit opt-in; this will be documented when the feature is implemented.
