# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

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
