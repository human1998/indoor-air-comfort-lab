#!/usr/bin/env python3
"""PMV/PPD validation gate for the active HTML implementation.

The old script compared the app against a manually copied table whose inputs
could not be reproduced, printed ``IS_PASS: NO``, and still exited with status
zero.  This gate generates its reference values from an independent ISO 7730
Fanger implementation using the exact same declared inputs and returns a
non-zero exit status on any failure.
"""

from __future__ import annotations

import math


PMV_TOLERANCE = 0.01
PPD_TOLERANCE = 0.2

# ta, tr, va, rh, met, clo, label.  These cover the normal PMV applicability
# range used by the product.  Radiant temperature and air speed are explicit so
# a later local-air-speed implementation can extend the same fixture format.
CASES = [
    (20.0, 20.0, 0.1, 50.0, 1.2, 0.5, "cool office"),
    (22.0, 22.0, 0.1, 50.0, 1.2, 0.5, "slightly cool office"),
    (24.0, 24.0, 0.1, 50.0, 1.2, 0.5, "neutral office"),
    (26.0, 26.0, 0.1, 50.0, 1.2, 0.5, "slightly warm office"),
    (28.0, 28.0, 0.1, 50.0, 1.2, 0.5, "warm office"),
    (26.0, 26.0, 0.1, 70.0, 1.0, 0.5, "humid sedentary"),
    (18.0, 18.0, 0.1, 40.0, 1.0, 1.0, "winter clothing"),
    (22.0, 22.0, 0.1, 50.0, 1.0, 1.5, "heavy office clothing"),
    (22.0, 22.0, 1.0, 45.0, 1.0, 1.0, "circulator speed two"),
    (22.0, 22.0, 1.5, 45.0, 1.0, 1.0, "circulator speed three"),
]


def pmv_iso7730(ta: float, tr: float, va: float, rh: float, met: float, clo: float):
    """Independent Fanger heat-balance implementation, values in SI units."""
    vapor_pressure_kpa = rh / 100.0 * math.exp(16.6536 - 4030.183 / (ta + 235.0))
    metabolic_heat = met * 58.15
    external_work = 0.0
    clothing_resistance = 0.155 * clo
    clothing_area = (
        1.0 + 1.29 * clothing_resistance
        if clothing_resistance <= 0.078
        else 1.05 + 0.645 * clothing_resistance
    )
    forced_convection = 12.1 * math.sqrt(va)
    def residual(temp_c):
        convection = max(forced_convection, 2.38 * abs(temp_c - ta) ** 0.25)
        radiant_loss = 3.96e-8 * clothing_area * ((temp_c + 273.0) ** 4 - (tr + 273.0) ** 4)
        convective_loss = clothing_area * convection * (temp_c - ta)
        balance = 35.7 - 0.028 * (metabolic_heat - external_work) - clothing_resistance * (radiant_loss + convective_loss)
        return temp_c - balance

    low, high = -50.0, 80.0
    clothing_temp = ta
    for _ in range(80):
        clothing_temp = (low + high) / 2.0
        value = residual(clothing_temp)
        if abs(value) < 1e-8:
            break
        if value > 0:
            high = clothing_temp
        else:
            low = clothing_temp

    convection = max(forced_convection, 2.38 * abs(clothing_temp - ta) ** 0.25)
    vapor_pressure_pa = vapor_pressure_kpa * 1000.0
    skin_diffusion = 3.05e-3 * (5733.0 - 6.99 * (metabolic_heat - external_work) - vapor_pressure_pa)
    sweating = max(0.0, 0.42 * ((metabolic_heat - external_work) - 58.15))
    latent_respiration = 1.7e-5 * metabolic_heat * (5867.0 - vapor_pressure_pa)
    dry_respiration = 0.0014 * metabolic_heat * (34.0 - ta)
    radiation = 3.96e-8 * clothing_area * ((clothing_temp + 273.0) ** 4 - (tr + 273.0) ** 4)
    convection_loss = clothing_area * convection * (clothing_temp - ta)
    thermal_load = (
        metabolic_heat
        - external_work
        - skin_diffusion
        - sweating
        - latent_respiration
        - dry_respiration
        - radiation
        - convection_loss
    )
    pmv = (0.303 * math.exp(-0.036 * metabolic_heat) + 0.028) * thermal_load
    ppd = 100.0 - 95.0 * math.exp(-0.03353 * pmv**4 - 0.2179 * pmv**2)
    return pmv, ppd


def pmv_html_actual(ta: float, rh: float, met: float, clo: float, air_speed: float = 0.1):
    """Line-for-line numerical port of index.html calculatePMV()."""
    metabolic_heat = met * 58.15
    external_work = 0.0
    clothing_resistance = clo * 0.155
    clothing_area = (
        1.0 + 1.29 * clothing_resistance
        if clothing_resistance <= 0.078
        else 1.05 + 0.645 * clothing_resistance
    )
    vapor_pressure_kpa = rh / 100.0 * 0.6105 * math.exp(17.27 * ta / (ta + 237.3))
    forced_convection = 12.1 * math.sqrt(air_speed)
    def residual(temp_c):
        convection = max(forced_convection, 2.38 * abs(temp_c - ta) ** 0.25)
        radiation = 3.96e-8 * clothing_area * ((temp_c + 273.0) ** 4 - (ta + 273.0) ** 4)
        convection_loss = clothing_area * convection * (temp_c - ta)
        balance = 35.7 - 0.028 * (metabolic_heat - external_work) - clothing_resistance * (radiation + convection_loss)
        return temp_c - balance

    low, high = -50.0, 80.0
    clothing_temp = ta
    for _ in range(80):
        clothing_temp = (low + high) / 2.0
        value = residual(clothing_temp)
        if abs(value) < 1e-8:
            break
        if value > 0:
            high = clothing_temp
        else:
            low = clothing_temp

    convection = max(forced_convection, 2.38 * abs(clothing_temp - ta) ** 0.25)
    vapor_pressure_pa = vapor_pressure_kpa * 1000.0
    losses = (
        3.05e-3 * (5733.0 - 6.99 * (metabolic_heat - external_work) - vapor_pressure_pa)
        + max(0.0, 0.42 * ((metabolic_heat - external_work) - 58.15))
        + 1.7e-5 * metabolic_heat * (5867.0 - vapor_pressure_pa)
        + 0.0014 * metabolic_heat * (34.0 - ta)
        + 3.96e-8 * clothing_area * ((clothing_temp + 273.0) ** 4 - (ta + 273.0) ** 4)
        + clothing_area * convection * (clothing_temp - ta)
    )
    pmv = (0.303 * math.exp(-0.036 * metabolic_heat) + 0.028) * (
        metabolic_heat - external_work - losses
    )
    pmv = max(-3.0, min(3.0, pmv))
    ppd = 100.0 - 95.0 * math.exp(-0.03353 * pmv**4 - 0.2179 * pmv**2)
    return pmv, ppd


def main() -> int:
    failures = []
    print("PMV/PPD ISO 7730 validation gate")
    print("label                     ref_pmv  app_pmv   d_pmv  ref_ppd  app_ppd   d_ppd")
    for ta, tr, va, rh, met, clo, label in CASES:
        reference_pmv, reference_ppd = pmv_iso7730(ta, tr, va, rh, met, clo)
        app_pmv, app_ppd = pmv_html_actual(ta, rh, met, clo, va)
        pmv_error = abs(reference_pmv - app_pmv)
        ppd_error = abs(reference_ppd - app_ppd)
        passed = pmv_error <= PMV_TOLERANCE and ppd_error <= PPD_TOLERANCE
        if not passed:
            failures.append(label)
        print(
            f"{label:<25} {reference_pmv:>7.3f} {app_pmv:>8.3f} {pmv_error:>7.4f}"
            f" {reference_ppd:>8.2f} {app_ppd:>8.2f} {ppd_error:>7.3f} {'PASS' if passed else 'FAIL'}"
        )

    if failures:
        print(f"IS_PASS: NO ({len(failures)} failed: {', '.join(failures)})")
        return 1
    print(f"IS_PASS: YES ({len(CASES)}/{len(CASES)} cases)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
