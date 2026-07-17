#!/usr/bin/env python3
"""Dependency-free analytical references for the Phase 2 environment solver.

The functions in this module deliberately avoid application state and UI code.
They provide exact solutions and small conservation ledgers that dynamic tests
can use as an independent oracle.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import math


SECONDS_PER_HOUR = 3600.0
WATER_DRY_AIR_MOLAR_MASS_RATIO = 0.621945
AIR_DENSITY_KG_M3 = 1.2
OPENING_DISCHARGE_COEFFICIENT = 0.61
MAX_OPENING_VELOCITY_M_S = 1.5


def first_order_exact(
    initial: float,
    boundary: float,
    rate_per_second: float,
    seconds: float,
    source_per_second: float = 0.0,
) -> float:
    """Solve ``dx/dt = rate*(boundary-x) + source`` exactly."""
    if seconds < 0:
        raise ValueError("seconds must be non-negative")
    if rate_per_second < 0:
        raise ValueError("rate_per_second must be non-negative")
    if rate_per_second == 0:
        return initial + source_per_second * seconds
    equilibrium = boundary + source_per_second / rate_per_second
    return equilibrium + (initial - equilibrium) * math.exp(-rate_per_second * seconds)


def co2_exponential_ppm(
    initial_ppm: float,
    outdoor_ppm: float,
    air_changes_per_hour: float,
    seconds: float,
    generation_ppm_per_second: float = 0.0,
) -> float:
    """Exact well-mixed single-zone CO2 response."""
    return first_order_exact(
        initial_ppm,
        outdoor_ppm,
        air_changes_per_hour / SECONDS_PER_HOUR,
        seconds,
        generation_ppm_per_second,
    )


def pm_cadr_exponential_ug_m3(
    initial_ug_m3: float,
    seconds: float,
    volume_m3: float,
    cadr_m3_h: float,
    deposition_per_hour: float = 0.0,
    source_ug_m3_s: float = 0.0,
) -> float:
    """Exact indoor PM response to CADR, deposition and a constant source."""
    if volume_m3 <= 0:
        raise ValueError("volume_m3 must be positive")
    removal_per_second = (cadr_m3_h / volume_m3 + deposition_per_hour) / SECONDS_PER_HOUR
    return first_order_exact(
        initial_ug_m3,
        0.0,
        removal_per_second,
        seconds,
        source_ug_m3_s,
    )


def temperature_first_order_c(
    initial_c: float,
    boundary_c: float,
    time_constant_seconds: float,
    seconds: float,
) -> float:
    """Exact one-node temperature response to a fixed boundary."""
    if time_constant_seconds <= 0:
        raise ValueError("time_constant_seconds must be positive")
    return first_order_exact(initial_c, boundary_c, 1.0 / time_constant_seconds, seconds)


def saturation_vapor_pressure_pa(temp_c: float) -> float:
    """Magnus saturation pressure over liquid water."""
    if temp_c <= -243.04:
        raise ValueError("temperature is outside the Magnus equation domain")
    return 610.94 * math.exp((17.625 * temp_c) / (temp_c + 243.04))


def saturation_humidity_ratio(temp_c: float, pressure_pa: float = 101325.0) -> float:
    saturation_pa = saturation_vapor_pressure_pa(temp_c)
    if pressure_pa <= saturation_pa:
        raise ValueError("pressure must exceed saturation vapor pressure")
    return WATER_DRY_AIR_MOLAR_MASS_RATIO * saturation_pa / (pressure_pa - saturation_pa)


def relative_humidity_pct(temp_c: float, humidity_ratio: float, pressure_pa: float = 101325.0) -> float:
    if humidity_ratio < 0:
        raise ValueError("humidity_ratio must be non-negative")
    vapor_pa = pressure_pa * humidity_ratio / (WATER_DRY_AIR_MOLAR_MASS_RATIO + humidity_ratio)
    return 100.0 * vapor_pa / saturation_vapor_pressure_pa(temp_c)


@dataclass(frozen=True)
class CondensationResult:
    humidity_ratio: float
    retained_water_kg: float
    condensate_kg: float
    relative_humidity_pct: float


def condense_to_saturation(
    temp_c: float,
    water_vapor_kg: float,
    dry_air_kg: float,
    pressure_pa: float = 101325.0,
) -> CondensationResult:
    """Cap vapor at saturation and return an explicit water-mass ledger."""
    if water_vapor_kg < 0:
        raise ValueError("water_vapor_kg must be non-negative")
    if dry_air_kg <= 0:
        raise ValueError("dry_air_kg must be positive")
    initial_ratio = water_vapor_kg / dry_air_kg
    final_ratio = min(initial_ratio, saturation_humidity_ratio(temp_c, pressure_pa))
    retained = final_ratio * dry_air_kg
    condensate = water_vapor_kg - retained
    rh = min(100.0, relative_humidity_pct(temp_c, final_ratio, pressure_pa))
    return CondensationResult(final_ratio, retained, condensate, rh)


@dataclass(frozen=True)
class AirflowLedger:
    """Volumetric flow ledger; all fields use m3/h."""

    mechanical_supply_m3h: float = 0.0
    mechanical_exhaust_m3h: float = 0.0
    opening_in_m3h: float = 0.0
    opening_out_m3h: float = 0.0
    leakage_in_m3h: float = 0.0
    leakage_out_m3h: float = 0.0
    exchange_m3h: float = 0.0
    relief_in_m3h: float = 0.0
    relief_out_m3h: float = 0.0
    mass_balance_error_m3h: float = 0.0

    @property
    def total_in_m3h(self) -> float:
        return self.mechanical_supply_m3h + self.opening_in_m3h + self.leakage_in_m3h + self.relief_in_m3h

    @property
    def total_out_m3h(self) -> float:
        return self.mechanical_exhaust_m3h + self.opening_out_m3h + self.leakage_out_m3h + self.relief_out_m3h

    def close_with_relief(self) -> "AirflowLedger":
        """Add one-way relief flow so incompressible zone volume closes."""
        imbalance = self.total_in_m3h - self.total_out_m3h
        closed = replace(
            self,
            relief_in_m3h=self.relief_in_m3h + max(0.0, -imbalance),
            relief_out_m3h=self.relief_out_m3h + max(0.0, imbalance),
        )
        return replace(closed, mass_balance_error_m3h=closed.total_in_m3h - closed.total_out_m3h)

    def to_dict(self) -> dict[str, float]:
        data = asdict(self)
        data["total_in_m3h"] = self.total_in_m3h
        data["total_out_m3h"] = self.total_out_m3h
        return data


@dataclass(frozen=True)
class PressureOpening:
    """One exterior opening for a single-zone pressure-network reference."""

    area_m2: float
    exterior_pressure_pa: float


@dataclass(frozen=True)
class PressureNetworkResult:
    zone_pressure_pa: float
    signed_opening_flows_m3s: tuple[float, ...]
    residual_m3s: float
    saturated: bool


def signed_opening_flow_m3s(
    opening: PressureOpening,
    zone_pressure_pa: float,
    air_density_kg_m3: float = AIR_DENSITY_KG_M3,
) -> float:
    """Return positive flow into the zone and negative flow out."""
    if opening.area_m2 < 0:
        raise ValueError("opening area must be non-negative")
    delta_pa = opening.exterior_pressure_pa - zone_pressure_pa
    if opening.area_m2 == 0 or abs(delta_pa) < 1e-12:
        return 0.0
    velocity = min(
        MAX_OPENING_VELOCITY_M_S,
        OPENING_DISCHARGE_COEFFICIENT * math.sqrt(2.0 * abs(delta_pa) / air_density_kg_m3),
    )
    return math.copysign(opening.area_m2 * velocity, delta_pa)


def solve_zone_pressure_pa(
    openings: tuple[PressureOpening, ...],
    net_mechanical_m3s: float = 0.0,
    pressure_limit_pa: float = 100.0,
    iterations: int = 50,
) -> PressureNetworkResult:
    """Solve ``mechanical + sum(opening flow) = 0`` by monotonic bisection."""
    if pressure_limit_pa <= 0 or iterations <= 0:
        raise ValueError("pressure limit and iterations must be positive")

    def residual(pressure_pa: float) -> float:
        return net_mechanical_m3s + sum(signed_opening_flow_m3s(item, pressure_pa) for item in openings)

    low, high = -pressure_limit_pa, pressure_limit_pa
    low_residual, high_residual = residual(low), residual(high)
    saturated = False
    if not openings:
        pressure = math.copysign(min(pressure_limit_pa, 4.0 * (abs(net_mechanical_m3s) / 0.02) ** 2), net_mechanical_m3s) if net_mechanical_m3s else 0.0
        saturated = bool(net_mechanical_m3s)
    elif low_residual < 0:
        pressure, saturated = low, True
    elif high_residual > 0:
        pressure, saturated = high, True
    else:
        pressure = 0.0
        for _ in range(iterations):
            pressure = (low + high) / 2.0
            value = residual(pressure)
            if abs(value) < 1e-9:
                break
            if value > 0:
                low = pressure
            else:
                high = pressure

    flows = tuple(signed_opening_flow_m3s(item, pressure) for item in openings)
    return PressureNetworkResult(pressure, flows, net_mechanical_m3s + sum(flows), saturated)
