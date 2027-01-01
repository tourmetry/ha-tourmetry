"""Self-hosted map matching providers and settings for TourMetry."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import aiohttp

from .const import (
    CONF_MATCHING_ENABLED,
    CONF_MATCHING_PASSWORD,
    CONF_MATCHING_PROVIDER,
    CONF_MATCHING_TRIGGER,
    CONF_MATCHING_URL,
    CONF_MATCHING_USERNAME,
    CONF_MATCHING_VERIFY_SSL,
    DEFAULT_MATCHING_PROVIDER,
    DEFAULT_MATCHING_TRIGGER,
    DEFAULT_MATCHING_VERIFY_SSL,
    MATCHING_ALGORITHM_VERSION,
    MATCHING_ENDPOINT_DRIFT_RATIO,
    MATCHING_MAX_ENDPOINT_DRIFT_CAP_M,
    MATCHING_MAX_ENDPOINT_DRIFT_M,
    MATCHING_MAX_GEOMETRY_DISTANCE_RATIO,
    MATCHING_MAX_POINTS,
    MATCHING_MAX_RAW_DISTANCE_RATIO,
    MATCHING_MAX_SEGMENT_M,
    MATCHING_MIN_GEOMETRY_DISTANCE_RATIO,
    MATCHING_MIN_RAW_DISTANCE_RATIO,
    MATCHING_PROVIDER_OSRM,
    MATCHING_PROVIDER_VALHALLA,
    MATCHING_PROVIDERS,
    MATCHING_REQUEST_TIMEOUT,
    MATCHING_ROUTE_MAX_LOCATIONS,
    MATCHING_TRIGGERS,
)

EARTH_RADIUS_M = 6371000.0


class InvalidMatchingUrl(ValueError):
    """Raised when the map matching base URL is invalid."""


class MapMatchingError(Exception):
    """A safe, categorized map matching failure."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        fatal: bool = False,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.fatal = fatal
        self.details = details or {}


def normalize_matching_url(raw_url: str) -> str:
    """Validate and normalize a self-hosted matching base URL."""
    url = raw_url.strip()
    if not url or any(char.isspace() for char in url):
        raise InvalidMatchingUrl("The URL must not be empty or contain whitespace")

    try:
        parts = urlsplit(url)
        _ = parts.port
    except ValueError as err:
        raise InvalidMatchingUrl("The URL contains an invalid port") from err

    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise InvalidMatchingUrl("The URL must start with http:// or https://")
    if parts.username is not None or parts.password is not None:
        raise InvalidMatchingUrl("Credentials must not be part of the URL")
    if parts.query or parts.fragment:
        raise InvalidMatchingUrl("The URL must not contain a query or fragment")

    path = parts.path.rstrip("/")
    return urlunsplit((parts.scheme, parts.netloc, path, "", ""))


@dataclass(frozen=True)
class MatchingConfig:
    """Stored map matching options resolved for runtime use."""

    enabled: bool = False
    provider: str = DEFAULT_MATCHING_PROVIDER
    url: str = ""
    username: str = ""
    password: str = ""
    verify_ssl: bool = DEFAULT_MATCHING_VERIFY_SSL
    trigger: str = DEFAULT_MATCHING_TRIGGER

    @property
    def configured(self) -> bool:
        """Return whether a valid provider URL is configured."""
        return bool(self.url)

    @property
    def active(self) -> bool:
        """Return whether matching requests are currently allowed."""
        return self.enabled and self.configured

    @classmethod
    def from_options(cls, options: Mapping[str, Any]) -> MatchingConfig:
        """Resolve options tolerantly; invalid stored URLs count as unconfigured."""
        raw_url = str(options.get(CONF_MATCHING_URL) or "").strip()
        try:
            url = normalize_matching_url(raw_url) if raw_url else ""
        except InvalidMatchingUrl:
            url = ""

        provider = str(options.get(CONF_MATCHING_PROVIDER) or DEFAULT_MATCHING_PROVIDER)
        if provider not in MATCHING_PROVIDERS:
            provider = DEFAULT_MATCHING_PROVIDER
        trigger = str(options.get(CONF_MATCHING_TRIGGER) or DEFAULT_MATCHING_TRIGGER)
        if trigger not in MATCHING_TRIGGERS:
            trigger = DEFAULT_MATCHING_TRIGGER

        return cls(
            enabled=bool(options.get(CONF_MATCHING_ENABLED, False)),
            provider=provider,
            url=url,
            username=str(options.get(CONF_MATCHING_USERNAME) or ""),
            password=str(options.get(CONF_MATCHING_PASSWORD) or ""),
            verify_ssl=bool(
                options.get(CONF_MATCHING_VERIFY_SSL, DEFAULT_MATCHING_VERIFY_SSL)
            ),
            trigger=trigger,
        )


def matching_config_signature(config: MatchingConfig) -> str:
    """Return a credential-free signature for cached matching results."""
    payload = f"{config.provider}|{config.url}|{MATCHING_ALGORITHM_VERSION}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def track_fingerprint(track: Sequence[Any]) -> str:
    """Return a stable fingerprint for a persisted leg track."""
    canonical: list[list[Any]] = []
    for point in track:
        if not isinstance(point, (list, tuple)) or len(point) < 3:
            continue
        try:
            canonical.append([str(point[0]), float(point[1]), float(point[2])])
        except (TypeError, ValueError):
            continue
    encoded = json.dumps(canonical, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def resolve_matching_settings(options: Mapping[str, Any]) -> dict[str, Any]:
    """Return public matching settings without URL or credentials."""
    config = MatchingConfig.from_options(options)
    return {
        "enabled": config.enabled,
        "configured": config.configured,
        "provider": config.provider,
        "trigger": config.trigger,
    }


@dataclass(frozen=True)
class MatchResult:
    """Normalized map matching result, geometry stored as (lat, lon)."""

    geometry: tuple[tuple[float, float], ...]
    distance_m: float
    provider: str
    path_distance_m: float | None = None
    path_count: int = 1
    source: str = "trace_route"


@dataclass(frozen=True)
class RouteWaypoint:
    """A route-fallback waypoint with its direction of travel."""

    latitude: float
    longitude: float
    heading: int


def _valid_coordinate(latitude: float, longitude: float) -> bool:
    return (
        math.isfinite(latitude)
        and math.isfinite(longitude)
        and -90.0 <= latitude <= 90.0
        and -180.0 <= longitude <= 180.0
        and not (latitude == 0.0 and longitude == 0.0)
    )


def _haversine_m(
    first: tuple[float, float],
    second: tuple[float, float],
) -> float:
    lat1 = math.radians(first[0])
    lat2 = math.radians(second[0])
    delta_lat = lat2 - lat1
    delta_lon = math.radians(second[1] - first[1])
    haversine = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(haversine)))


def _path_distance_m(points: Sequence[tuple[float, float]]) -> float:
    return sum(
        _haversine_m(points[index - 1], points[index])
        for index in range(1, len(points))
    )


def bearing_degrees(
    first: tuple[float, float],
    second: tuple[float, float],
) -> int:
    """Return the clockwise bearing from first to second in whole degrees."""
    lat1 = math.radians(first[0])
    lat2 = math.radians(second[0])
    delta_lon = math.radians(second[1] - first[1])
    x = math.sin(delta_lon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(
        delta_lon
    )
    if x == 0 and y == 0:
        return 0
    return int(round((math.degrees(math.atan2(x, y)) + 360.0) % 360.0)) % 360


def _headings_for_points(
    points: Sequence[tuple[float, float]],
) -> list[int]:
    if len(points) < 2:
        return [0 for _ in points]
    headings: list[int] = []
    for index, point in enumerate(points):
        if index == 0:
            headings.append(bearing_degrees(point, points[1]))
        else:
            headings.append(bearing_degrees(points[index - 1], point))
    return headings


def downsample_points(
    points: Sequence[tuple[float, float]],
    max_points: int = MATCHING_MAX_POINTS,
) -> list[tuple[float, float]]:
    """Reduce points evenly while always keeping first and last point."""
    deduplicated: list[tuple[float, float]] = []
    for point in points:
        if not deduplicated or point != deduplicated[-1]:
            deduplicated.append(point)

    if max_points <= 1 or len(deduplicated) <= max_points:
        return deduplicated
    if max_points == 2:
        return [deduplicated[0], deduplicated[-1]]

    step = (len(deduplicated) - 1) / (max_points - 1)
    sampled: list[tuple[float, float]] = []
    last_index = -1
    for position in range(max_points):
        index = round(position * step)
        if index == last_index:
            continue
        sampled.append(deduplicated[index])
        last_index = index
    return sampled


def _interpolate_segment(
    first: tuple[float, float],
    second: tuple[float, float],
    max_segment_m: float,
) -> list[tuple[float, float]]:
    distance_m = _haversine_m(first, second)
    if distance_m <= max_segment_m:
        return []
    pieces = math.ceil(distance_m / max_segment_m)
    return [
        (
            first[0] + (second[0] - first[0]) * step / pieces,
            first[1] + (second[1] - first[1]) * step / pieces,
        )
        for step in range(1, pieces)
    ]


def densify_points(
    points: Sequence[tuple[float, float]],
    *,
    max_segment_m: float = MATCHING_MAX_SEGMENT_M,
) -> list[tuple[float, float]]:
    """Subdivide long straight segments so provider breakage limits are met."""
    result: list[tuple[float, float]] = []
    for index, point in enumerate(points):
        if not result or point != result[-1]:
            result.append(point)
        if index + 1 < len(points):
            result.extend(_interpolate_segment(point, points[index + 1], max_segment_m))
    return result


def _split_into_chunks[T](
    points: Sequence[T],
    max_points: int,
) -> list[list[T]]:
    if len(points) < 2 or max_points < 2:
        return []
    if len(points) <= max_points:
        return [list(points)]

    chunks: list[list[T]] = []
    start = 0
    while start < len(points) - 1:
        end = min(start + max_points, len(points))
        chunk = list(points[start:end])
        if len(chunk) >= 2:
            chunks.append(chunk)
        if end >= len(points):
            break
        start = end - 1
    return chunks


def build_matching_chunks(
    points: Sequence[tuple[float, float]],
    *,
    max_points: int = MATCHING_MAX_POINTS,
    max_segment_m: float = MATCHING_MAX_SEGMENT_M,
) -> list[list[tuple[float, float]]]:
    """Build overlapping provider requests with dense, bounded point spacing."""
    base_points = downsample_points(points, max_points=max_points)
    dense_points = densify_points(base_points, max_segment_m=max_segment_m)
    return _split_into_chunks(dense_points, max_points)


def build_waypoint_chunks(
    points: Sequence[tuple[float, float]],
    *,
    max_points: int = MATCHING_MAX_POINTS,
    max_locations: int = MATCHING_ROUTE_MAX_LOCATIONS,
) -> list[list[RouteWaypoint]]:
    """Build overlapping routing requests from real GPS points with headings."""
    base_points = downsample_points(points, max_points=max_points)
    if len(base_points) < 2:
        return []
    headings = _headings_for_points(base_points)
    waypoints = [
        RouteWaypoint(
            latitude=latitude,
            longitude=longitude,
            heading=heading,
        )
        for (latitude, longitude), heading in zip(base_points, headings, strict=True)
    ]
    return _split_into_chunks(waypoints, max_locations)


def _decode_polyline_value(encoded: str, index: int) -> tuple[int, int]:
    result = 0
    shift = 0
    while index < len(encoded):
        byte = ord(encoded[index]) - 63
        index += 1
        result |= (byte & 0x1F) << shift
        shift += 5
        if byte < 0x20:
            break
    else:
        raise ValueError("Truncated encoded polyline")
    if shift > 35:
        raise ValueError("Encoded polyline value is too large")
    delta = result >> 1
    return (-delta if result & 1 else delta), index


def decode_polyline(encoded: str, precision: int = 6) -> list[tuple[float, float]]:
    """Decode a Google/Valhalla encoded polyline into (lat, lon) points."""
    factor = 10**precision
    index = 0
    latitude = 0
    longitude = 0
    points: list[tuple[float, float]] = []
    while index < len(encoded):
        delta_lat, index = _decode_polyline_value(encoded, index)
        delta_lon, index = _decode_polyline_value(encoded, index)
        latitude += delta_lat
        longitude += delta_lon
        points.append((latitude / factor, longitude / factor))
    return points


def _require_json_object(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise MapMatchingError(
            "invalid_response",
            "Map matching provider returned an unexpected response",
            fatal=True,
        )
    return payload


def _parse_geometry_coordinates(
    raw_coordinates: Any,
    *,
    lon_lat_order: bool,
) -> list[tuple[float, float]]:
    if not isinstance(raw_coordinates, list):
        raise MapMatchingError(
            "invalid_response",
            "Map matching provider returned no geometry",
            fatal=True,
        )
    points: list[tuple[float, float]] = []
    for raw in raw_coordinates:
        if not isinstance(raw, (list, tuple)) or len(raw) < 2:
            raise MapMatchingError(
                "invalid_response",
                "Map matching provider returned invalid geometry",
                fatal=True,
            )
        try:
            first = float(raw[0])
            second = float(raw[1])
        except (TypeError, ValueError) as err:
            raise MapMatchingError(
                "invalid_response",
                "Map matching provider returned invalid geometry",
                fatal=True,
            ) from err
        latitude, longitude = (second, first) if lon_lat_order else (first, second)
        if not _valid_coordinate(latitude, longitude):
            raise MapMatchingError(
                "invalid_response",
                "Map matching provider returned invalid coordinates",
                fatal=True,
            )
        points.append((latitude, longitude))
    return points


def _parse_geojson_line(shape: Any) -> list[tuple[float, float]]:
    if isinstance(shape, dict) and shape.get("type") == "LineString":
        return _parse_geometry_coordinates(shape.get("coordinates"), lon_lat_order=True)
    return []


def _parse_valhalla_shape(shape: Any) -> list[tuple[float, float]]:
    if isinstance(shape, str):
        if not shape:
            return []
        try:
            return decode_polyline(shape, precision=6)
        except ValueError as err:
            raise MapMatchingError(
                "invalid_response",
                "Valhalla returned an invalid encoded shape",
                fatal=True,
            ) from err
    if isinstance(shape, dict):
        return _parse_geojson_line(shape)
    if isinstance(shape, list):
        points: list[tuple[float, float]] = []
        for item in shape:
            if not isinstance(item, dict):
                raise MapMatchingError(
                    "invalid_response",
                    "Valhalla returned an invalid shape",
                    fatal=True,
                )
            try:
                latitude = float(item["lat"])
                longitude = float(item["lon"])
            except (KeyError, TypeError, ValueError) as err:
                raise MapMatchingError(
                    "invalid_response",
                    "Valhalla returned an invalid shape",
                    fatal=True,
                ) from err
            points.append((latitude, longitude))
        return points
    return []


def endpoint_drift_tolerance_m(distance_m: float) -> float:
    """Return the allowed endpoint drift for a matched route length."""
    return min(
        MATCHING_MAX_ENDPOINT_DRIFT_CAP_M,
        max(
            MATCHING_MAX_ENDPOINT_DRIFT_M,
            MATCHING_ENDPOINT_DRIFT_RATIO * distance_m,
        ),
    )


def _validate_match_result(
    result: MatchResult, raw_points: Sequence[tuple[float, float]]
) -> None:
    geometry_points = len(result.geometry)
    raw_point_count = len(raw_points)
    base_details: dict[str, Any] = {
        "geometry_points": geometry_points,
        "raw_points": raw_point_count,
        "paths": result.path_count,
    }
    if geometry_points < 2:
        raise MapMatchingError(
            "implausible_result",
            "Matched geometry has fewer than two points",
            details={**base_details, "check": "geometry_too_short"},
        )
    for latitude, longitude in result.geometry:
        if not _valid_coordinate(latitude, longitude):
            raise MapMatchingError(
                "implausible_result",
                "Matched geometry contains invalid coordinates",
                details={**base_details, "check": "invalid_coordinate"},
            )

    distance_m = result.distance_m
    raw_distance = _path_distance_m(raw_points) if raw_point_count >= 2 else 0.0
    geometry_distance = (
        result.path_distance_m
        if result.path_distance_m is not None
        else _path_distance_m(result.geometry)
    )
    base_details.update(
        {
            "raw_distance_m": round(raw_distance, 1),
            "matched_distance_m": (
                round(distance_m, 1) if math.isfinite(distance_m) else None
            ),
            "geometry_distance_m": round(geometry_distance, 1),
        }
    )

    if not math.isfinite(distance_m) or distance_m <= 0:
        raise MapMatchingError(
            "implausible_result",
            "Matched distance is not positive",
            details={**base_details, "check": "invalid_distance"},
        )

    if geometry_distance > 0 and not (
        MATCHING_MIN_GEOMETRY_DISTANCE_RATIO * distance_m
        <= geometry_distance
        <= MATCHING_MAX_GEOMETRY_DISTANCE_RATIO * distance_m
    ):
        raise MapMatchingError(
            "implausible_result",
            "Matched geometry and distance do not fit together",
            details={
                **base_details,
                "check": "geometry_distance_mismatch",
                "min_geometry_distance_m": round(
                    MATCHING_MIN_GEOMETRY_DISTANCE_RATIO * distance_m, 1
                ),
                "max_geometry_distance_m": round(
                    MATCHING_MAX_GEOMETRY_DISTANCE_RATIO * distance_m, 1
                ),
            },
        )

    if raw_point_count >= 2:
        if raw_distance > 0 and not (
            MATCHING_MIN_RAW_DISTANCE_RATIO * raw_distance
            <= distance_m
            <= MATCHING_MAX_RAW_DISTANCE_RATIO * raw_distance
        ):
            raise MapMatchingError(
                "implausible_result",
                "Matched distance is implausible compared with the raw track",
                details={
                    **base_details,
                    "check": "raw_distance_mismatch",
                    "min_matched_distance_m": round(
                        MATCHING_MIN_RAW_DISTANCE_RATIO * raw_distance, 1
                    ),
                    "max_matched_distance_m": round(
                        MATCHING_MAX_RAW_DISTANCE_RATIO * raw_distance, 1
                    ),
                },
            )
        start_drift = _haversine_m(raw_points[0], result.geometry[0])
        end_drift = _haversine_m(raw_points[-1], result.geometry[-1])
        tolerance = endpoint_drift_tolerance_m(distance_m)
        if start_drift > tolerance or end_drift > tolerance:
            raise MapMatchingError(
                "implausible_result",
                "Matched route ends too far from the raw track",
                details={
                    **base_details,
                    "check": "endpoint_drift",
                    "start_drift_m": round(start_drift, 1),
                    "end_drift_m": round(end_drift, 1),
                    "tolerance_m": round(tolerance, 1),
                },
            )


class MapMatcher:
    """HTTP adapter for self-hosted Valhalla and OSRM map matching."""

    def __init__(
        self,
        config: MatchingConfig,
        session: Any,
        *,
        timeout: float = MATCHING_REQUEST_TIMEOUT,
    ) -> None:
        self.config = config
        self._session = session
        self._timeout = timeout

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.config.username:
            credentials = f"{self.config.username}:{self.config.password}".encode()
            token = base64.b64encode(credentials).decode("ascii")
            headers["Authorization"] = f"Basic {token}"
        return headers

    async def _async_request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, str] | None = None,
        json_body: dict[str, Any] | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> Any:
        headers = self._headers()
        if extra_headers:
            headers.update(extra_headers)
        try:
            async with asyncio.timeout(self._timeout):
                async with self._session.request(
                    method,
                    url,
                    params=params,
                    json=json_body,
                    headers=headers,
                ) as response:
                    status = response.status
                    text = await response.text()
        except TimeoutError as err:
            raise MapMatchingError(
                "timeout",
                "Map matching provider timed out",
                fatal=True,
            ) from err
        except aiohttp.ClientError as err:
            raise MapMatchingError(
                "connection_failed",
                "Unable to connect to map matching provider",
                fatal=True,
            ) from err

        if status in (401, 403):
            raise MapMatchingError(
                "auth_failed",
                "Map matching provider rejected the credentials",
                fatal=True,
            )
        if status == 429:
            raise MapMatchingError(
                "rate_limited",
                "Map matching provider rate limit reached",
                fatal=True,
            )
        if status >= 400:
            raise MapMatchingError(
                "provider_error",
                f"Map matching provider returned HTTP {status}",
            )

        try:
            return json.loads(text)
        except ValueError as err:
            raise MapMatchingError(
                "invalid_response",
                "Map matching provider returned invalid JSON",
                fatal=True,
            ) from err

    async def async_match(
        self,
        points: Sequence[tuple[float, float]],
    ) -> MatchResult:
        """Request a matched route and validate its plausibility."""
        if not self.config.active:
            raise MapMatchingError(
                "matching_not_configured",
                "Map matching is not enabled or configured",
            )

        raw_points: list[tuple[float, float]] = []
        for raw in points:
            try:
                latitude = float(raw[0])
                longitude = float(raw[1])
            except (IndexError, TypeError, ValueError):
                continue
            if _valid_coordinate(latitude, longitude):
                raw_points.append((latitude, longitude))
        if len(raw_points) < 2:
            raise MapMatchingError(
                "insufficient_track",
                "Track has fewer than two valid points",
            )

        if self.config.provider not in (
            MATCHING_PROVIDER_VALHALLA,
            MATCHING_PROVIDER_OSRM,
        ):
            raise MapMatchingError(
                "matching_not_configured",
                "Unsupported map matching provider",
            )

        trace_error: MapMatchingError | None = None
        try:
            chunks = build_matching_chunks(raw_points)
            if not chunks:
                raise MapMatchingError(
                    "insufficient_track",
                    "Track has fewer than two distinct valid points",
                )

            results: list[MatchResult] = []
            for chunk in chunks:
                if self.config.provider == MATCHING_PROVIDER_VALHALLA:
                    results.append(await self._async_valhalla(chunk))
                else:
                    results.append(await self._async_osrm(chunk))

            result = self._combine_results(results, self.config.provider)
            if result.path_count > len(chunks):
                raise MapMatchingError(
                    "implausible_result",
                    "Map matching returned discontinuous paths",
                    details={
                        "check": "discontinuous_paths",
                        "paths": result.path_count,
                        "chunks": len(chunks),
                        "matched_distance_m": round(result.distance_m, 1),
                        "geometry_distance_m": round(
                            result.path_distance_m
                            if result.path_distance_m is not None
                            else _path_distance_m(result.geometry),
                            1,
                        ),
                        "geometry_points": len(result.geometry),
                        "raw_points": len(raw_points),
                        "raw_distance_m": round(_path_distance_m(raw_points), 1),
                    },
                )
            _validate_match_result(result, raw_points)
            return result
        except MapMatchingError as err:
            err.details = {**err.details, "source": "trace_route"}
            if not self._should_route_fallback(err):
                raise
            trace_error = err

        try:
            route_result = await self._async_route_fallback(raw_points)
            _validate_match_result(route_result, raw_points)
            return route_result
        except MapMatchingError as err:
            details = {**err.details, "source": "route_fallback"}
            if trace_error is not None:
                details.setdefault("fallback_from", trace_error.code)
            err.details = details
            raise

    @staticmethod
    def _should_route_fallback(err: MapMatchingError) -> bool:
        return err.code in {"implausible_result", "provider_error"}

    async def _async_route_fallback(
        self,
        raw_points: Sequence[tuple[float, float]],
    ) -> MatchResult:
        chunks = build_waypoint_chunks(raw_points)
        if not chunks:
            raise MapMatchingError(
                "insufficient_track",
                "Track has fewer than two distinct valid points",
            )
        results: list[MatchResult] = []
        for chunk in chunks:
            if self.config.provider == MATCHING_PROVIDER_VALHALLA:
                results.append(await self._async_valhalla_route(chunk))
            else:
                results.append(await self._async_osrm_route(chunk))
        return self._combine_results(
            results, self.config.provider, source="route_fallback"
        )

    @staticmethod
    def _combine_results(
        results: Sequence[MatchResult],
        provider: str,
        *,
        source: str = "trace_route",
    ) -> MatchResult:
        geometry: list[tuple[float, float]] = []
        distance_m = 0.0
        path_distance_m = 0.0
        path_count = 0
        for result in results:
            distance_m += result.distance_m
            path_count += result.path_count
            path_distance_m += (
                result.path_distance_m
                if result.path_distance_m is not None
                else _path_distance_m(result.geometry)
            )
            if geometry and geometry[-1] == result.geometry[0]:
                geometry.extend(result.geometry[1:])
            else:
                geometry.extend(result.geometry)
        return MatchResult(
            geometry=tuple(geometry),
            distance_m=distance_m,
            provider=provider,
            path_distance_m=path_distance_m,
            path_count=path_count,
            source=source,
        )

    async def _async_valhalla(
        self,
        points: Sequence[tuple[float, float]],
    ) -> MatchResult:
        body = {
            "shape": [
                {"lat": latitude, "lon": longitude} for latitude, longitude in points
            ],
            "costing": "auto",
            "shape_match": "map_snap",
        }
        payload = _require_json_object(
            await self._async_request(
                "POST",
                f"{self.config.url}/trace_route",
                json_body=body,
                extra_headers={"Content-Type": "application/json"},
            )
        )
        return self._parse_valhalla(payload)

    async def _async_valhalla_route(
        self,
        points: Sequence[RouteWaypoint],
    ) -> MatchResult:
        locations: list[dict[str, Any]] = []
        last_index = len(points) - 1
        for index, waypoint in enumerate(points):
            locations.append(
                {
                    "lat": waypoint.latitude,
                    "lon": waypoint.longitude,
                    "heading": waypoint.heading,
                    "heading_tolerance": 90,
                    "type": "break" if index in (0, last_index) else "through",
                }
            )
        body = {"locations": locations, "costing": "auto"}
        payload = _require_json_object(
            await self._async_request(
                "POST",
                f"{self.config.url}/route",
                json_body=body,
                extra_headers={"Content-Type": "application/json"},
            )
        )
        return self._parse_valhalla(payload)

    @staticmethod
    def _parse_valhalla_trip(
        trip: dict[str, Any],
    ) -> tuple[list[tuple[float, float]], float]:
        legs = trip.get("legs")
        if not isinstance(legs, list) or not legs:
            raise MapMatchingError(
                "invalid_response",
                "Valhalla response contains no legs",
                fatal=True,
            )

        geometry: list[tuple[float, float]] = []
        distance_km = 0.0
        has_leg_distance = False
        for leg in legs:
            if not isinstance(leg, dict):
                raise MapMatchingError(
                    "invalid_response",
                    "Valhalla response contains an invalid leg",
                    fatal=True,
                )
            leg_points = _parse_valhalla_shape(leg.get("shape"))
            if leg_points:
                if geometry and geometry[-1] == leg_points[0]:
                    geometry.extend(leg_points[1:])
                else:
                    geometry.extend(leg_points)
            summary = leg.get("summary")
            if isinstance(summary, dict) and isinstance(
                summary.get("length"), (int, float)
            ):
                distance_km += float(summary["length"])
                has_leg_distance = True

        if not has_leg_distance:
            summary = trip.get("summary")
            if isinstance(summary, dict) and isinstance(
                summary.get("length"), (int, float)
            ):
                distance_km = float(summary["length"])

        if not geometry or not math.isfinite(distance_km) or distance_km <= 0:
            raise MapMatchingError(
                "invalid_response",
                "Valhalla response contains no usable route",
                fatal=True,
            )
        return geometry, distance_km

    def _parse_valhalla(self, payload: dict[str, Any]) -> MatchResult:
        main_trip = payload.get("trip")
        if not isinstance(main_trip, dict):
            raise MapMatchingError(
                "invalid_response",
                "Valhalla response contains no trip",
                fatal=True,
            )

        trips: list[dict[str, Any]] = [main_trip]
        alternates = payload.get("alternates")
        if isinstance(alternates, list):
            for alternate in alternates:
                if not isinstance(alternate, dict):
                    continue
                alternate_trip = alternate.get("trip")
                if isinstance(alternate_trip, dict):
                    trips.append(alternate_trip)

        geometry: list[tuple[float, float]] = []
        distance_km = 0.0
        path_distance_m = 0.0
        for trip in trips:
            trip_geometry, trip_distance_km = self._parse_valhalla_trip(trip)
            path_distance_m += _path_distance_m(trip_geometry)
            distance_km += trip_distance_km
            if geometry and geometry[-1] == trip_geometry[0]:
                geometry.extend(trip_geometry[1:])
            else:
                geometry.extend(trip_geometry)

        if not geometry or not math.isfinite(distance_km) or distance_km <= 0:
            raise MapMatchingError(
                "invalid_response",
                "Valhalla response contains no usable route",
                fatal=True,
            )
        return MatchResult(
            geometry=tuple(geometry),
            distance_m=distance_km * 1000.0,
            provider=MATCHING_PROVIDER_VALHALLA,
            path_distance_m=path_distance_m,
            path_count=len(trips),
        )

    async def _async_osrm(
        self,
        points: Sequence[tuple[float, float]],
    ) -> MatchResult:
        coordinates = ";".join(
            f"{longitude:.6f},{latitude:.6f}" for latitude, longitude in points
        )
        params = {
            "geometries": "geojson",
            "overview": "full",
            "steps": "false",
            "annotations": "false",
            "tidy": "true",
            "gaps": "ignore",
        }
        payload = _require_json_object(
            await self._async_request(
                "GET",
                f"{self.config.url}/match/v1/driving/{coordinates}",
                params=params,
            )
        )
        return self._parse_osrm(payload)

    async def _async_osrm_route(
        self,
        points: Sequence[RouteWaypoint],
    ) -> MatchResult:
        coordinates = ";".join(
            f"{waypoint.longitude:.6f},{waypoint.latitude:.6f}" for waypoint in points
        )
        bearings = ";".join(f"{waypoint.heading},90" for waypoint in points)
        params = {
            "geometries": "geojson",
            "overview": "full",
            "steps": "false",
            "annotations": "false",
            "bearings": bearings,
        }
        payload = _require_json_object(
            await self._async_request(
                "GET",
                f"{self.config.url}/route/v1/driving/{coordinates}",
                params=params,
            )
        )
        return self._parse_osrm_route(payload)

    def _parse_osrm(self, payload: dict[str, Any]) -> MatchResult:
        code = payload.get("code")
        if code != "Ok":
            raise MapMatchingError(
                "provider_error",
                f"OSRM returned {code or 'an unknown error'}",
            )
        matchings = payload.get("matchings")
        if not isinstance(matchings, list) or not matchings:
            raise MapMatchingError(
                "invalid_response",
                "OSRM response contains no matchings",
                fatal=True,
            )

        geometry: list[tuple[float, float]] = []
        distance_m = 0.0
        for matching in matchings:
            if not isinstance(matching, dict):
                raise MapMatchingError(
                    "invalid_response",
                    "OSRM response contains an invalid matching",
                    fatal=True,
                )
            matching_geometry = matching.get("geometry")
            if not isinstance(matching_geometry, dict):
                raise MapMatchingError(
                    "invalid_response",
                    "OSRM response contains no geometry",
                    fatal=True,
                )
            points = _parse_geometry_coordinates(
                matching_geometry.get("coordinates"),
                lon_lat_order=True,
            )
            if geometry and points and geometry[-1] == points[0]:
                geometry.extend(points[1:])
            else:
                geometry.extend(points)
            raw_distance = matching.get("distance")
            if not isinstance(raw_distance, (int, float)):
                raise MapMatchingError(
                    "invalid_response",
                    "OSRM response contains no distance",
                    fatal=True,
                )
            distance_m += float(raw_distance)

        if not geometry or not math.isfinite(distance_m) or distance_m <= 0:
            raise MapMatchingError(
                "invalid_response",
                "OSRM response contains no usable route",
                fatal=True,
            )
        return MatchResult(
            geometry=tuple(geometry),
            distance_m=distance_m,
            provider=MATCHING_PROVIDER_OSRM,
        )

    def _parse_osrm_route(self, payload: dict[str, Any]) -> MatchResult:
        code = payload.get("code")
        if code != "Ok":
            raise MapMatchingError(
                "provider_error",
                f"OSRM returned {code or 'an unknown error'}",
            )
        routes = payload.get("routes")
        if not isinstance(routes, list) or not routes:
            raise MapMatchingError(
                "invalid_response",
                "OSRM response contains no routes",
                fatal=True,
            )

        geometry: list[tuple[float, float]] = []
        distance_m = 0.0
        for route in routes:
            if not isinstance(route, dict):
                raise MapMatchingError(
                    "invalid_response",
                    "OSRM response contains an invalid route",
                    fatal=True,
                )
            route_geometry = route.get("geometry")
            if not isinstance(route_geometry, dict):
                raise MapMatchingError(
                    "invalid_response",
                    "OSRM response contains no geometry",
                    fatal=True,
                )
            points = _parse_geometry_coordinates(
                route_geometry.get("coordinates"),
                lon_lat_order=True,
            )
            if geometry and points and geometry[-1] == points[0]:
                geometry.extend(points[1:])
            else:
                geometry.extend(points)
            raw_distance = route.get("distance")
            if not isinstance(raw_distance, (int, float)):
                raise MapMatchingError(
                    "invalid_response",
                    "OSRM response contains no distance",
                    fatal=True,
                )
            distance_m += float(raw_distance)

        if not geometry or not math.isfinite(distance_m) or distance_m <= 0:
            raise MapMatchingError(
                "invalid_response",
                "OSRM response contains no usable route",
                fatal=True,
            )
        return MatchResult(
            geometry=tuple(geometry),
            distance_m=distance_m,
            provider=MATCHING_PROVIDER_OSRM,
            path_distance_m=_path_distance_m(geometry),
            path_count=len(routes),
        )
