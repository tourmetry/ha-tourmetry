"""Repository metadata and artifact tests for the M0 foundation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from custom_components.tourmetry.const import BRAND_NAME, DOMAIN, VERSION

ROOT = Path(__file__).resolve().parents[1]
INTEGRATION_DIR = ROOT / "custom_components" / DOMAIN


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _flatten_keys(value: Any, prefix: str = "") -> set[str]:
    if isinstance(value, dict):
        keys: set[str] = set()
        for key, child in value.items():
            child_prefix = f"{prefix}.{key}" if prefix else key
            keys.add(child_prefix)
            keys.update(_flatten_keys(child, child_prefix))
        return keys
    return set()


def test_manifest_metadata() -> None:
    manifest = _load_json(INTEGRATION_DIR / "manifest.json")

    assert manifest["domain"] == DOMAIN
    assert manifest["name"] == BRAND_NAME
    assert manifest["version"] == VERSION
    assert manifest["config_flow"] is True
    assert manifest["single_config_entry"] is True
    assert manifest["codeowners"] == ["@cebrox"]
    assert manifest["documentation"] == "https://github.com/tourmetry/ha-tourmetry"
    assert manifest["issue_tracker"] == (
        "https://github.com/tourmetry/ha-tourmetry/issues"
    )
    assert set(manifest["dependencies"]) == {"http", "frontend"}
    assert manifest["after_dependencies"] == ["panel_custom"]
    assert manifest["categories"] == [
        "vehicles_transport.cars_evs",
        "diy_makers.web_data_connectors",
    ]
    assert manifest["iot_class"] == "local_polling"


def test_versions_are_consistent() -> None:
    manifest = _load_json(INTEGRATION_DIR / "manifest.json")
    package = _load_json(ROOT / "frontend" / "package.json")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    assert manifest["version"] == VERSION
    assert package["version"] == VERSION
    assert f"[{VERSION}]" in changelog


def test_hacs_metadata() -> None:
    hacs = _load_json(ROOT / "hacs.json")

    assert hacs["name"] == BRAND_NAME
    assert hacs["homeassistant"]


def test_frontend_bundle_is_committed() -> None:
    bundle = INTEGRATION_DIR / "frontend" / "dist" / "tourmetry-panel.js"

    assert bundle.is_file()
    assert bundle.stat().st_size > 10_000
    content = bundle.read_text(encoding="utf-8")
    assert "tourmetry-panel" in content


def test_translations_have_matching_keys() -> None:
    translations = {
        language: _load_json(INTEGRATION_DIR / "translations" / f"{language}.json")
        for language in ("en", "de")
    }

    english_keys = _flatten_keys(translations["en"])
    assert english_keys == _flatten_keys(translations["de"])
    assert "config.abort.single_instance_allowed" in english_keys
    assert "config.step.user.title" in english_keys
    assert translations["de"]["config"]["abort"]["single_instance_allowed"]


def test_license_is_mit() -> None:
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")

    assert license_text.startswith("MIT License")
