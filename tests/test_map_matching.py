"""Tests for map matching providers, validation and settings."""

from __future__ import annotations

import asyncio
import base64
import json
from typing import Any

import aiohttp
import pytest

from custom_components.tourmetry.const import (
    CONF_MATCHING_ENABLED,
    CONF_MATCHING_PASSWORD,
    CONF_MATCHING_PROVIDER,
    CONF_MATCHING_TRIGGER,
    CONF_MATCHING_URL,
    CONF_MATCHING_USERNAME,
    CONF_MATCHING_VERIFY_SSL,
    MATCHING_PROVIDER_OSRM,
    MATCHING_PROVIDER_VALHALLA,
)
from custom_components.tourmetry.map_matching import (
    InvalidMatchingUrl,
    MapMatcher,
    MapMatchingError,
    MatchingConfig,
    MatchResult,
    _haversine_m,
    _path_distance_m,
    _validate_match_result,
    bearing_degrees,
    build_matching_chunks,
    build_waypoint_chunks,
    decode_polyline,
    densify_points,
    downsample_points,
    endpoint_drift_tolerance_m,
    matching_config_signature,
    normalize_matching_url,
    resolve_matching_settings,
    track_fingerprint,
)


def _encode_value(value: int) -> str:
    value = ~(value << 1) if value < 0 else value << 1
    chunks: list[str] = []
    while value >= 0x20:
        chunks.append(chr((0x20 | (value & 0x1F)) + 63))
        value >>= 5
    chunks.append(chr(value + 63))
    return "".join(chunks)


def _encode_polyline(points: list[tuple[float, float]], precision: int = 6) -> str:
    factor = 10**precision
    previous_lat = 0
    previous_lon = 0
    chunks: list[str] = []
    for latitude, longitude in points:
        lat = round(latitude * factor)
        lon = round(longitude * factor)
        chunks.append(_encode_value(lat - previous_lat))
        chunks.append(_encode_value(lon - previous_lon))
        previous_lat = lat
        previous_lon = lon
    return "".join(chunks)


class FakeResponse:
    def __init__(self, status: int, body: Any) -> None:
        self.status = status
        self._body = body if isinstance(body, str) else json.dumps(body)

    async def text(self) -> str:
        return self._body

    async def __aenter__(self) -> FakeResponse:
        return self

    async def __aexit__(self, *args: Any) -> None:
        return None


class FakeSession:
    def __init__(
        self,
        *,
        status: int = 200,
        body: Any = None,
        error: Exception | None = None,
    ) -> None:
        self.status = status
        self.body = body if body is not None else {}
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> FakeResponse:
        self.calls.append(
            {
                "method": method,
                "url": url,
                "params": params,
                "json": json,
                "headers": headers,
            }
        )
        if self.error is not None:
            raise self.error
        return FakeResponse(self.status, self.body)


RAW_POINTS = [(50.0, 9.0), (50.005, 9.005), (50.01, 9.01)]


def _valhalla_config(**overrides: Any) -> MatchingConfig:
    data: dict[str, Any] = {
        "enabled": True,
        "provider": MATCHING_PROVIDER_VALHALLA,
        "url": "https://valhalla.example.test",
        "username": "tourmetry",
        "password": "secret",
    }
    data.update(overrides)
    return MatchingConfig(**data)


def _osrm_config(**overrides: Any) -> MatchingConfig:
    data: dict[str, Any] = {
        "enabled": True,
        "provider": MATCHING_PROVIDER_OSRM,
        "url": "https://osrm.example.test",
    }
    data.update(overrides)
    return MatchingConfig(**data)


def test_normalize_matching_url() -> None:
    assert (
        normalize_matching_url("https://valhalla.example.test/prefix/")
        == "https://valhalla.example.test/prefix"
    )
    for invalid in (
        "",
        "valhalla.example.test",
        "ftp://valhalla.example.test",
        "https://user:pass@valhalla.example.test",
        "https://valhalla.example.test/?x=1",
        "https://valhalla.example.test/#fragment",
        "https://valhalla.example.test/a b",
    ):
        with pytest.raises(InvalidMatchingUrl):
            normalize_matching_url(invalid)


def test_matching_config_and_public_settings_never_expose_secrets() -> None:
    options = {
        CONF_MATCHING_ENABLED: True,
        CONF_MATCHING_PROVIDER: MATCHING_PROVIDER_OSRM,
        CONF_MATCHING_URL: "https://valhalla.example.test/",
        CONF_MATCHING_USERNAME: "tourmetry",
        CONF_MATCHING_PASSWORD: "super-secret-password",
        CONF_MATCHING_VERIFY_SSL: False,
        CONF_MATCHING_TRIGGER: "on_open",
    }
    config = MatchingConfig.from_options(options)
    assert config.url == "https://valhalla.example.test"
    assert config.verify_ssl is False
    assert config.active is True

    public = resolve_matching_settings(options)
    assert public == {
        "enabled": True,
        "configured": True,
        "provider": "osrm",
        "trigger": "on_open",
    }
    assert "super-secret-password" not in str(public)
    assert "valhalla.example.test" not in str(public)
    assert "tourmetry" not in str(public)

    defaults = MatchingConfig.from_options({})
    assert defaults.enabled is False
    assert defaults.configured is False
    assert defaults.active is False
    assert defaults.provider == "valhalla"
    assert defaults.trigger == "manual"
    assert defaults.verify_ssl is True

    invalid = MatchingConfig.from_options(
        {CONF_MATCHING_ENABLED: True, CONF_MATCHING_URL: "not a url"}
    )
    assert invalid.configured is False
    assert invalid.active is False


def test_track_fingerprint_and_signature_are_stable() -> None:
    first = [["2026-12-27T08:00:00+00:00", 50.0, 9.0]]
    second = [["2026-12-27T08:00:00+00:00", 50.01, 9.0]]
    assert track_fingerprint(first) == track_fingerprint(list(first))
    assert track_fingerprint(first) != track_fingerprint(second)

    config = _valhalla_config(password="first")
    same_signature = _valhalla_config(password="second")
    assert matching_config_signature(config) == matching_config_signature(
        same_signature
    )
    assert matching_config_signature(config) != matching_config_signature(
        _valhalla_config(url="https://other.example.test")
    )


def test_downsample_and_polyline() -> None:
    points = [(50.0 + index * 0.0001, 9.0) for index in range(250)]
    sampled = downsample_points(points, max_points=100)
    assert len(sampled) == 100
    assert sampled[0] == points[0]
    assert sampled[-1] == points[-1]
    assert len(downsample_points(points[:10], max_points=100)) == 10

    encoded = _encode_polyline([(50.0, 9.0), (50.01, 9.02)])
    decoded = decode_polyline(encoded, precision=6)
    assert decoded[0] == pytest.approx((50.0, 9.0), abs=1e-6)
    assert decoded[-1] == pytest.approx((50.01, 9.02), abs=1e-6)


def test_valhalla_match_request_auth_and_polyline_parsing() -> None:
    encoded = _encode_polyline([(50.0, 9.0), (50.005, 9.005), (50.01, 9.01)])
    session = FakeSession(
        body={
            "trip": {
                "legs": [
                    {
                        "shape": encoded,
                        "summary": {"length": 1.5},
                    }
                ]
            }
        }
    )
    matcher = MapMatcher(_valhalla_config(), session)

    result = asyncio.run(matcher.async_match(RAW_POINTS))

    assert result.provider == "valhalla"
    assert result.distance_m == pytest.approx(1500.0)
    assert result.geometry[0] == pytest.approx((50.0, 9.0), abs=1e-6)
    assert result.geometry[-1] == pytest.approx((50.01, 9.01), abs=1e-6)

    call = session.calls[0]
    assert call["method"] == "POST"
    assert call["url"] == "https://valhalla.example.test/trace_route"
    assert call["json"]["costing"] == "auto"
    assert call["json"]["shape_match"] == "map_snap"
    assert call["json"]["shape"][0] == {"lat": 50.0, "lon": 9.0}
    assert call["headers"]["Content-Type"] == "application/json"
    expected = base64.b64encode(b"tourmetry:secret").decode("ascii")
    assert call["headers"]["Authorization"] == f"Basic {expected}"
    assert "secret" not in str(result).lower()


def test_osrm_match_request_and_geojson_parsing() -> None:
    session = FakeSession(
        body={
            "code": "Ok",
            "matchings": [
                {
                    "distance": 1500.0,
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [
                            [9.0, 50.0],
                            [9.005, 50.005],
                            [9.01, 50.01],
                        ],
                    },
                }
            ],
        }
    )
    matcher = MapMatcher(_osrm_config(), session)

    result = asyncio.run(matcher.async_match(RAW_POINTS))

    assert result.provider == "osrm"
    assert result.distance_m == pytest.approx(1500.0)
    assert result.geometry[0] == (50.0, 9.0)
    assert result.geometry[-1] == (50.01, 9.01)

    call = session.calls[0]
    assert call["method"] == "GET"
    assert call["url"] == (
        "https://osrm.example.test/match/v1/driving/"
        "9.000000,50.000000;9.005000,50.005000;9.010000,50.010000"
    )
    assert call["params"] == {
        "geometries": "geojson",
        "overview": "full",
        "steps": "false",
        "annotations": "false",
        "tidy": "true",
        "gaps": "ignore",
    }
    assert "Authorization" not in call["headers"]


def test_matching_error_mapping() -> None:
    matcher = MapMatcher(_valhalla_config(), FakeSession(status=401, body={}))
    with pytest.raises(MapMatchingError) as auth:
        asyncio.run(matcher.async_match(RAW_POINTS))
    assert auth.value.code == "auth_failed"
    assert auth.value.fatal is True
    assert "secret" not in str(auth.value).lower()

    matcher = MapMatcher(_valhalla_config(), FakeSession(status=429, body={}))
    with pytest.raises(MapMatchingError) as rate:
        asyncio.run(matcher.async_match(RAW_POINTS))
    assert rate.value.code == "rate_limited"

    matcher = MapMatcher(_valhalla_config(), FakeSession(status=200, body="oops"))
    with pytest.raises(MapMatchingError) as invalid:
        asyncio.run(matcher.async_match(RAW_POINTS))
    assert invalid.value.code == "invalid_response"

    matcher = MapMatcher(
        _valhalla_config(), FakeSession(error=aiohttp.ClientConnectionError())
    )
    with pytest.raises(MapMatchingError) as connection:
        asyncio.run(matcher.async_match(RAW_POINTS))
    assert connection.value.code == "connection_failed"

    matcher = MapMatcher(_valhalla_config(), FakeSession(error=TimeoutError()))
    with pytest.raises(MapMatchingError) as timeout:
        asyncio.run(matcher.async_match(RAW_POINTS))
    assert timeout.value.code == "timeout"

    matcher = MapMatcher(
        _osrm_config(),
        FakeSession(body={"code": "NoMatch", "message": "no match"}),
    )
    with pytest.raises(MapMatchingError) as no_match:
        asyncio.run(matcher.async_match(RAW_POINTS))
    assert no_match.value.code == "provider_error"


def test_inactive_or_short_tracks_do_not_call_provider() -> None:
    session = FakeSession()
    matcher = MapMatcher(
        MatchingConfig(enabled=False, url="https://valhalla.example.test"),
        session,
    )
    with pytest.raises(MapMatchingError) as inactive:
        asyncio.run(matcher.async_match(RAW_POINTS))
    assert inactive.value.code == "matching_not_configured"

    matcher = MapMatcher(_valhalla_config(), session)
    with pytest.raises(MapMatchingError) as short:
        asyncio.run(matcher.async_match([(50.0, 9.0)]))
    assert short.value.code == "insufficient_track"
    assert session.calls == []


def test_plausibility_validation() -> None:
    raw = [(50.0, 9.0), (50.01, 9.0)]
    geometry = ((50.0, 9.0), (50.01, 9.0))

    _validate_match_result(MatchResult(geometry, 1200.0, "valhalla"), raw)

    with pytest.raises(MapMatchingError) as endpoint:
        _validate_match_result(
            MatchResult(((50.0, 9.0), (50.08, 9.0)), 1200.0, "valhalla"),
            raw,
        )
    assert endpoint.value.code == "implausible_result"

    with pytest.raises(MapMatchingError) as ratio:
        _validate_match_result(MatchResult(geometry, 20000.0, "valhalla"), raw)
    assert ratio.value.code == "implausible_result"

    with pytest.raises(MapMatchingError) as geometry_ratio:
        _validate_match_result(
            MatchResult(
                ((50.0, 9.0), (50.001, 9.0), (50.01, 9.0)),
                5000.0,
                "valhalla",
            ),
            raw,
        )
    assert geometry_ratio.value.code == "implausible_result"


def test_endpoint_drift_tolerance_scales_with_route_length() -> None:
    assert endpoint_drift_tolerance_m(6000.0) == 2000.0
    assert endpoint_drift_tolerance_m(164000.0) == pytest.approx(4100.0)
    assert endpoint_drift_tolerance_m(196000.0) == pytest.approx(4900.0)
    assert endpoint_drift_tolerance_m(400000.0) == 5000.0


def test_long_route_accepts_stale_endpoint_jump_within_scaled_tolerance() -> None:
    raw = [(50.0, 9.0), (51.0, 9.0)]
    # Raw end jumps about 2.45 km north of the road-matched endpoint, as happens
    # when a tracker reports a stale position and then updates at the stop.
    result = MatchResult(
        geometry=((50.0, 9.0), (51.022, 9.0)),
        distance_m=114000.0,
        provider="valhalla",
    )

    _validate_match_result(result, raw)


def test_short_route_rejects_endpoint_jump_with_details() -> None:
    raw = [(50.0, 9.0), (50.03, 9.0)]
    result = MatchResult(
        geometry=((50.0, 9.0), (50.03, 9.0), (50.052, 9.0)),
        distance_m=5800.0,
        provider="valhalla",
    )

    with pytest.raises(MapMatchingError) as err:
        _validate_match_result(result, raw)

    assert err.value.code == "implausible_result"
    assert err.value.details["check"] == "endpoint_drift"
    assert err.value.details["tolerance_m"] == 2000.0
    assert err.value.details["end_drift_m"] == pytest.approx(2446.0, abs=2.0)
    assert err.value.details["raw_distance_m"] == pytest.approx(3336.0, abs=2.0)
    assert err.value.details["matched_distance_m"] == 5800.0
    assert err.value.details["raw_points"] == 2
    assert err.value.details["geometry_points"] == 3
    serialized = str(err.value.details)
    assert "password" not in serialized.lower()
    assert "http" not in serialized.lower()


def test_implausible_details_name_distance_mismatches() -> None:
    raw = [(50.0, 9.0), (50.01, 9.0)]
    with pytest.raises(MapMatchingError) as geometry_error:
        _validate_match_result(
            MatchResult(
                geometry=((50.0, 9.0), (50.01, 9.0)),
                distance_m=8000,
                provider="valhalla",
            ),
            raw,
        )
    assert geometry_error.value.details["check"] == "geometry_distance_mismatch"
    assert geometry_error.value.details["matched_distance_m"] == 8000.0
    assert geometry_error.value.details["geometry_distance_m"] < 1200.0

    raw = [(50.0, 9.0), (50.01, 9.0)]
    with pytest.raises(MapMatchingError) as raw_error:
        _validate_match_result(
            MatchResult(
                geometry=((50.0, 9.0), (50.045, 9.0)),
                distance_m=5000,
                provider="valhalla",
            ),
            raw,
        )
    assert raw_error.value.details["check"] == "raw_distance_mismatch"
    assert raw_error.value.details["matched_distance_m"] == 5000.0
    assert raw_error.value.details["raw_distance_m"] < 1200.0


def test_valhalla_combines_discontinuity_paths_from_alternates() -> None:
    first_path = [(50.0, 9.0), (50.005, 9.0), (50.01, 9.0)]
    second_path = [(50.04, 9.0), (50.045, 9.0), (50.05, 9.0)]
    payload = {
        "trip": {
            "legs": [
                {
                    "shape": _encode_polyline(first_path),
                    "summary": {"length": 1.112},
                }
            ]
        },
        "alternates": [
            {
                "trip": {
                    "legs": [
                        {
                            "shape": _encode_polyline(second_path),
                            "summary": {"length": 1.112},
                        }
                    ]
                }
            }
        ],
    }
    matcher = MapMatcher(_valhalla_config(), FakeSession(body=payload))

    result = matcher._parse_valhalla(payload)  # noqa: SLF001

    assert result.provider == "valhalla"
    assert result.path_count == 2
    assert result.distance_m == pytest.approx(2224.0, abs=5.0)
    assert result.path_distance_m == pytest.approx(2224.0, abs=5.0)
    assert result.geometry[0] == pytest.approx((50.0, 9.0), abs=1e-6)
    assert result.geometry[-1] == pytest.approx((50.05, 9.0), abs=1e-6)
    assert len(result.geometry) >= 4
    # The straight gap between both paths must not count as matched geometry.
    full_geometry_distance = _path_distance_m(result.geometry)
    assert full_geometry_distance > result.distance_m * 2


class ValhallaEchoSession:
    """Fake Valhalla session returning the exact requested shape as route."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> FakeResponse:
        self.calls.append(
            {
                "method": method,
                "url": url,
                "params": params,
                "json": json,
                "headers": headers,
            }
        )
        points = [(item["lat"], item["lon"]) for item in (json or {}).get("shape", [])]
        length_km = _path_distance_m(points) / 1000.0
        body = {
            "trip": {
                "legs": [
                    {
                        "shape": _encode_polyline(points),
                        "summary": {"length": length_km},
                    }
                ]
            }
        }
        return FakeResponse(200, body)


def test_densify_and_chunks_for_sparse_long_tracks() -> None:
    # Short segments are already below the breakage spacing and stay unchanged.
    assert densify_points(RAW_POINTS) == RAW_POINTS

    sparse = [(50.0, 9.0), (50.0, 9.04)]
    dense = densify_points(sparse, max_segment_m=1000.0)
    assert dense[0] == sparse[0]
    assert dense[-1] == sparse[-1]
    assert len(dense) == 4
    for first, second in zip(dense, dense[1:], strict=False):
        assert _haversine_m(first, second) <= 1000.0
    assert dense[1] == pytest.approx((50.0, 9.013333333333334))

    raw = [(50.0 + index * 0.02, 9.0) for index in range(51)]
    chunks = build_matching_chunks(raw)
    assert len(chunks) == 2
    assert all(2 <= len(chunk) <= 100 for chunk in chunks)
    assert chunks[0][0] == raw[0]
    assert chunks[0][-1] == chunks[1][0]
    assert chunks[-1][-1] == raw[-1]
    for chunk in chunks:
        for first, second in zip(chunk, chunk[1:], strict=False):
            assert _haversine_m(first, second) <= 1000.0


def test_valhalla_long_track_is_split_into_requests_and_combined() -> None:
    raw = [(50.0 + index * 0.02, 9.0) for index in range(51)]
    session = ValhallaEchoSession()
    matcher = MapMatcher(_valhalla_config(), session)

    result = asyncio.run(matcher.async_match(raw))

    assert len(session.calls) == 2
    sent_shapes = [call["json"]["shape"] for call in session.calls]
    assert all(2 <= len(shape) <= 100 for shape in sent_shapes)
    assert sent_shapes[0][-1] == sent_shapes[1][0]
    assert sent_shapes[0][0] == {"lat": raw[0][0], "lon": raw[0][1]}
    assert sent_shapes[1][-1] == {"lat": raw[-1][0], "lon": raw[-1][1]}
    assert result.source == "trace_route"
    assert result.path_count == 2
    assert result.distance_m == pytest.approx(_path_distance_m(raw), rel=0.01)
    assert result.path_distance_m == pytest.approx(_path_distance_m(raw), rel=0.01)
    assert result.geometry[0] == pytest.approx(raw[0], abs=1e-5)
    assert result.geometry[-1] == pytest.approx(raw[-1], abs=1e-5)


class ValhallaFallbackSession:
    """Return a tiny trace fragment, but full routes for /route fallback."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> FakeResponse:
        self.calls.append(
            {
                "method": method,
                "url": url,
                "params": params,
                "json": json,
                "headers": headers,
            }
        )
        if url.endswith("/trace_route"):
            body = {
                "trip": {
                    "legs": [
                        {
                            "shape": _encode_polyline([(50.0, 9.0), (50.002, 9.0)]),
                            "summary": {"length": 0.22},
                        }
                    ]
                }
            }
            return FakeResponse(200, body)
        if url.endswith("/route"):
            points = [
                (item["lat"], item["lon"]) for item in (json or {}).get("locations", [])
            ]
            length_km = _path_distance_m(points) / 1000.0
            body = {
                "trip": {
                    "legs": [
                        {
                            "shape": _encode_polyline(points),
                            "summary": {"length": length_km},
                        }
                    ]
                }
            }
            return FakeResponse(200, body)
        return FakeResponse(404, {})


class OsrmFallbackSession:
    """Return a tiny /match fragment, but full routes for /route fallback."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> FakeResponse:
        self.calls.append(
            {
                "method": method,
                "url": url,
                "params": params,
                "json": json,
                "headers": headers,
            }
        )
        if "/match/v1/driving/" in url:
            body = {
                "code": "Ok",
                "matchings": [
                    {
                        "distance": 200.0,
                        "geometry": {
                            "type": "LineString",
                            "coordinates": [[9.0, 50.0], [9.002, 50.0]],
                        },
                    }
                ],
            }
            return FakeResponse(200, body)
        if "/route/v1/driving/" in url:
            coordinate_text = url.rsplit("/", 1)[-1]
            pairs = [item.split(",") for item in coordinate_text.split(";")]
            coordinates = [[float(lon), float(lat)] for lon, lat in pairs]
            points = [(latitude, longitude) for longitude, latitude in coordinates]
            body = {
                "code": "Ok",
                "routes": [
                    {
                        "distance": _path_distance_m(points),
                        "geometry": {
                            "type": "LineString",
                            "coordinates": coordinates,
                        },
                    }
                ],
            }
            return FakeResponse(200, body)
        return FakeResponse(404, {})


def test_route_fallback_uses_waypoint_chunks_for_sparse_valhalla_track() -> None:
    raw = [(50.0 + index * 0.004, 9.0) for index in range(41)]
    waypoint_chunks = build_waypoint_chunks(raw)
    assert len(waypoint_chunks) == 3
    assert all(2 <= len(chunk) <= 20 for chunk in waypoint_chunks)
    assert waypoint_chunks[0][-1] == waypoint_chunks[1][0]
    assert all(waypoint.heading == 0 for chunk in waypoint_chunks for waypoint in chunk)

    session = ValhallaFallbackSession()
    matcher = MapMatcher(_valhalla_config(), session)

    result = asyncio.run(matcher.async_match(raw))

    calls = session.calls
    assert len(calls) == 4
    assert calls[0]["url"].endswith("/trace_route")
    route_calls = calls[1:]
    assert all(call["url"].endswith("/route") for call in route_calls)
    assert all(2 <= len(call["json"]["locations"]) <= 20 for call in route_calls)
    assert (
        route_calls[0]["json"]["locations"][-1]
        == route_calls[1]["json"]["locations"][0]
    )
    first_locations = route_calls[0]["json"]["locations"]
    assert first_locations[0]["type"] == "break"
    assert first_locations[-1]["type"] == "break"
    assert all(location["type"] == "through" for location in first_locations[1:-1])
    assert all(
        location["heading"] == 0 and location["heading_tolerance"] == 90
        for location in first_locations
    )
    assert result.provider == "valhalla"
    assert result.source == "route_fallback"
    assert result.path_count == 3
    assert result.distance_m == pytest.approx(_path_distance_m(raw), rel=0.01)
    assert result.geometry[0] == pytest.approx(raw[0], abs=1e-5)
    assert result.geometry[-1] == pytest.approx(raw[-1], abs=1e-5)


def test_route_fallback_is_not_used_for_auth_errors() -> None:
    session = FakeSession(status=401, body={})
    matcher = MapMatcher(_valhalla_config(), session)

    with pytest.raises(MapMatchingError) as err:
        asyncio.run(matcher.async_match(RAW_POINTS))

    assert err.value.code == "auth_failed"
    assert err.value.details["source"] == "trace_route"
    assert len(session.calls) == 1
    assert session.calls[0]["url"].endswith("/trace_route")


def test_route_fallback_for_osrm_uses_route_endpoint_and_combines_chunks() -> None:
    raw = [(50.0 + index * 0.004, 9.0) for index in range(41)]
    session = OsrmFallbackSession()
    matcher = MapMatcher(_osrm_config(), session)

    result = asyncio.run(matcher.async_match(raw))

    calls = session.calls
    assert len(calls) == 4
    assert "/match/v1/driving/" in calls[0]["url"]
    route_calls = calls[1:]
    assert all("/route/v1/driving/" in call["url"] for call in route_calls)
    assert all(
        len(call["url"].rsplit("/", 1)[-1].split(";")) <= 20 for call in route_calls
    )
    for call in route_calls:
        coordinates = call["url"].rsplit("/", 1)[-1].split(";")
        bearings = call["params"]["bearings"].split(";")
        assert len(bearings) == len(coordinates)
        assert all(bearing == "0,90" for bearing in bearings)
    assert result.provider == "osrm"
    assert result.source == "route_fallback"
    assert result.path_count == 3
    assert result.distance_m == pytest.approx(_path_distance_m(raw), rel=0.05)
    assert result.geometry[0] == pytest.approx(raw[0], abs=1e-5)
    assert result.geometry[-1] == pytest.approx(raw[-1], abs=1e-5)


class DiscontinuousFallbackSession(ValhallaFallbackSession):
    """Return valid-looking but discontinuous trace paths to force fallback."""

    def request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> FakeResponse:
        if url.endswith("/trace_route"):
            self.calls.append(
                {
                    "method": method,
                    "url": url,
                    "params": params,
                    "json": json,
                    "headers": headers,
                }
            )
            first = [(50.0, 9.0), (50.01, 9.0)]
            second = [(50.04, 9.0), (50.05, 9.0)]
            body = {
                "trip": {
                    "legs": [
                        {
                            "shape": _encode_polyline(first),
                            "summary": {"length": 1.112},
                        }
                    ]
                },
                "alternates": [
                    {
                        "trip": {
                            "legs": [
                                {
                                    "shape": _encode_polyline(second),
                                    "summary": {"length": 1.112},
                                }
                            ]
                        }
                    }
                ],
            }
            return FakeResponse(200, body)
        return super().request(
            method,
            url,
            params=params,
            json=json,
            headers=headers,
        )


def test_fragmented_trace_route_result_forces_routing_fallback() -> None:
    raw = [(50.0, 9.0), (50.01, 9.0), (50.04, 9.0), (50.05, 9.0)]
    session = DiscontinuousFallbackSession()
    matcher = MapMatcher(_valhalla_config(), session)

    result = asyncio.run(matcher.async_match(raw))

    assert len(session.calls) == 2
    assert session.calls[0]["url"].endswith("/trace_route")
    assert session.calls[1]["url"].endswith("/route")
    assert len(session.calls[1]["json"]["locations"]) == 4
    assert result.source == "route_fallback"
    assert result.path_count == 1
    assert result.distance_m == pytest.approx(_path_distance_m(raw), rel=0.01)
    assert result.geometry[0] == pytest.approx(raw[0], abs=1e-5)
    assert result.geometry[-1] == pytest.approx(raw[-1], abs=1e-5)


def test_bearing_degrees_cardinal_directions() -> None:
    origin = (50.0, 9.0)
    assert bearing_degrees(origin, (50.01, 9.0)) == 0
    assert bearing_degrees(origin, (50.0, 9.01)) == 90
    assert bearing_degrees(origin, (49.99, 9.0)) == 180
    assert bearing_degrees(origin, (50.0, 8.99)) == 270
