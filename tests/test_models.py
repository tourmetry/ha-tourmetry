"""Tests for TourMetry data models."""

from __future__ import annotations

import pytest

from custom_components.tourmetry.const import (
    CONF_DATABASE,
    CONF_PASSWORD,
    CONF_URL,
    CONF_USERNAME,
    CONF_VERIFY_SSL,
    DEFAULT_DATABASE,
    ROLE_ODOMETER,
)
from custom_components.tourmetry.models import (
    EntityBinding,
    InfluxConfig,
    InvalidInfluxUrl,
    normalize_influx_url,
)


def test_normalize_influx_url() -> None:
    assert normalize_influx_url(" http://influx.local:8086/ ") == (
        "http://influx.local:8086"
    )
    assert normalize_influx_url("https://example.com/influx/") == (
        "https://example.com/influx"
    )


@pytest.mark.parametrize(
    "url",
    [
        "",
        "influx.local:8086",
        "ftp://influx.local",
        "http://user:secret@influx.local:8086",
        "http://influx.local:8086?db=homeassistant",
        "http://influx.local:8086/#fragment",
        "http://influx.local:notaport",
    ],
)
def test_normalize_influx_url_rejects_invalid_values(url: str) -> None:
    with pytest.raises(InvalidInfluxUrl):
        normalize_influx_url(url)


def test_influx_config_round_trip() -> None:
    config = InfluxConfig.from_mapping(
        {
            CONF_URL: "http://influx.local:8086/",
            CONF_DATABASE: "",
            CONF_USERNAME: "road",
            CONF_PASSWORD: "secret",
            CONF_VERIFY_SSL: False,
        }
    )

    assert config.url == "http://influx.local:8086"
    assert config.database == DEFAULT_DATABASE
    assert config.username == "road"
    assert config.password == "secret"
    assert config.verify_ssl is False
    assert InfluxConfig.from_mapping(config.as_dict()) == config


def test_influx_config_defaults_optional_fields() -> None:
    config = InfluxConfig.from_mapping(
        {CONF_URL: "http://influx.local:8086", CONF_DATABASE: "homeassistant"}
    )

    assert config.username == ""
    assert config.password == ""
    assert config.verify_ssl is True


def test_entity_binding_round_trip() -> None:
    binding = EntityBinding.create(
        role=ROLE_ODOMETER,
        entity_id="sensor.car_odometer",
        measurement="km",
        fields=("value",),
        unit="km",
    )

    assert binding.domain == "sensor"
    assert binding.object_id == "car_odometer"
    assert EntityBinding.from_dict(binding.as_dict()) == binding
