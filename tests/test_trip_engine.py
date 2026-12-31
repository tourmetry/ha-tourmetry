"""Tests for the pure trip detection and metrics engine."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from custom_components.tourmetry.const import (
    MIN_TRIP_DISTANCE_M,
    MIN_TRIP_DURATION_S,
    QUALITY_CAPACITY_MISSING,
    QUALITY_ENERGY_DELTA_INVALID,
    QUALITY_GPS_DISTANCE_FALLBACK,
    QUALITY_LEVEL_MISSING,
    QUALITY_ODOMETER_INVALID,
    QUALITY_ODOMETER_MISSING,
    ROLE_BATTERY_LEVEL,
    ROLE_FUEL_LEVEL,
    ROLE_ODOMETER,
    ROLE_TRACKER,
    STOP_KIND_BOTH,
    STOP_KIND_CHARGING,
    STOP_KIND_REFUELING,
    STOP_KIND_STOP,
    VEHICLE_TYPE_EV,
    VEHICLE_TYPE_ICE,
    VEHICLE_TYPE_PHEV,
)
from custom_components.tourmetry.models import EntityBinding, VehicleConfig
from custom_components.tourmetry.trip_engine import (
    DetectedLeg,
    DetectedStop,
    TimedValue,
    TrackPoint,
    apply_leg_splits,
    apply_matched_distance,
    build_leg,
    build_stop,
    compact_track,
    detect_legs,
    detect_stop_episodes,
    haversine_m,
    nearest_series_value,
    split_detected_leg,
)

BASE = datetime(2026, 12, 27, 8, 0, tzinfo=UTC)


def _at(minutes: float, seconds: float = 0) -> datetime:
    return BASE + timedelta(minutes=minutes, seconds=seconds)


def _binding(
    role: str,
    *,
    unit: str | None = None,
    fields: tuple[str, ...] | None = None,
) -> EntityBinding:
    entity_domain = "device_tracker" if role == ROLE_TRACKER else "sensor"
    return EntityBinding.create(
        role=role,
        entity_id=f"{entity_domain}.car_{role}",
        measurement=(
            f"{entity_domain}.car_{role}" if role == ROLE_TRACKER else (unit or "value")
        ),
        fields=fields
        or (("latitude", "longitude") if role == ROLE_TRACKER else ("value",)),
        unit=unit,
    )


def _vehicle(
    vehicle_type: str = VEHICLE_TYPE_EV,
    *,
    battery_kwh: float | None = 90.0,
    tank_l: float | None = None,
    roles: tuple[str, ...] = (ROLE_TRACKER, ROLE_ODOMETER, ROLE_BATTERY_LEVEL),
) -> VehicleConfig:
    units = {
        ROLE_TRACKER: None,
        ROLE_ODOMETER: "km",
        ROLE_BATTERY_LEVEL: "%",
        ROLE_FUEL_LEVEL: "%",
    }
    bindings = {role: _binding(role, unit=units[role]) for role in roles}
    return VehicleConfig(
        vehicle_id="vehicle-1",
        name="Test Car",
        vehicle_type=vehicle_type,
        usable_battery_kwh=battery_kwh,
        tank_capacity_l=tank_l,
        bindings=bindings,
    )


def _series(values: list[tuple[datetime, float]]) -> list[TimedValue]:
    return [TimedValue(timestamp=timestamp, value=value) for timestamp, value in values]


def _leg(start: datetime, end: datetime) -> DetectedLeg:
    return DetectedLeg(
        start=start,
        end=end,
        points=(
            TrackPoint(timestamp=start, latitude=50.0, longitude=9.0),
            TrackPoint(timestamp=end, latitude=50.09, longitude=9.0),
        ),
    )


def test_haversine_distance() -> None:
    assert haversine_m(50.0, 9.0, 50.0, 9.0) == 0
    # One degree of latitude is roughly 111 km.
    distance = haversine_m(50.0, 9.0, 51.0, 9.0)
    assert 111_000 < distance < 112_000


def test_compact_track_keeps_first_and_last_of_repeated_coordinates() -> None:
    points = [
        TrackPoint(timestamp=_at(0), latitude=50.0, longitude=9.0),
        TrackPoint(timestamp=_at(1), latitude=50.0, longitude=9.0),
        TrackPoint(timestamp=_at(2), latitude=50.0, longitude=9.0),
        TrackPoint(timestamp=_at(3), latitude=50.01, longitude=9.0),
    ]

    compact = compact_track(points)

    assert [(point.timestamp, point.latitude) for point in compact] == [
        (_at(0), 50.0),
        (_at(2), 50.0),
        (_at(3), 50.01),
    ]


def test_detect_legs_default_threshold_allows_pause_up_to_15_minutes() -> None:
    points = [
        TrackPoint(timestamp=_at(0), latitude=50.0, longitude=9.0),
        TrackPoint(timestamp=_at(5), latitude=50.01, longitude=9.0),
        TrackPoint(timestamp=_at(16), latitude=50.01, longitude=9.0),
        TrackPoint(timestamp=_at(21), latitude=50.02, longitude=9.0),
        TrackPoint(timestamp=_at(40), latitude=50.02, longitude=9.0),
        TrackPoint(timestamp=_at(45), latitude=50.03, longitude=9.0),
    ]

    legs = detect_legs(points)

    assert len(legs) == 2
    assert legs[0].start == _at(0)
    assert legs[0].end == _at(21)
    assert legs[1].start == _at(40)
    assert legs[1].end == _at(45)


def test_detect_legs_splits_at_long_stops() -> None:
    points = [
        TrackPoint(timestamp=_at(0), latitude=50.0, longitude=9.0),
        TrackPoint(timestamp=_at(5), latitude=50.0, longitude=9.0),
        TrackPoint(timestamp=_at(10), latitude=50.01, longitude=9.0),
        TrackPoint(timestamp=_at(20), latitude=50.02, longitude=9.0),
        TrackPoint(timestamp=_at(50), latitude=50.02, longitude=9.0),
        TrackPoint(timestamp=_at(60), latitude=50.03, longitude=9.0),
    ]

    legs = detect_legs(points, stop_threshold=timedelta(minutes=10))

    assert len(legs) == 2
    assert legs[0].start == _at(5)
    assert legs[0].end == _at(20)
    assert legs[1].start == _at(50)
    assert legs[1].end == _at(60)


def test_detect_legs_keeps_short_stops_in_same_leg() -> None:
    points = [
        TrackPoint(timestamp=_at(0), latitude=50.0, longitude=9.0),
        TrackPoint(timestamp=_at(2), latitude=50.0, longitude=9.0),
        TrackPoint(timestamp=_at(5), latitude=50.01, longitude=9.0),
        TrackPoint(timestamp=_at(8), latitude=50.01, longitude=9.0),
        TrackPoint(timestamp=_at(11), latitude=50.02, longitude=9.0),
    ]

    legs = detect_legs(points, stop_threshold=timedelta(minutes=10))

    assert len(legs) == 1
    assert legs[0].start == _at(2)
    assert legs[0].end == _at(11)


def test_detect_legs_filters_short_or_tiny_episodes() -> None:
    too_short = [
        TrackPoint(timestamp=_at(0), latitude=50.0, longitude=9.0),
        TrackPoint(timestamp=_at(1), latitude=50.01, longitude=9.0),
    ]
    too_small = [
        TrackPoint(timestamp=_at(0), latitude=50.0, longitude=9.0),
        TrackPoint(timestamp=_at(20), latitude=50.001, longitude=9.0),
    ]

    assert MIN_TRIP_DURATION_S == 120
    assert MIN_TRIP_DISTANCE_M == 300
    assert detect_legs(too_short) == []
    assert detect_legs(too_small) == []


def test_detect_stop_episodes_clusters_nearby_dwells() -> None:
    points = [
        TrackPoint(timestamp=_at(0), latitude=49.9117, longitude=10.90169),
        TrackPoint(timestamp=_at(3.35), latitude=49.9117, longitude=10.90169),
        TrackPoint(timestamp=_at(4.2), latitude=49.911, longitude=10.9025),
        TrackPoint(timestamp=_at(6.5), latitude=49.90972, longitude=10.90388),
        TrackPoint(timestamp=_at(11.2), latitude=49.90972, longitude=10.90388),
        TrackPoint(timestamp=_at(40), latitude=50.0, longitude=10.0),
        TrackPoint(timestamp=_at(42), latitude=50.0, longitude=10.0),
    ]

    stops = detect_stop_episodes(points)

    assert len(stops) == 2
    assert stops[0].start == _at(0)
    assert stops[0].end == _at(11.2)
    assert stops[1].start == _at(40)
    assert stops[1].end == _at(42)


def test_detect_stop_episodes_ignores_short_dwells() -> None:
    points = [
        TrackPoint(timestamp=_at(0), latitude=50.0, longitude=9.0),
        TrackPoint(timestamp=_at(1), latitude=50.0, longitude=9.0),
    ]

    assert detect_stop_episodes(points) == []


def test_split_detected_leg_and_apply_splits() -> None:
    leg = DetectedLeg(
        start=_at(0),
        end=_at(12),
        points=tuple(
            TrackPoint(
                timestamp=_at(minute), latitude=50.0 + minute / 1000, longitude=9.0
            )
            for minute in (0, 2, 4, 6, 8, 10, 12)
        ),
    )

    stop_parts = split_detected_leg(leg, _at(4), _at(6))
    assert stop_parts is not None
    assert stop_parts[0].points[-1].timestamp == _at(4)
    assert stop_parts[1].points[0].timestamp == _at(6)
    assert [point.timestamp for point in stop_parts[1].points] == [
        _at(6),
        _at(8),
        _at(10),
        _at(12),
    ]

    point_parts = split_detected_leg(leg, _at(5))
    assert point_parts is not None
    assert point_parts[0].end == _at(4)
    assert point_parts[1].start == _at(6)

    assert split_detected_leg(leg, _at(0)) is None
    assert split_detected_leg(leg, _at(12)) is None
    assert split_detected_leg(leg, _at(1)) is None
    assert split_detected_leg(leg, _at(11)) is None

    split_legs = apply_leg_splits([leg], [(_at(4), _at(6)), (_at(8), None)])
    assert [(item.start, item.end) for item in split_legs] == [
        (_at(0), _at(4)),
        (_at(6), _at(8)),
        (_at(10), _at(12)),
    ]


def test_build_stop_detects_charging_with_energy_and_power() -> None:
    vehicle = _vehicle(VEHICLE_TYPE_EV, battery_kwh=90.0)
    stop = DetectedStop(
        start=_at(10),
        end=_at(30),
        start_point=TrackPoint(timestamp=_at(10), latitude=50.0, longitude=9.0),
        end_point=TrackPoint(timestamp=_at(30), latitude=50.0, longitude=9.0),
    )
    battery = _series([(_at(9), 20.0), (_at(20), 40.0), (_at(30), 57.0)])

    result = build_stop(
        vehicle,
        "stop-1",
        stop,
        battery_series=battery,
        fuel_series=[],
    )

    assert result["kind"] == STOP_KIND_CHARGING
    assert result["duration_s"] == 20 * 60
    assert result["electric_gain_pct"] == 37.0
    assert result["electric_gain_kwh"] == 33.3
    assert result["charging_power_kw"] == 99.9
    assert result["fuel_gain_l"] is None
    assert result["start_point"] == [50.0, 9.0]


def test_build_stop_detects_refueling_and_phev_both() -> None:
    stop = DetectedStop(
        start=_at(10),
        end=_at(20),
        start_point=TrackPoint(timestamp=_at(10), latitude=50.0, longitude=9.0),
        end_point=TrackPoint(timestamp=_at(20), latitude=50.0, longitude=9.0),
    )
    ice = _vehicle(
        VEHICLE_TYPE_ICE,
        tank_l=50.0,
        roles=(ROLE_TRACKER, ROLE_ODOMETER, ROLE_FUEL_LEVEL),
    )
    fuel_only = build_stop(
        ice,
        "stop-ice",
        stop,
        battery_series=[],
        fuel_series=_series([(_at(9), 30.0), (_at(20), 80.0)]),
    )
    assert fuel_only["kind"] == STOP_KIND_REFUELING
    assert fuel_only["fuel_gain_pct"] == 50.0
    assert fuel_only["fuel_gain_l"] == 25.0
    assert fuel_only["electric_gain_kwh"] is None
    assert fuel_only["charging_power_kw"] is None

    phev = _vehicle(
        VEHICLE_TYPE_PHEV,
        battery_kwh=60.0,
        tank_l=50.0,
        roles=(
            ROLE_TRACKER,
            ROLE_ODOMETER,
            ROLE_BATTERY_LEVEL,
            ROLE_FUEL_LEVEL,
        ),
    )
    both = build_stop(
        phev,
        "stop-phev",
        stop,
        battery_series=_series([(_at(9), 40.0), (_at(20), 50.0)]),
        fuel_series=_series([(_at(9), 20.0), (_at(20), 40.0)]),
    )
    assert both["kind"] == STOP_KIND_BOTH
    assert both["electric_gain_kwh"] == 6.0
    assert both["fuel_gain_l"] == 10.0


def test_build_stop_ignores_level_noise_and_handles_missing_capacity() -> None:
    stop = DetectedStop(
        start=_at(10),
        end=_at(20),
        start_point=TrackPoint(timestamp=_at(10), latitude=50.0, longitude=9.0),
        end_point=TrackPoint(timestamp=_at(20), latitude=50.0, longitude=9.0),
    )
    stay = build_stop(
        _vehicle(VEHICLE_TYPE_EV, battery_kwh=90.0),
        "stop-noise",
        stop,
        battery_series=_series([(_at(9), 68.0), (_at(20), 70.0)]),
        fuel_series=[],
    )
    assert stay["kind"] == STOP_KIND_STOP
    assert stay["electric_gain_pct"] is None
    assert stay["electric_gain_kwh"] is None

    no_capacity = build_stop(
        _vehicle(VEHICLE_TYPE_EV, battery_kwh=None),
        "stop-no-capacity",
        stop,
        battery_series=_series([(_at(9), 40.0), (_at(20), 46.0)]),
        fuel_series=[],
    )
    assert no_capacity["kind"] == STOP_KIND_CHARGING
    assert no_capacity["electric_gain_pct"] == 6.0
    assert no_capacity["electric_gain_kwh"] is None
    assert no_capacity["charging_power_kw"] is None


def test_nearest_series_value_respects_tolerance() -> None:
    series = _series([(_at(0), 10.0), (_at(2), 20.0)])

    assert nearest_series_value(series, _at(1), tolerance_s=90) == 10.0
    assert nearest_series_value(series, _at(1), tolerance_s=30) is None
    assert nearest_series_value([], _at(1)) is None


def test_build_leg_ev_uses_odometer_and_soc_capacity() -> None:
    vehicle = _vehicle(VEHICLE_TYPE_EV, battery_kwh=90.0)
    leg = _leg(_at(24), _at(47))
    odometer = _series([(_at(22), 16762.0), (_at(48), 16772.0)])
    battery = _series([(_at(21), 68.0), (_at(46), 63.0)])

    result = build_leg(
        vehicle,
        "leg-1",
        leg,
        odometer_series=odometer,
        battery_series=battery,
        fuel_series=[],
    )

    assert result["distance_source"] == "odometer"
    assert result["distance_m"] == 10_000.0
    assert result["electric_energy_kwh"] == 4.5
    assert result["electric_consumption_kwh_100km"] == 45.0
    assert result["electric_estimated"] is True
    assert result["fuel_consumed_l"] is None
    assert result["fuel_consumption_l_100km"] is None
    assert result["quality"] == []


def test_build_leg_falls_back_to_gps_when_odometer_missing() -> None:
    vehicle = _vehicle(VEHICLE_TYPE_EV, battery_kwh=90.0)
    leg = _leg(_at(20), _at(45))
    battery = _series([(_at(18), 68.0), (_at(44), 63.0)])

    result = build_leg(
        vehicle,
        "leg-1",
        leg,
        odometer_series=[],
        battery_series=battery,
        fuel_series=[],
    )

    assert result["distance_source"] == "gps"
    assert result["distance_m"] == round(result["raw_distance_m"], 1)
    assert QUALITY_GPS_DISTANCE_FALLBACK in result["quality"]
    assert QUALITY_ODOMETER_MISSING in result["quality"]
    assert result["electric_consumption_kwh_100km"] is not None


def test_build_leg_directional_boundary_sampling() -> None:
    vehicle = _vehicle(VEHICLE_TYPE_EV, battery_kwh=90.0)
    start = _at(24, 32)
    end = _at(30, 4)
    leg = _leg(start, end)
    odometer = _series(
        [
            (_at(22, 49), 16762.0),
            (_at(24, 32), 16763.0),
            (_at(28, 33), 16765.0),
            (_at(30, 4), 16765.0),
        ]
    )
    battery = _series(
        [
            (_at(21, 19), 68.0),
            (_at(26, 33), 67.0),
            (_at(28, 33), 66.0),
        ]
    )

    result = build_leg(
        vehicle,
        "leg-1",
        leg,
        odometer_series=odometer,
        battery_series=battery,
        fuel_series=[],
    )

    assert result["odometer_start"] == 16762.0
    assert result["odometer_end"] == 16765.0
    assert result["distance_m"] == 3000.0
    assert result["electric_energy_kwh"] == 1.8
    assert result["electric_consumption_kwh_100km"] == 60.0


def test_build_leg_reports_invalid_odometer_delta() -> None:
    vehicle = _vehicle(VEHICLE_TYPE_EV)
    leg = _leg(_at(20), _at(45))

    result = build_leg(
        vehicle,
        "leg-1",
        leg,
        odometer_series=_series([(_at(20), 200.0), (_at(45), 199.0)]),
        battery_series=_series([(_at(18), 68.0), (_at(44), 63.0)]),
        fuel_series=[],
    )

    assert result["distance_source"] == "gps"
    assert QUALITY_ODOMETER_INVALID in result["quality"]
    assert QUALITY_GPS_DISTANCE_FALLBACK in result["quality"]


def test_build_leg_reports_missing_capacity_and_invalid_energy_delta() -> None:
    leg = _leg(_at(20), _at(45))
    odometer = _series([(_at(20), 100.0), (_at(45), 110.0)])

    no_capacity = build_leg(
        _vehicle(VEHICLE_TYPE_EV, battery_kwh=None),
        "leg-1",
        leg,
        odometer_series=odometer,
        battery_series=_series([(_at(18), 68.0), (_at(44), 63.0)]),
        fuel_series=[],
    )
    assert no_capacity["electric_energy_kwh"] is None
    assert QUALITY_CAPACITY_MISSING in no_capacity["quality"]

    unchanged = build_leg(
        _vehicle(VEHICLE_TYPE_EV, battery_kwh=90.0),
        "leg-2",
        leg,
        odometer_series=odometer,
        battery_series=_series([(_at(18), 50.0), (_at(44), 50.0)]),
        fuel_series=[],
    )
    assert unchanged["electric_energy_kwh"] is None
    assert QUALITY_ENERGY_DELTA_INVALID in unchanged["quality"]

    missing_level = build_leg(
        _vehicle(VEHICLE_TYPE_EV, battery_kwh=90.0),
        "leg-3",
        leg,
        odometer_series=odometer,
        battery_series=[],
        fuel_series=[],
    )
    assert missing_level["electric_energy_kwh"] is None
    assert QUALITY_LEVEL_MISSING in missing_level["quality"]


def test_build_leg_direct_energy_unit_is_not_estimated() -> None:
    vehicle = _vehicle(
        VEHICLE_TYPE_EV,
        battery_kwh=None,
        roles=(ROLE_TRACKER, ROLE_ODOMETER, ROLE_BATTERY_LEVEL),
    )
    battery_binding = _binding(ROLE_BATTERY_LEVEL, unit="kWh")
    vehicle = VehicleConfig(
        vehicle_id=vehicle.vehicle_id,
        name=vehicle.name,
        vehicle_type=vehicle.vehicle_type,
        usable_battery_kwh=None,
        tank_capacity_l=None,
        bindings={**vehicle.bindings, ROLE_BATTERY_LEVEL: battery_binding},
    )

    result = build_leg(
        vehicle,
        "leg-1",
        _leg(_at(20), _at(45)),
        odometer_series=_series([(_at(20), 100.0), (_at(45), 110.0)]),
        battery_series=_series([(_at(18), 50.0), (_at(44), 45.0)]),
        fuel_series=[],
    )

    assert result["electric_energy_kwh"] == 5.0
    assert result["electric_consumption_kwh_100km"] == 50.0
    assert result["electric_estimated"] is False
    assert QUALITY_CAPACITY_MISSING not in result["quality"]


def test_build_leg_ice_and_phev_consumption() -> None:
    leg = _leg(_at(20), _at(40))
    odometer = _series([(_at(20), 100.0), (_at(40), 110.0)])

    ice = build_leg(
        _vehicle(
            VEHICLE_TYPE_ICE,
            tank_l=50.0,
            roles=(ROLE_TRACKER, ROLE_ODOMETER, ROLE_FUEL_LEVEL),
        ),
        "leg-ice",
        leg,
        odometer_series=odometer,
        battery_series=[],
        fuel_series=_series([(_at(18), 80.0), (_at(39), 70.0)]),
    )
    assert ice["fuel_consumed_l"] == 5.0
    assert ice["fuel_consumption_l_100km"] == 50.0
    assert ice["fuel_estimated"] is True
    assert ice["electric_energy_kwh"] is None

    phev = build_leg(
        _vehicle(
            VEHICLE_TYPE_PHEV,
            battery_kwh=60.0,
            tank_l=50.0,
            roles=(
                ROLE_TRACKER,
                ROLE_ODOMETER,
                ROLE_BATTERY_LEVEL,
                ROLE_FUEL_LEVEL,
            ),
        ),
        "leg-phev",
        leg,
        odometer_series=odometer,
        battery_series=_series([(_at(18), 80.0), (_at(39), 74.0)]),
        fuel_series=_series([(_at(18), 60.0), (_at(39), 56.0)]),
    )
    assert phev["electric_energy_kwh"] == 3.6
    assert phev["electric_consumption_kwh_100km"] == 36.0
    assert phev["fuel_consumed_l"] == 2.0
    assert phev["fuel_consumption_l_100km"] == 20.0


def test_apply_matched_distance_recalculates_phev_and_respects_odometer() -> None:
    leg = {
        "distance_m": 2000.0,
        "distance_source": "gps",
        "raw_distance_m": 2000.0,
        "electric_energy_kwh": 3.6,
        "electric_consumption_kwh_100km": 180.0,
        "fuel_consumed_l": 2.0,
        "fuel_consumption_l_100km": 100.0,
        "quality": ["gps_distance_fallback", "level_missing"],
    }

    matched = apply_matched_distance(leg, 3000.0)
    assert matched["distance_m"] == 3000.0
    assert matched["distance_source"] == "matched"
    assert matched["raw_distance_m"] == 2000.0
    assert matched["electric_energy_kwh"] == 3.6
    assert matched["electric_consumption_kwh_100km"] == 120.0
    assert matched["fuel_consumed_l"] == 2.0
    assert matched["fuel_consumption_l_100km"] == 66.7
    assert matched["quality"] == ["level_missing"]
    assert leg["distance_m"] == 2000.0
    assert leg["distance_source"] == "gps"

    odometer = {**leg, "distance_m": 2100.0, "distance_source": "odometer"}
    unchanged = apply_matched_distance(odometer, 3000.0)
    assert unchanged == odometer

    invalid = apply_matched_distance(leg, 0.0)
    assert invalid == leg
