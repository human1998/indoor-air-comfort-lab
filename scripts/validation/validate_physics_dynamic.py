#!/usr/bin/env python3
"""Run independent Phase 2 dynamic physics reference checks."""

from __future__ import annotations

import math

from physics_reference import (
    AirflowLedger,
    PressureOpening,
    co2_exponential_ppm,
    condense_to_saturation,
    pm_cadr_exponential_ug_m3,
    solve_zone_pressure_pa,
    temperature_first_order_c,
)
from validation_common import require, run_checks


def dynamic_checks():
    def co2_matches_exponential_solution():
        actual = co2_exponential_ppm(1000.0, 400.0, 0.5, 7200.0)
        expected = 400.0 + 600.0 * math.exp(-1.0)
        require(abs(actual - expected) < 1e-10, f"CO2 mismatch: {actual} vs {expected}")

        with_generation = co2_exponential_ppm(400.0, 400.0, 1.0, 3600.0, 0.1)
        equilibrium = 400.0 + 0.1 / (1.0 / 3600.0)
        expected_generation = equilibrium + (400.0 - equilibrium) * math.exp(-1.0)
        require(abs(with_generation - expected_generation) < 1e-10, "CO2 source term is not conserved")

    def pm_matches_cadr_exponential_solution():
        actual = pm_cadr_exponential_ug_m3(100.0, 3600.0, volume_m3=30.0, cadr_m3_h=150.0)
        expected = 100.0 * math.exp(-5.0)
        require(abs(actual - expected) < 1e-10, f"PM/CADR mismatch: {actual} vs {expected}")
        require(actual >= 0.0, "PM removal produced a negative concentration")

    def temperature_is_monotonic_and_bounded():
        times = (0.0, 60.0, 600.0, 3600.0, 14400.0)
        warming = [temperature_first_order_c(20.0, 35.0, 1800.0, seconds) for seconds in times]
        cooling = [temperature_first_order_c(30.0, 5.0, 1800.0, seconds) for seconds in times]
        require(warming == sorted(warming), "warming trajectory is not monotonic")
        require(cooling == sorted(cooling, reverse=True), "cooling trajectory is not monotonic")
        require(all(20.0 <= value <= 35.0 for value in warming), "warming crossed its boundary")
        require(all(5.0 <= value <= 30.0 for value in cooling), "cooling crossed its boundary")

    def exact_steps_are_dt_invariant():
        duration = 3600.0

        direct_co2 = co2_exponential_ppm(1200.0, 420.0, 1.25, duration, 0.04)
        split_co2 = 1200.0
        for _ in range(360):
            split_co2 = co2_exponential_ppm(split_co2, 420.0, 1.25, 10.0, 0.04)
        require(abs(direct_co2 - split_co2) < 1e-9, "CO2 result depends on dt")

        direct_pm = pm_cadr_exponential_ug_m3(80.0, duration, 45.0, 180.0, 0.2, 0.001)
        split_pm = 80.0
        for _ in range(60):
            split_pm = pm_cadr_exponential_ug_m3(split_pm, 60.0, 45.0, 180.0, 0.2, 0.001)
        require(abs(direct_pm - split_pm) < 1e-9, "PM result depends on dt")

        direct_temp = temperature_first_order_c(22.0, 36.0, 2400.0, duration)
        split_temp = 22.0
        for _ in range(120):
            split_temp = temperature_first_order_c(split_temp, 36.0, 2400.0, 30.0)
        require(abs(direct_temp - split_temp) < 1e-10, "temperature result depends on dt")

    def condensation_conserves_water_mass():
        initial_water_kg = 0.030
        result = condense_to_saturation(5.0, initial_water_kg, dry_air_kg=1.0)
        require(result.condensate_kg > 0.0, "supersaturated case did not condense")
        require(result.relative_humidity_pct <= 100.0 + 1e-10, "RH exceeded saturation")
        final_total = result.retained_water_kg + result.condensate_kg
        require(abs(final_total - initial_water_kg) < 1e-12, "condensation lost water mass")
        require(abs(result.humidity_ratio - result.retained_water_kg) < 1e-12, "humidity ratio ledger is inconsistent")

    def airflow_ledger_has_required_structure_and_closes():
        ledger = AirflowLedger(
            mechanical_supply_m3h=150.0,
            mechanical_exhaust_m3h=20.0,
            opening_in_m3h=15.0,
            opening_out_m3h=65.0,
            leakage_out_m3h=10.0,
            exchange_m3h=90.0,
        ).close_with_relief()
        data = ledger.to_dict()
        required = {
            "mechanical_supply_m3h", "mechanical_exhaust_m3h",
            "opening_in_m3h", "opening_out_m3h",
            "leakage_in_m3h", "leakage_out_m3h",
            "exchange_m3h", "relief_in_m3h", "relief_out_m3h",
            "total_in_m3h", "total_out_m3h", "mass_balance_error_m3h",
        }
        require(required.issubset(data), f"flow ledger missing fields: {sorted(required - data.keys())}")
        require(abs(data["mass_balance_error_m3h"]) < 1e-12, "flow ledger did not close")
        require(abs(data["total_in_m3h"] - data["total_out_m3h"]) < 1e-12, "inflow and outflow differ")
        require(data["exchange_m3h"] == 90.0, "bidirectional exchange must remain separate from net flow")

    def pressure_network_resolves_crossflow_and_mechanical_supply():
        opposed = solve_zone_pressure_pa((PressureOpening(0.8, 3.0), PressureOpening(0.8, -2.0)))
        require(opposed.signed_opening_flows_m3s[0] > 0, "windward opening must admit air")
        require(opposed.signed_opening_flows_m3s[1] < 0, "leeward opening must exhaust air")
        require(abs(opposed.residual_m3s) < 1e-7, "crossflow pressure residual is too large")
        require(abs(opposed.zone_pressure_pa) <= 100, "zone pressure exceeded its bound")

        supply_m3s = 150.0 / 3600.0
        one_opening = solve_zone_pressure_pa((PressureOpening(1.2, 4.0),), supply_m3s)
        require(one_opening.signed_opening_flows_m3s[0] < 0, "single opening must relieve mechanical supply")
        require(abs(one_opening.signed_opening_flows_m3s[0] + supply_m3s) < 1e-7, "single-opening mechanical balance is wrong")
        require(abs(one_opening.residual_m3s) < 1e-7, "single-opening pressure residual is too large")

        saturated = solve_zone_pressure_pa((PressureOpening(0.001, 0.0),), 5.0)
        require(saturated.saturated, "capacity-limited pressure solve must report saturation")
        require(abs(saturated.zone_pressure_pa) <= 100, "saturated solve exceeded pressure bound")

    return [
        ("CO2 follows the analytical exponential solution", co2_matches_exponential_solution),
        ("PM removal follows the CADR exponential solution", pm_matches_cadr_exponential_solution),
        ("temperature approaches a fixed boundary monotonically", temperature_is_monotonic_and_bounded),
        ("exact integration is invariant to dt partitioning", exact_steps_are_dt_invariant),
        ("condensation conserves water mass and caps RH", condensation_conserves_water_mass),
        ("airflow ledger exposes fields and closes mass balance", airflow_ledger_has_required_structure_and_closes),
        ("multi-opening pressure network closes crossflow and mechanical supply", pressure_network_resolves_crossflow_and_mechanical_supply),
    ]


def main() -> int:
    return run_checks("physics dynamic reference", dynamic_checks())


if __name__ == "__main__":
    raise SystemExit(main())
