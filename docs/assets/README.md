# TourMetry brand assets

This folder contains the source SVGs and the images used for TourMetry's public GitHub presence. The files shipped to Home Assistant live in [`custom_components/tourmetry/brand`](../../custom_components/tourmetry/brand).

## Files

| File | Purpose |
| --- | --- |
| `brand-mark.svg` | Source of the rounded-square TourMetry mark |
| `brand-logo-light.svg` | Logo source for light backgrounds |
| `brand-logo-dark.svg` | Logo source for dark backgrounds |
| `github-avatar.svg` | Full-bleed avatar source with a safe area for GitHub's circular crop |
| `github-social-preview.svg` | 1280×640 repository social preview source |
| `github-avatar.png` | Ready-to-upload GitHub organization avatar (1024×1024) |
| `github-social-preview.png` | Ready-to-upload repository social preview (1280×640) |

## GitHub setup

- **Organization avatar:** GitHub → organization **tourmetry** → Settings → Profile → upload `github-avatar.png`.
- **Repository social preview:** Repository → Settings → General → Social preview → upload `github-social-preview.png`.

GitHub has no separate repository icon; repositories owned by the organization use the organization avatar.

## Home Assistant and Marketplace

The files in `custom_components/tourmetry/brand/` follow the Home Assistant brand image rules:

| File | Size | Background |
| --- | --- | --- |
| `icon.png` | 256×256 | transparent |
| `icon@2x.png` | 512×512 | transparent |
| `logo.png` | 512×128 | transparent, for light backgrounds |
| `logo@2x.png` | 1024×256 | transparent, for light backgrounds |
| `dark_logo.png` | 512×128 | transparent, for dark backgrounds |
| `dark_logo@2x.png` | 1024×256 | transparent, for dark backgrounds |

Home Assistant 2026.3+ serves these local brand images automatically. The Marketplace picks them up from the latest release.

## Colours

- Teal: `#0f9f8f`
- Blue: `#2f6fed`
- Text on light: `#1f2933`
- Text on dark: `#f5f8fc`

The brand assets are part of this repository and available under the same MIT license.
