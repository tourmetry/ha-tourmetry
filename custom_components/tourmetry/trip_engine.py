"""Pure trip detection and metric calculation for TourMetry."""

from __future__ import annotations

import bisect
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from .const import (
    BOUNDARY_TOLERANCE_S,
    CHARGING_MIN_KWH,
    CHARGING_MIN_PERCENT,
    CHARGING_PCT_ONLY_MIN_PERCENT,
    DISTANCE_SOURCE_MATCHED,
    MAX_STOP_EVENT_DURATION_S,
    MIN_TRIP_DISTANCE_M,
    MIN_TRIP_DURATION_S,
    MOVING_MIN_DISTANCE_M,
    QUALITY_CAPACITY_MISSING,
    QUALITY_ENERGY_DELTA_INVALID,
    QUALITY_GPS_DISTANCE_FALLBACK,
    QUALITY_LEVEL_MISSING,
    QUALITY_ODOMETER_INVALID,
    QUALITY_ODOMETER_MISSING,
    QUALITY_UNIT_UNSUPPORTED,
    REFUEL_MIN_LITERS,
    REFUEL_MIN_PERCENT,
    REFUEL_VOLUME_ONLY_MIN_LITERS,
    ROLE_BATTERY_LEVEL,
    ROLE_FUEL_LEVEL,
    ROLE_ODOMETER,
    STOP_CLUSTER_GAP_S,
    STOP_CLUSTER_RADIUS_M,
    STOP_DETECTION_MIN_DURATION_S,
    STOP_KIND_BOTH,
    STOP_KIND_CHARGING,
    STOP_KIND_REFUELING,
    STOP_KIND_STOP,
    STOP_THRESHOLD_MINUTES,
    VEHICLE_TYPE_EV,
    VEHICLE_TYPE_ICE,
    VEHICLE_TYPE_PHEV,
)
from .models import EntityBinding, VehicleConfig

EARTH_RADIUS_M = 6371000.0

_PERCENT_UNITS = frozenset({"%", "percent", "pct"})
_ENERGY_UNITS_TO_KWH = {
    "kwh": 1.0,
    "wh": 0.001,
    "mwh": 1000.0,
}
_VOLUME_UNITS_TO_L = {
    "l": 1.0,
    "liter": 1.0,
    "liters": 1.0,
    "litre": 1.0,
    "litres": 1.0,
    "gal": 3.785411784,
    "gallon": 3.785411784,
    "gallons": 3.785411784,
}
_DISTANCE_UNITS_TO_KM = {
    "km": 1.0,
    "kilometer": 1.0,
    "kilometers": 1.0,
    "m": 0.001,
    "meter": 0.001,
    "meters": 0.001,
    "mi": 1.609344,
    "mile": 1.609344,
    "miles": 1.609344,
    "ft": 0.0003048,
    "feet": 0.0003048,
}


@dataclass(frozen=True)
class TrackPoint:
    """A GPS point from the vehicle tracker."""

    timestamp: datetime
    latitude: float
    longitude: float


@dataclass(frozen=True)
class TimedValue:
    """A numeric sensor sample."""

    timestamp: datetime
    value: float


@dataclass(frozen=True)
class DetectedLeg:
    """A contiguous trip leg detected from tracker points."""

    start: datetime
    end: datetime
    points: tuple[TrackPoint, ...]


@dataclass(frozen=True)
class DetectedStop:
    """A stationary stop episode derived from dwell phases of a vehicle."""

    start: datetime
    end: datetime
    start_point: TrackPoint
    end_point: TrackPoint


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return the great-circle distance between two coordinates in meters."""
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = lat2_rad - lat1_rad
    delta_lon = math.radians(lon2 - lon1)
    haversine = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(haversine)))


def compact_track(points: Iterable[TrackPoint]) -> list[TrackPoint]:
    """Sort points and collapse repeated coordinates to first and last timestamps."""
    valid = sorted(
        (
            point
            for point in points
            if _is_number(point.latitude) and _is_number(point.longitude)
        ),
        key=lambda point: point.timestamp,
    )

    compact: list[TrackPoint] = []
    run_key: tuple[float, float] | None = None
    run_first: TrackPoint | None = None
    run_last: TrackPoint | None = None

    for point in valid:
        key = (round(point.latitude, 6), round(point.longitude, 6))
        if key != run_key:
            if run_first is not None:
                compact.append(run_first)
                if run_last is not None and run_last.timestamp != run_first.timestamp:
                    compact.append(run_last)
            run_key = key
            run_first = point
            run_last = point
        else:
            run_last = point

    if run_first is not None:
        compact.append(run_first)
        if run_last is not None and run_last.timestamp != run_first.timestamp:
            compact.append(run_last)

    return compact


def raw_path_distance_m(points: Sequence[TrackPoint]) -> float:
    """Return the summed haversine path length of a point sequence."""
    return sum(
        haversine_m(
            points[index - 1].latitude,
            points[index - 1].longitude,
            points[index].latitude,
            points[index].longitude,
        )
        for index in range(1, len(points))
    )


def detect_legs(
    points: Iterable[TrackPoint],
    *,
    moving_min_distance_m: float = MOVING_MIN_DISTANCE_M,
    stop_threshold: timedelta = timedelta(minutes=STOP_THRESHOLD_MINUTES),
    min_duration_s: float = MIN_TRIP_DURATION_S,
    min_distance_m: float = MIN_TRIP_DISTANCE_M,
) -> list[DetectedLeg]:
    """Detect trip legs by grouping significant movements separated by short stops."""
    compact = compact_track(points)
    episodes: list[dict[str, Any]] = []

    for index in range(1, len(compact)):
        previous = compact[index - 1]
        current = compact[index]
        distance = haversine_m(
            previous.latitude,
            previous.longitude,
            current.latitude,
            current.longitude,
        )
        if distance < moving_min_distance_m:
            continue

        if (
            episodes
            and previous.timestamp - compact[episodes[-1]["end"]].timestamp
            <= stop_threshold
        ):
            episodes[-1]["end"] = index
            episodes[-1]["raw_distance"] += distance
        else:
            episodes.append(
                {"start": index - 1, "end": index, "raw_distance": distance}
            )

    legs: list[DetectedLeg] = []
    for episode in episodes:
        leg_points = tuple(compact[episode["start"] : episode["end"] + 1])
        start = leg_points[0].timestamp
        end = leg_points[-1].timestamp
        if (end - start).total_seconds() < min_duration_s:
            continue
        if episode["raw_distance"] < min_distance_m:
            continue
        legs.append(DetectedLeg(start=start, end=end, points=leg_points))

    return legs


def detect_stop_episodes(
    points: Iterable[TrackPoint],
    *,
    min_duration_s: float = STOP_DETECTION_MIN_DURATION_S,
    max_duration_s: float = MAX_STOP_EVENT_DURATION_S,
    cluster_radius_m: float = STOP_CLUSTER_RADIUS_M,
    cluster_gap_s: float = STOP_CLUSTER_GAP_S,
) -> list[DetectedStop]:
    """Detect dwell phases and merge nearby dwells into stop episodes."""
    compact = compact_track(points)
    dwells: list[tuple[TrackPoint, TrackPoint]] = []

    index = 0
    while index < len(compact):
        end_index = index
        key = (
            round(compact[index].latitude, 6),
            round(compact[index].longitude, 6),
        )
        while (
            end_index + 1 < len(compact)
            and (
                round(compact[end_index + 1].latitude, 6),
                round(compact[end_index + 1].longitude, 6),
            )
            == key
        ):
            end_index += 1
        if end_index > index:
            duration = (
                compact[end_index].timestamp - compact[index].timestamp
            ).total_seconds()
            if min_duration_s <= duration <= max_duration_s:
                dwells.append((compact[index], compact[end_index]))
        index = end_index + 1

    clusters: list[tuple[TrackPoint, TrackPoint]] = []
    for first, last in dwells:
        if clusters:
            cluster_start, cluster_last = clusters[-1]
            gap_s = (first.timestamp - cluster_last.timestamp).total_seconds()
            distance_m = haversine_m(
                cluster_last.latitude,
                cluster_last.longitude,
                first.latitude,
                first.longitude,
            )
            if gap_s <= cluster_gap_s and distance_m <= cluster_radius_m:
                clusters[-1] = (cluster_start, last)
                continue
        clusters.append((first, last))

    stops: list[DetectedStop] = []
    for start_point, end_point in clusters:
        duration = (end_point.timestamp - start_point.timestamp).total_seconds()
        if duration < min_duration_s or duration > max_duration_s:
            continue
        stops.append(
            DetectedStop(
                start=start_point.timestamp,
                end=end_point.timestamp,
                start_point=start_point,
                end_point=end_point,
            )
        )
    return stops


def split_detected_leg(
    leg: DetectedLeg,
    split_at: datetime,
    resume_at: datetime | None = None,
) -> tuple[DetectedLeg, DetectedLeg] | None:
    """Split a detected leg at a timestamp or around a stop interval."""
    if not leg.start < split_at < leg.end:
        return None

    left_points = tuple(point for point in leg.points if point.timestamp <= split_at)
    if resume_at is None:
        right_points = tuple(
            point for point in leg.points if point.timestamp > split_at
        )
    else:
        if resume_at >= leg.end:
            return None
        right_points = tuple(
            point for point in leg.points if point.timestamp >= resume_at
        )

    if len(left_points) < 2 or len(right_points) < 2:
        return None
    if left_points[-1].timestamp >= right_points[0].timestamp:
        return None

    return (
        DetectedLeg(
            start=left_points[0].timestamp,
            end=left_points[-1].timestamp,
            points=left_points,
        ),
        DetectedLeg(
            start=right_points[0].timestamp,
            end=right_points[-1].timestamp,
            points=right_points,
        ),
    )


def apply_leg_splits(
    legs: Iterable[DetectedLeg],
    splits: Iterable[tuple[datetime, datetime | None]],
) -> list[DetectedLeg]:
    """Apply split markers to detected legs and return chronological legs."""
    ordered_splits = sorted(splits, key=lambda item: item[0])
    result: list[DetectedLeg] = []
    for leg in legs:
        pending = [leg]
        for split_at, resume_at in ordered_splits:
            next_pending: list[DetectedLeg] = []
            for candidate in pending:
                parts = split_detected_leg(candidate, split_at, resume_at)
                if parts is None:
                    next_pending.append(candidate)
                else:
                    next_pending.extend(parts)
            pending = next_pending
        result.extend(pending)
    result.sort(key=lambda leg: leg.start)
    return result


def normalize_unit(unit: str | None) -> str:
    """Normalize a unit hint for comparison."""
    return (unit or "").strip().lower().replace(" ", "")


def nearest_series_value(
    series: Sequence[TimedValue],
    target: datetime,
    tolerance_s: float = BOUNDARY_TOLERANCE_S,
) -> float | None:
    """Return the numeric value nearest to a timestamp within tolerance."""
    if not series:
        return None

    timestamps = [sample.timestamp for sample in series]
    position = bisect.bisect_left(timestamps, target)
    candidates: list[TimedValue] = []
    if position > 0:
        candidates.append(series[position - 1])
    if position < len(series):
        candidates.append(series[position])

    if not candidates:
        return None

    nearest = min(
        candidates,
        key=lambda sample: abs((sample.timestamp - target).total_seconds()),
    )
    if abs((nearest.timestamp - target).total_seconds()) > tolerance_s:
        return None
    return nearest.value


def _boundary_value(
    series: Sequence[TimedValue],
    target: datetime,
    tolerance_s: float,
    *,
    start: bool,
    lookback_s: float = 5.0,
    lookahead_s: float = 5.0,
) -> float | None:
    """Return the sensor value at a leg boundary using directional sampling.

    Start values prefer the last sample at or before the boundary; an optional
    lookback skips readings written alongside departure (used for odometers,
    where the state update may already include the first driven unit). End
    values allow a small look-ahead for updates written alongside arrival.
    """
    if not series:
        return None

    candidates = [
        sample
        for sample in series
        if abs((sample.timestamp - target).total_seconds()) <= tolerance_s
    ]
    if not candidates:
        return None

    if start:
        earlier = [
            sample
            for sample in candidates
            if sample.timestamp <= target - timedelta(seconds=lookback_s)
        ]
        if earlier:
            return max(earlier, key=lambda sample: sample.timestamp).value
        at_or_before = [sample for sample in candidates if sample.timestamp <= target]
        if at_or_before:
            return max(at_or_before, key=lambda sample: sample.timestamp).value
        return min(
            candidates,
            key=lambda sample: abs((sample.timestamp - target).total_seconds()),
        ).value

    cutoff = target + timedelta(seconds=lookahead_s)
    eligible = [sample for sample in candidates if sample.timestamp <= cutoff]
    if eligible:
        return max(eligible, key=lambda sample: sample.timestamp).value
    return min(
        candidates,
        key=lambda sample: abs((sample.timestamp - target).total_seconds()),
    ).value


def _carrier_metrics(
    *,
    binding: EntityBinding | None,
    series: Sequence[TimedValue],
    capacity: float | None,
    kind: str,
    distance_m: float,
    start: datetime,
    end: datetime,
    tolerance_s: float,
) -> tuple[float | None, float | None, bool, list[str]]:
    """Calculate total energy/fuel and consumption per 100 km for one carrier."""
    if binding is None:
        return None, None, False, []

    start_value = _boundary_value(
        series, start, tolerance_s, start=True, lookback_s=0.0
    )
    end_value = _boundary_value(series, end, tolerance_s, start=False)
    if start_value is None or end_value is None:
        return None, None, False, [QUALITY_LEVEL_MISSING]

    delta = start_value - end_value
    if delta <= 0:
        return None, None, False, [QUALITY_ENERGY_DELTA_INVALID]

    unit = normalize_unit(binding.unit)
    estimated = False

    if unit in _PERCENT_UNITS or (
        not unit and capacity is not None and max(start_value, end_value) <= 100
    ):
        if capacity is None or capacity <= 0:
            return None, None, False, [QUALITY_CAPACITY_MISSING]
        total = delta / 100.0 * capacity
        estimated = True
    elif kind == "electric" and unit in _ENERGY_UNITS_TO_KWH:
        total = delta * _ENERGY_UNITS_TO_KWH[unit]
    elif kind == "fuel" and unit in _VOLUME_UNITS_TO_L:
        total = delta * _VOLUME_UNITS_TO_L[unit]
    elif not unit and kind == "electric" or not unit and kind == "fuel":
        total = delta
    else:
        return None, None, False, [QUALITY_UNIT_UNSUPPORTED]

    if distance_m <= 0:
        return round(total, 3), None, estimated, []
    consumption = total / (distance_m / 1000.0) * 100.0
    return round(total, 3), round(consumption, 1), estimated, []


def _odometer_distance(
    *,
    binding: EntityBinding | None,
    series: Sequence[TimedValue],
    start: datetime,
    end: datetime,
    tolerance_s: float,
) -> tuple[float | None, float | None, float | None, str | None]:
    """Return odometer start/end values and distance in meters, or a quality code."""
    if binding is None:
        return None, None, None, QUALITY_ODOMETER_MISSING

    start_value = _boundary_value(series, start, tolerance_s, start=True)
    end_value = _boundary_value(series, end, tolerance_s, start=False)
    if start_value is None or end_value is None:
        return start_value, end_value, None, QUALITY_ODOMETER_MISSING

    delta = end_value - start_value
    if delta <= 0:
        return start_value, end_value, None, QUALITY_ODOMETER_INVALID

    unit = normalize_unit(binding.unit)
    if unit:
        factor = _DISTANCE_UNITS_TO_KM.get(unit)
        if factor is None:
            return start_value, end_value, None, QUALITY_UNIT_UNSUPPORTED
    else:
        factor = 1.0

    return start_value, end_value, delta * factor * 1000.0, None


def build_leg(
    vehicle: VehicleConfig,
    leg_id: str,
    leg: DetectedLeg,
    *,
    odometer_series: Sequence[TimedValue],
    battery_series: Sequence[TimedValue],
    fuel_series: Sequence[TimedValue],
    tolerance_s: float = BOUNDARY_TOLERANCE_S,
) -> dict[str, Any]:
    """Build the persisted representation and metrics of one leg."""
    quality: list[str] = []

    odometer_binding = vehicle.bindings.get(ROLE_ODOMETER)
    (
        odometer_start,
        odometer_end,
        odometer_distance_m,
        odometer_quality,
    ) = _odometer_distance(
        binding=odometer_binding,
        series=odometer_series,
        start=leg.start,
        end=leg.end,
        tolerance_s=tolerance_s,
    )
    if odometer_quality and odometer_binding is not None:
        quality.append(odometer_quality)

    raw_distance_m = raw_path_distance_m(leg.points)
    if odometer_distance_m is not None and odometer_distance_m > 0:
        distance_m = odometer_distance_m
        distance_source = "odometer"
    else:
        distance_m = raw_distance_m
        distance_source = "gps"
        quality.append(QUALITY_GPS_DISTANCE_FALLBACK)

    electric_energy = None
    electric_consumption = None
    electric_estimated = False
    if vehicle.vehicle_type in (VEHICLE_TYPE_EV, VEHICLE_TYPE_PHEV):
        (
            electric_energy,
            electric_consumption,
            electric_estimated,
            electric_quality,
        ) = _carrier_metrics(
            binding=vehicle.bindings.get(ROLE_BATTERY_LEVEL),
            series=battery_series,
            capacity=vehicle.usable_battery_kwh,
            kind="electric",
            distance_m=distance_m,
            start=leg.start,
            end=leg.end,
            tolerance_s=tolerance_s,
        )
        quality.extend(electric_quality)

    fuel_energy = None
    fuel_consumption = None
    fuel_estimated = False
    if vehicle.vehicle_type in (VEHICLE_TYPE_ICE, VEHICLE_TYPE_PHEV):
        (
            fuel_energy,
            fuel_consumption,
            fuel_estimated,
            fuel_quality,
        ) = _carrier_metrics(
            binding=vehicle.bindings.get(ROLE_FUEL_LEVEL),
            series=fuel_series,
            capacity=vehicle.tank_capacity_l,
            kind="fuel",
            distance_m=distance_m,
            start=leg.start,
            end=leg.end,
            tolerance_s=tolerance_s,
        )
        quality.extend(fuel_quality)

    return {
        "id": leg_id,
        "vehicle_id": vehicle.vehicle_id,
        "start": leg.start.astimezone(UTC).isoformat(),
        "end": leg.end.astimezone(UTC).isoformat(),
        "duration_s": round((leg.end - leg.start).total_seconds(), 1),
        "distance_m": round(distance_m, 1),
        "distance_source": distance_source,
        "raw_distance_m": round(raw_distance_m, 1),
        "odometer_start": odometer_start,
        "odometer_end": odometer_end,
        "electric_energy_kwh": electric_energy,
        "electric_consumption_kwh_100km": electric_consumption,
        "electric_estimated": electric_estimated,
        "fuel_consumed_l": fuel_energy,
        "fuel_consumption_l_100km": fuel_consumption,
        "fuel_estimated": fuel_estimated,
        "quality": sorted(set(quality)),
        "start_point": [leg.points[0].latitude, leg.points[0].longitude],
        "end_point": [leg.points[-1].latitude, leg.points[-1].longitude],
        "track": [
            [
                point.timestamp.astimezone(UTC).isoformat(),
                point.latitude,
                point.longitude,
            ]
            for point in leg.points
        ],
    }


def apply_matched_distance(
    leg: dict[str, Any],
    matched_distance_m: float,
) -> dict[str, Any]:
    """Return a leg copy using matched distance unless an odometer is authoritative."""
    result = dict(leg)
    if leg.get("distance_source") == "odometer":
        return result

    distance_m = float(matched_distance_m)
    if not math.isfinite(distance_m) or distance_m <= 0:
        return result

    result["distance_m"] = round(distance_m, 1)
    result["distance_source"] = DISTANCE_SOURCE_MATCHED
    result["quality"] = [
        code for code in leg.get("quality", []) if code != QUALITY_GPS_DISTANCE_FALLBACK
    ]

    for energy_key, consumption_key in (
        ("electric_energy_kwh", "electric_consumption_kwh_100km"),
        ("fuel_consumed_l", "fuel_consumption_l_100km"),
    ):
        energy = leg.get(energy_key)
        if isinstance(energy, (int, float)) and not isinstance(energy, bool):
            result[consumption_key] = round(
                float(energy) / (distance_m / 1000.0) * 100.0, 1
            )
        else:
            result[consumption_key] = None

    return result


def _carrier_gain(
    *,
    binding: EntityBinding | None,
    series: Sequence[TimedValue],
    capacity: float | None,
    kind: str,
    start: datetime,
    end: datetime,
    tolerance_s: float,
) -> tuple[bool, float | None, float | None]:
    """Return (detected, percent_gain, amount_gain) for a stop interval."""
    if binding is None:
        return False, None, None

    start_value = _boundary_value(
        series,
        start,
        tolerance_s,
        start=True,
        lookback_s=0.0,
    )
    end_value = _boundary_value(
        series,
        end,
        tolerance_s,
        start=False,
        lookahead_s=30.0,
    )
    if start_value is None or end_value is None:
        return False, None, None

    delta = end_value - start_value
    if delta <= 0:
        return False, None, None

    unit = normalize_unit(binding.unit)
    if unit in _PERCENT_UNITS or (
        not unit and capacity is not None and max(start_value, end_value) <= 100
    ):
        percent = delta
        amount = (
            delta / 100.0 * capacity if capacity is not None and capacity > 0 else None
        )
        if kind == "electric":
            if amount is not None:
                detected = (
                    percent >= CHARGING_MIN_PERCENT and amount >= CHARGING_MIN_KWH
                )
            else:
                detected = percent >= CHARGING_PCT_ONLY_MIN_PERCENT
        else:
            if amount is not None:
                detected = percent >= REFUEL_MIN_PERCENT and amount >= REFUEL_MIN_LITERS
            else:
                detected = percent >= REFUEL_MIN_PERCENT
        return (
            detected,
            round(percent, 1),
            round(amount, 2) if amount is not None else None,
        )

    if kind == "electric" and unit in _ENERGY_UNITS_TO_KWH:
        amount = delta * _ENERGY_UNITS_TO_KWH[unit]
        return amount >= CHARGING_MIN_KWH, None, round(amount, 3)
    if kind == "fuel" and unit in _VOLUME_UNITS_TO_L:
        amount = delta * _VOLUME_UNITS_TO_L[unit]
        return amount >= REFUEL_VOLUME_ONLY_MIN_LITERS, None, round(amount, 2)

    if not unit:
        if kind == "electric":
            return delta >= CHARGING_MIN_KWH, None, round(delta, 3)
        return delta >= REFUEL_VOLUME_ONLY_MIN_LITERS, None, round(delta, 2)

    return False, None, None


def build_stop(
    vehicle: VehicleConfig,
    stop_id: str,
    stop: DetectedStop,
    *,
    battery_series: Sequence[TimedValue],
    fuel_series: Sequence[TimedValue],
    tolerance_s: float = BOUNDARY_TOLERANCE_S,
) -> dict[str, Any]:
    """Build the persisted representation and charging/refuelling flags of a stop."""
    electric_detected = False
    electric_percent: float | None = None
    electric_kwh: float | None = None
    if vehicle.vehicle_type in (VEHICLE_TYPE_EV, VEHICLE_TYPE_PHEV):
        (
            electric_detected,
            electric_percent,
            electric_kwh,
        ) = _carrier_gain(
            binding=vehicle.bindings.get(ROLE_BATTERY_LEVEL),
            series=battery_series,
            capacity=vehicle.usable_battery_kwh,
            kind="electric",
            start=stop.start,
            end=stop.end,
            tolerance_s=tolerance_s,
        )

    fuel_detected = False
    fuel_percent: float | None = None
    fuel_liters: float | None = None
    if vehicle.vehicle_type in (VEHICLE_TYPE_ICE, VEHICLE_TYPE_PHEV):
        (
            fuel_detected,
            fuel_percent,
            fuel_liters,
        ) = _carrier_gain(
            binding=vehicle.bindings.get(ROLE_FUEL_LEVEL),
            series=fuel_series,
            capacity=vehicle.tank_capacity_l,
            kind="fuel",
            start=stop.start,
            end=stop.end,
            tolerance_s=tolerance_s,
        )

    if electric_detected and fuel_detected:
        kind = STOP_KIND_BOTH
    elif electric_detected:
        kind = STOP_KIND_CHARGING
    elif fuel_detected:
        kind = STOP_KIND_REFUELING
    else:
        kind = STOP_KIND_STOP

    duration_s = (stop.end - stop.start).total_seconds()
    charging_power_kw = None
    if electric_detected and electric_kwh is not None and duration_s > 0:
        charging_power_kw = round(electric_kwh / (duration_s / 3600.0), 1)

    return {
        "id": stop_id,
        "vehicle_id": vehicle.vehicle_id,
        "start": stop.start.astimezone(UTC).isoformat(),
        "end": stop.end.astimezone(UTC).isoformat(),
        "duration_s": round(duration_s, 1),
        "latitude": stop.start_point.latitude,
        "longitude": stop.start_point.longitude,
        "start_point": [
            stop.start_point.latitude,
            stop.start_point.longitude,
        ],
        "end_point": [stop.end_point.latitude, stop.end_point.longitude],
        "kind": kind,
        "electric_gain_pct": electric_percent if electric_detected else None,
        "electric_gain_kwh": electric_kwh if electric_detected else None,
        "fuel_gain_pct": fuel_percent if fuel_detected else None,
        "fuel_gain_l": fuel_liters if fuel_detected else None,
        "charging_power_kw": charging_power_kw,
    }
