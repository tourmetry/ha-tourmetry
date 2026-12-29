# Contributing to TourMetry

Thanks for helping improve TourMetry! Issues and pull requests are welcome.

## Before you start

- For larger changes, open an issue first so we can agree on the approach.
- Never include real location data, vehicle identifiers, InfluxDB credentials or Home Assistant secrets in issues, tests or fixtures. Use synthetic tracks and anonymised samples.
- By contributing, you agree that your contributions are licensed under the MIT License.

## Development setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements_test.txt -r requirements_lint.txt
```

```bash
cd frontend
npm ci
```

## Checks before a pull request

```bash
ruff check .
ruff format . --check
pytest
```

```bash
cd frontend
npm run typecheck
npm run build
```

Commit the rebuilt `custom_components/tourmetry/frontend/dist/tourmetry-panel.js` whenever frontend source changes. CI verifies that the committed bundle matches the source.

## Commit and branch conventions

- Use short-lived feature branches and pull requests against `main`.
- Write commits in the imperative mood, e.g. `feat: add InfluxDB connection test`.
- Keep changes focused and update `CHANGELOG.md` under `[Unreleased]` for user-visible changes.

## Code style

- Python: Ruff formatting and linting (line length 88).
- TypeScript/Lit: strict TypeScript, 2-space indentation, no unnecessary runtime dependencies.
- User-facing text must be available in English and German.
