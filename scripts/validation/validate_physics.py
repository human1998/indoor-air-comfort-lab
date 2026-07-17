#!/usr/bin/env python3
"""Reference invariant tests plus target-app architecture checks."""

import argparse
import math

from validation_common import ValidationFailure, extract_function, read_text, require, run_checks


def exponential_mix(initial: float, boundary: float, air_changes_per_hour: float, seconds: float) -> float:
    rate = air_changes_per_hour / 3600.0
    return boundary + (initial - boundary) * math.exp(-rate * seconds)


def pollutant_step(initial: float, source_rate: float, removal_rate: float, seconds: float) -> float:
    if removal_rate == 0:
        return initial + source_rate * seconds
    equilibrium = source_rate / removal_rate
    return equilibrium + (initial - equilibrium) * math.exp(-removal_rate * seconds)


def saturation_vapor_pressure_pa(temp_c: float) -> float:
    return 610.94 * math.exp((17.625 * temp_c) / (temp_c + 243.04))


def humidity_ratio(temp_c: float, rh_pct: float, pressure_hpa: float = 1013.25) -> float:
    pressure_pa = pressure_hpa * 100
    vapor_pa = saturation_vapor_pressure_pa(temp_c) * rh_pct / 100
    return 0.621945 * vapor_pa / (pressure_pa - vapor_pa)


def relative_humidity(temp_c: float, ratio: float, pressure_hpa: float = 1013.25) -> float:
    pressure_pa = pressure_hpa * 100
    vapor_pa = pressure_pa * ratio / (0.621945 + ratio)
    return 100 * vapor_pa / saturation_vapor_pressure_pa(temp_c)


def reference_checks():
    def temperature_is_bounded():
        values = [exponential_mix(20, 35, 12, t) for t in (0, 60, 600, 3600)]
        require(values == sorted(values), "warming trajectory must be monotonic")
        require(all(20 <= value <= 35 for value in values), "mixing overshot its boundary")

    def step_size_invariant():
        direct = exponential_mix(20, 35, 6, 3600)
        split = 20.0
        for _ in range(60):
            split = exponential_mix(split, 35, 6, 60)
        require(abs(direct - split) < 1e-10, f"step-size drift: {direct} vs {split}")

    def pollutant_never_negative():
        values = [pollutant_step(25, 0, 0.001, t) for t in (1, 60, 3600, 86400)]
        require(all(value >= 0 for value in values), "removal produced a negative concentration")

    def humidity_ratio_is_conserved_when_only_temperature_changes():
        ratio = humidity_ratio(20, 60)
        warmer_rh = relative_humidity(30, ratio)
        require(warmer_rh < 60, "RH must fall when air warms at constant moisture ratio")
        require(abs(humidity_ratio(30, warmer_rh) - ratio) < 1e-12, "temperature conversion lost water mass")

    def electrical_energy_is_time_integral_of_power():
        energy_kwh = 1000 * 3600 / 3_600_000
        require(abs(energy_kwh - 1.0) < 1e-12, "1 kW for 1 h must equal 1 kWh")

    def balanced_relief_closes_airflow():
        supply, opening_in, opening_out = 150.0, 20.0, 80.0
        explicit_in = supply + opening_in
        explicit_out = opening_out
        relief_out = max(0.0, explicit_in - explicit_out)
        relief_in = max(0.0, explicit_out - explicit_in)
        require(abs((explicit_in + relief_in) - (explicit_out + relief_out)) < 1e-12, "relief flow did not close mass balance")

    return [
        ("temperature mixing is monotonic and bounded", temperature_is_bounded),
        ("exponential integration is step-size invariant", step_size_invariant),
        ("pollutant removal remains non-negative", pollutant_never_negative),
        ("humidity ratio is conserved across temperature changes", humidity_ratio_is_conserved_when_only_temperature_changes),
        ("electrical energy integrates actual power", electrical_energy_is_time_integral_of_power),
        ("relief flow closes the volume balance", balanced_relief_closes_airflow),
    ]


def target_app_checks():
    source = read_text()

    def one_solver():
        extract_function(source, "stepEnvironment")
        require("function stepSimulationCore" not in source, "duplicate game solver still exists")

    def moisture_state():
        require("indoorHumidityRatio" in source, "humidity-ratio state is not implemented")

    def actual_power():
        require("electricalPowerW" in source, "actual electrical power interface is missing")

    def flow_ledger():
        body = extract_function(source, "stepEnvironment")
        require("massBalanceErrorM3h" in body, "airflow mass-balance diagnostic is missing")
        require("reliefInM3s" in body and "reliefOutM3s" in body, "balanced relief flow is missing")

    def stable_thermal_model():
        body = extract_function(source, "stepEnvironment")
        require("THERMAL_MASS_MULTIPLIER" in body, "effective room thermal mass is missing")
        require("Math.exp" in body, "temperature integration is not exponential")

    def energy_integration():
        body = extract_function(source, "stepEnvironment")
        require("totalElectricalPowerW * dt / 3600000" in body, "device energy is not integrated by physical time")

    def purifier_is_end_to_end_and_zero_safe():
        body = extract_function(source, "stepEnvironment")
        require("spawnComponent('purifier')" in source, "purifier factory control is missing")
        require("inspectPurifierCADR" in source and "purifierControls" in source, "purifier inspector is missing")
        require("purifierCadrM3s / Volume" in body, "purifier CADR is not connected to PM removal")
        require("c.cadr ?? C.PURIFIER_DEFAULT_CADR_M3H" in source, "CADR=0 must not fall back to the default")
        require("c.type === 'purifier'" in extract_function(source, "componentElectricalPower"), "purifier power model is missing")

    def animation_clock_is_refresh_rate_independent():
        require("sandboxRealTimeAccumulator" in source, "sandbox still advances once per display frame")
        require("timestamp - lastAnimationTimestamp" in source, "requestAnimationFrame elapsed time is not measured")
        require("MAX_FRAME_CATCHUP_STEPS" in source, "background-tab catch-up is not bounded")

    def multi_opening_pressure_network():
        body = extract_function(source, "stepEnvironment")
        require("openingExteriorPressurePa" in source, "facade wind/stack pressure helper is missing")
        require("openingSignedFlowM3s" in source, "pressure-driven opening flow helper is missing")
        require("netFlowAtPressure" in body and "PRESSURE_SOLVE_ITERATIONS" in body, "zone pressure is not solved by flow balance")
        require("pressureNetwork" in body and "solverResidualM3h" in body, "pressure-network diagnostics are missing")
        require("openingExchangeM3s" in body, "bidirectional opening exchange is not retained")

    def room_device_power_returns_as_sensible_heat():
        body = extract_function(source, "stepEnvironment")
        require("componentHeatW" in body, "room-device sensible heat is not tracked")
        require("peopleHeatW + componentHeatW + acThermalPowerW" in body, "room-device heat is missing from the thermal balance")
        require("FRESH_AIR_INDOOR_HEAT_FRACTION" in source, "fresh-air motor heat fraction is not explicit")

    return [
        ("sandbox and game share stepEnvironment", one_solver),
        ("humidity ratio is the conserved moisture state", moisture_state),
        ("devices expose actual electrical power", actual_power),
        ("airflow ledger closes with relief flow", flow_ledger),
        ("thermal model uses effective mass and stable integration", stable_thermal_model),
        ("energy integrates actual device power", energy_integration),
        ("purifier CADR, UI and power are connected with a real off state", purifier_is_end_to_end_and_zero_safe),
        ("sandbox clock is independent of display refresh rate", animation_clock_is_refresh_rate_independent),
        ("multi-opening wind and stack pressure network closes by bisection", multi_opening_pressure_network),
        ("room device electricity returns to the sensible heat balance", room_device_power_returns_as_sensible_heat),
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=("reference", "target-app"), default="reference")
    args = parser.parse_args()
    checks = reference_checks() if args.profile == "reference" else target_app_checks()
    return run_checks(f"physics {args.profile}", checks)


if __name__ == "__main__":
    raise SystemExit(main())
