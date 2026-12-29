"""Tests for the TourMetry config flow."""

from __future__ import annotations

import asyncio

from custom_components.tourmetry.config_flow import TourmetryConfigFlow
from custom_components.tourmetry.const import BRAND_NAME, DOMAIN


def test_config_flow_creates_single_entry() -> None:
    flow = TourmetryConfigFlow()

    assert flow.domain == DOMAIN
    assert flow.VERSION == 1

    result = asyncio.run(flow.async_step_user())

    assert result == {
        "type": "create_entry",
        "title": BRAND_NAME,
        "data": {},
    }


def test_config_flow_aborts_when_already_configured() -> None:
    flow = TourmetryConfigFlow()
    flow._entries.append(object())

    result = asyncio.run(flow.async_step_user())

    assert result == {"type": "abort", "reason": "single_instance_allowed"}
