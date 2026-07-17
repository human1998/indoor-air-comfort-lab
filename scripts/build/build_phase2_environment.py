#!/usr/bin/env python3
"""Replace the two legacy physics solvers with the Phase 2A shared engine."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TARGETS = (ROOT / "index.html", ROOT / "web/latest/v2.0-alpha.html")

CORE_COMMENT = "        // 游戏模式专用的物理步进（跳过渲染和HUD更新）\n"
CORE_START = "        function stepSimulationCore(dt) {"
CORE_END = "        function cancelGame() {"
ENGINE_MARKER = "        // ==================== 核心物理模拟 ====================\n"
UNIFIED_ENGINE_MARKER = "        // ==================== Phase 2A 统一物理引擎 ====================\n"
HUD_MARKER = "        // ==================== HUD 更新 ====================\n"

ENGINE = r'''        // ==================== Phase 2A 统一物理引擎 ====================
        function saturationVaporPressurePa(tempC) {
            return 610.94 * Math.exp((17.625 * tempC) / (tempC + 243.04));
        }

        function humidityRatioFromRH(tempC, rhPct, pressureHpa = 1013.25) {
            const pressurePa = Math.max(20000, pressureHpa * 100);
            const vaporPa = Math.min(pressurePa * 0.98, saturationVaporPressurePa(tempC) * clamp(rhPct, 0, 100) / 100);
            return Math.max(0, 0.621945 * vaporPa / Math.max(1, pressurePa - vaporPa));
        }

        function relativeHumidityFromRatio(tempC, humidityRatio, pressureHpa = 1013.25) {
            const pressurePa = Math.max(20000, pressureHpa * 100);
            const ratio = Math.max(0, humidityRatio);
            const vaporPa = pressurePa * ratio / (0.621945 + ratio);
            return clamp(100 * vaporPa / saturationVaporPressurePa(tempC), 0, 100);
        }

        function solveLinearState(initial, sourcePerSecond, removalPerSecond, dt) {
            if (removalPerSecond <= 1e-12) return Math.max(0, initial + sourcePerSecond * dt);
            const equilibrium = sourcePerSecond / removalPerSecond;
            return Math.max(0, equilibrium + (initial - equilibrium) * Math.exp(-removalPerSecond * dt));
        }

        function componentElectricalPower(c) {
            let electricalPowerW = 0;
            if (c.type === 'freshair') electricalPowerW = Math.max(0, c.capacity || 0) * C.FRESH_AIR_POWER_W_PER_M3H;
            else if (c.type === 'fan' && c.speed > 0) electricalPowerW = C.FAN_BASE_POWER_W + C.FAN_SPEED_POWER_W * c.speed * c.speed;
            else if (c.type === 'circulator' && c.speed > 0) electricalPowerW = C.CIRCULATOR_BASE_POWER_W + C.CIRCULATOR_SPEED_POWER_W * c.speed * c.speed;
            else if (c.type === 'purifier') {
                const cadr = Math.max(0, c.cadr ?? C.PURIFIER_DEFAULT_CADR_M3H);
                electricalPowerW = cadr > 0 ? C.PURIFIER_BASE_POWER_W + cadr * C.PURIFIER_POWER_W_PER_M3H : 0;
            }
            c.electricalPowerW = electricalPowerW;
            return electricalPowerW;
        }

        function openingFacadeAzimuthDeg(c) {
            const azimuths = { top: 0, right: 90, bottom: 180, left: 270 };
            return azimuths[c.side] ?? 0;
        }

        function openingCenterHeightM(c) {
            const openingHeightM = Math.max(0.1, (c.height || 100) / 100);
            if (c.type === 'door') return Math.min(roomHeight - 0.05, openingHeightM / 2);
            return clamp(1.2, openingHeightM / 2, Math.max(openingHeightM / 2, roomHeight - openingHeightM / 2));
        }

        function openingExteriorPressurePa(c, outData, rho) {
            const facadeAzimuth = openingFacadeAzimuthDeg(c);
            const windDirection = Number.isFinite(outData.windDir) ? outData.windDir : 0;
            let angleDifference = ((windDirection - facadeAzimuth + 540) % 360) - 180;
            const alignment = Math.cos(angleDifference * Math.PI / 180);
            const cp = alignment >= 0
                ? C.WINDWARD_PRESSURE_COEFFICIENT * alignment * alignment
                : C.LEEWARD_PRESSURE_COEFFICIENT * Math.abs(alignment);
            const windPressure = 0.5 * rho * Math.pow(Math.max(0, outData.windSpeed || 0), 2) * cp;
            const neutralHeight = roomHeight / 2;
            const stackInsideMinusOutside = rho * C.GRAVITY_M_S2 * (openingCenterHeightM(c) - neutralHeight)
                * (indoorTemp - outData.temp) / Math.max(200, indoorTemp + 273.15);
            c.windPressureCoefficient = cp;
            c.windPressurePa = windPressure;
            c.stackPressurePa = stackInsideMinusOutside;
            return clamp(windPressure - stackInsideMinusOutside, -C.PRESSURE_SOLVE_LIMIT_PA, C.PRESSURE_SOLVE_LIMIT_PA);
        }

        function openingSignedFlowM3s(c, zonePressurePa, rho, dischargeCoefficient) {
            const deltaPressure = c.exteriorPressurePa - zonePressurePa;
            if (Math.abs(deltaPressure) < 1e-9 || c.computedArea <= 0) return 0;
            const velocity = Math.min(C.MAX_OPENING_VELOCITY_M_S, dischargeCoefficient * Math.sqrt(2 * Math.abs(deltaPressure) / rho));
            return Math.sign(deltaPressure) * c.computedArea * velocity;
        }

        let lastEnvironmentDiagnostics = null;

        function stepEnvironment(dt, options = {}) {
            if (!Number.isFinite(dt) || dt <= 0) return lastEnvironmentDiagnostics;
            const updateVisuals = options.updateVisuals !== false;
            const outData = getOutdoorData();
            const pressureHpa = outData.pressureHpa || 1013.25;
            const Volume = Math.max(1, roomArea * roomHeight);
            const rho = C.AIR_DENSITY_KG_M3;
            const cp = C.AIR_CP_J_KG_K;
            const Cd = C.OPENING_DISCHARGE_COEFFICIENT;

            advanceTime(dt / 3600, updateVisuals);
            updateFanOscillation(dt);

            const derivedRH = Number.isFinite(indoorHumidityRatio)
                ? relativeHumidityFromRatio(indoorTemp, indoorHumidityRatio, pressureHpa)
                : NaN;
            if (!Number.isFinite(indoorHumidityRatio) || !Number.isFinite(derivedRH) || Math.abs(derivedRH - indoorHumidity) > 0.75) {
                indoorHumidityRatio = humidityRatioFromRH(indoorTemp, indoorHumidity, pressureHpa);
            }

            let mechanicalInM3s = 0;
            let mechanicalOutM3s = 0;
            let adjacentExchangeM3s = 0;
            let isHumanActive = false;
            let componentPowerW = 0;
            let componentHeatW = 0;

            components.forEach(c => {
                const electricalPowerW = componentElectricalPower(c);
                componentPowerW += electricalPowerW;
                componentHeatW += electricalPowerW * (c.type === 'freshair'
                    ? C.FRESH_AIR_INDOOR_HEAT_FRACTION
                    : C.ROOM_DEVICE_HEAT_FRACTION);
                if (c.type === 'human') isHumanActive = true;
                else if (c.type === 'freshair') mechanicalInM3s += Math.max(0, c.capacity || 0) / 3600;
                else if (c.type === 'fan' || c.type === 'circulator') {
                    c.flowRate = c.speed > 0 ? (c.type === 'circulator' ? 160 : 90) * c.speed : 0;
                    c.flowDirection = c.flowRate > 0 ? 'circulate' : 'none';
                } else if (isOutdoorOpening(c)) {
                    const rad = clamp(c.openAngle || 0, 0, 90) * Math.PI / 180;
                    c.computedArea = Math.max(0, (c.width / 100) * (c.height / 100) * Math.sin(rad));
                } else if (isInteriorDoor(c)) {
                    const rad = clamp(c.openAngle || 0, 0, 90) * Math.PI / 180;
                    c.computedArea = Math.max(0, (c.width / 100) * (c.height / 100) * Math.sin(rad));
                    c.flowVelocity = 0.035 + 0.10 * Math.sin(rad);
                    c.flowRate = c.computedArea * c.flowVelocity * 3600;
                    c.flowDirection = c.flowRate > 1 ? 'mix' : 'none';
                    adjacentExchangeM3s += c.flowRate / 3600;
                }
            });

            const netMechanicalM3s = mechanicalInM3s - mechanicalOutM3s;
            const outdoorOpenings = components.filter(c => isOutdoorOpening(c) && c.computedArea > 0);
            outdoorOpenings.forEach(c => { c.exteriorPressurePa = openingExteriorPressurePa(c, outData, rho); });
            const netFlowAtPressure = zonePressurePa => netMechanicalM3s
                + outdoorOpenings.reduce((sum, c) => sum + openingSignedFlowM3s(c, zonePressurePa, rho, Cd), 0);

            let pressureTarget = 0;
            let pressureSolverSaturated = false;
            if (outdoorOpenings.length > 0) {
                let low = -C.PRESSURE_SOLVE_LIMIT_PA;
                let high = C.PRESSURE_SOLVE_LIMIT_PA;
                let lowResidual = netFlowAtPressure(low);
                let highResidual = netFlowAtPressure(high);
                if (lowResidual < 0) { pressureTarget = low; pressureSolverSaturated = true; }
                else if (highResidual > 0) { pressureTarget = high; pressureSolverSaturated = true; }
                else {
                    for (let i = 0; i < C.PRESSURE_SOLVE_ITERATIONS; i++) {
                        const mid = (low + high) / 2;
                        const residual = netFlowAtPressure(mid);
                        pressureTarget = mid;
                        if (Math.abs(residual) < 1e-9) break;
                        if (residual > 0) low = mid;
                        else high = mid;
                    }
                }
            } else if (Math.abs(netMechanicalM3s) > 1e-9) {
                pressureSolverSaturated = true;
                pressureTarget = Math.sign(netMechanicalM3s) * Math.min(
                    C.PRESSURE_SOLVE_LIMIT_PA,
                    4 * Math.pow(Math.abs(netMechanicalM3s) / 0.02, 2)
                );
            }
            // 单区空气的压力平衡远快于热湿时间步，采用本步准稳态解，避免结果依赖 dt。
            indoorPressure = pressureTarget;
            if (Math.abs(indoorPressure) < 0.001) indoorPressure = 0;

            let openingInM3s = 0;
            let openingOutM3s = 0;
            let openingExchangeM3s = 0;
            const inlets = [];
            outdoorOpenings.forEach(c => {
                const windVelocity = Math.max(0.005, (outData.windSpeed || 0) * 0.03);
                const buoyancyVelocity = Math.sqrt(Math.abs(indoorTemp - outData.temp)) * 0.015;
                const exchangeVelocity = Math.min(C.MAX_OPENING_VELOCITY_M_S, windVelocity + buoyancyVelocity);
                const baseExchangeM3s = c.computedArea * exchangeVelocity * C.OPENING_EXCHANGE_EFFECTIVENESS;
                const netOpeningFlowM3s = openingSignedFlowM3s(c, pressureTarget, rho, Cd);
                c.deltaPressurePa = c.exteriorPressurePa - pressureTarget;
                const exchangeM3s = baseExchangeM3s * Math.exp(-Math.abs(c.deltaPressurePa) / C.OPENING_EXCHANGE_PRESSURE_DECAY_PA);
                openingExchangeM3s += exchangeM3s;
                openingInM3s += exchangeM3s + Math.max(0, netOpeningFlowM3s);
                openingOutM3s += exchangeM3s + Math.max(0, -netOpeningFlowM3s);

                const incomingM3s = exchangeM3s + Math.max(0, netOpeningFlowM3s);
                if (incomingM3s > 0) {
                    inlets.push({ q: incomingM3s, tempC: outData.temp, humidityRatio: humidityRatioFromRH(outData.temp, outData.humidity, pressureHpa), co2: C.CO2_OUTDOOR, tvoc: C.TVOC_OUTDOOR_REF, pm1: outData.pm1_0, pm25: outData.pm25, pm10: outData.pm10 });
                }

                if (Math.abs(netOpeningFlowM3s) * 3600 >= 1) {
                    c.flowDirection = netOpeningFlowM3s > 0 ? 'in' : 'out';
                    c.flowRate = (Math.abs(netOpeningFlowM3s) + exchangeM3s) * 3600;
                } else {
                    c.flowRate = exchangeM3s * 3600;
                    c.flowDirection = c.flowRate > 1 ? 'exchange' : 'none';
                }
                c.flowVelocity = c.computedArea > 0
                    ? Math.min(C.MAX_OPENING_VELOCITY_M_S, c.flowRate / 3600 / c.computedArea)
                    : 0;
            });

            const pressureResidualM3s = netFlowAtPressure(pressureTarget);

            components.forEach(c => {
                if (c.type !== 'freshair' || c.capacity <= 0) return;
                const q = c.capacity / 3600;
                const outdoorRatio = humidityRatioFromRH(outData.temp, outData.humidity, pressureHpa);
                inlets.push({
                    q,
                    tempC: outData.temp + C.FRESH_AIR_SENSIBLE_EFF * (indoorTemp - outData.temp),
                    humidityRatio: outdoorRatio + C.FRESH_AIR_LATENT_EFF * (indoorHumidityRatio - outdoorRatio),
                    co2: C.CO2_OUTDOOR,
                    tvoc: C.TVOC_OUTDOOR_REF,
                    pm1: outData.pm1_0 * 0.0005,
                    pm25: outData.pm25 * 0.0005,
                    pm10: outData.pm10 * 0.0005
                });
            });

            let explicitInM3s = mechanicalInM3s + openingInM3s;
            let explicitOutM3s = mechanicalOutM3s + openingOutM3s;
            const reliefOutM3s = Math.max(0, explicitInM3s - explicitOutM3s);
            const reliefInM3s = Math.max(0, explicitOutM3s - explicitInM3s);
            if (reliefInM3s > 0) inlets.push({ q: reliefInM3s, tempC: outData.temp, humidityRatio: humidityRatioFromRH(outData.temp, outData.humidity, pressureHpa), co2: C.CO2_OUTDOOR, tvoc: C.TVOC_OUTDOOR_REF, pm1: outData.pm1_0, pm25: outData.pm25, pm10: outData.pm10 });

            const infiltrationM3s = C.NATURAL_ACH * Volume / 3600;
            inlets.push({ q: infiltrationM3s, tempC: outData.temp, humidityRatio: humidityRatioFromRH(outData.temp, outData.humidity, pressureHpa), co2: C.CO2_OUTDOOR, tvoc: C.TVOC_OUTDOOR_REF, pm1: outData.pm1_0, pm25: outData.pm25, pm10: outData.pm10 });
            if (adjacentExchangeM3s > 0) inlets.push({ q: adjacentExchangeM3s, tempC: C.ADJACENT_TEMP, humidityRatio: humidityRatioFromRH(C.ADJACENT_TEMP, C.ADJACENT_HUMIDITY, pressureHpa), co2: C.CO2_ADJACENT, tvoc: C.TVOC_ADJACENT, pm1: indoorPM1_0, pm25: indoorPM2_5, pm10: indoorPM10 });

            const totalInM3s = explicitInM3s + reliefInM3s + infiltrationM3s + adjacentExchangeM3s;
            const totalOutM3s = explicitOutM3s + reliefOutM3s + infiltrationM3s + adjacentExchangeM3s;
            const massBalanceErrorM3s = totalInM3s - totalOutM3s;

            let acThermalPowerW = 0;
            if (acOn) {
                const error = indoorTemp - acTargetTemp;
                if (acMode === 'cool' && error > 0) acThermalPowerW = -acCoolCapacity * Math.min(1, error / 2);
                else if (acMode === 'heat' && error < 0) acThermalPowerW = acHeatCapacity * Math.min(1, -error / 2);
                else if (acMode === 'auto') {
                    if (error > 1) acThermalPowerW = -acCoolCapacity * Math.min(1, (error - 1) / 2);
                    else if (error < -1) acThermalPowerW = acHeatCapacity * Math.min(1, (-error - 1) / 2);
                }
            }
            let acElectricalPowerW = acOn ? C.AC_STANDBY_POWER_W : 0;
            if (acThermalPowerW !== 0) {
                const cop = acThermalPowerW < 0 ? C.AC_COOL_COP : C.AC_HEAT_COP;
                acElectricalPowerW += Math.abs(acThermalPowerW) / cop + C.AC_INDOOR_FAN_POWER_W;
            }

            const aspectRatio = 1.5;
            const roomWidthM = Math.sqrt(roomArea / aspectRatio) * aspectRatio;
            const roomLengthM = roomArea / roomWidthM;
            const wallArea = 2 * (roomWidthM + roomLengthM) * roomHeight * C.WALL_AREA_FACTOR;
            const wallUA = C.WALL_U_VALUE * wallArea;
            const ventConductance = rho * cp * totalInM3s;
            const heatCapacity = rho * Volume * cp * C.THERMAL_MASS_MULTIPLIER;
            const inletHeatTerm = inlets.reduce((sum, inlet) => sum + rho * cp * inlet.q * inlet.tempC, 0);
            const peopleHeatW = isHumanActive ? 100 * numOccupants : 0;
            const lossCoefficient = wallUA + ventConductance;
            const heatSource = wallUA * outData.temp + inletHeatTerm + peopleHeatW + componentHeatW + acThermalPowerW;
            if (lossCoefficient > 1e-9) {
                const equilibriumTemp = heatSource / lossCoefficient;
                indoorTemp = equilibriumTemp + (indoorTemp - equilibriumTemp) * Math.exp(-lossCoefficient * dt / heatCapacity);
            } else {
                indoorTemp += (peopleHeatW + acThermalPowerW) * dt / heatCapacity;
            }
            indoorTemp = clamp(indoorTemp, -30, 60);

            const dryAirMassKg = rho * Volume / (1 + indoorHumidityRatio);
            const humidityInRate = inlets.reduce((sum, inlet) => sum + inlet.q * inlet.humidityRatio, 0) / Volume;
            const humidityRemovalRate = totalOutM3s / Volume;
            const moistureSourceKgS = isHumanActive ? (40 / 3600 / 1000) * numOccupants : 0;
            indoorHumidityRatio = solveLinearState(indoorHumidityRatio, humidityInRate + moistureSourceKgS / dryAirMassKg, humidityRemovalRate, dt);
            if (acThermalPowerW < 0) {
                const targetRatio = humidityRatioFromRH(indoorTemp, 40, pressureHpa);
                const latentRemovalKgS = Math.abs(acThermalPowerW) * C.AC_LATENT_FRACTION / C.WATER_LATENT_HEAT_J_KG;
                const removable = Math.max(0, indoorHumidityRatio - targetRatio);
                const removedRatio = Math.min(removable, latentRemovalKgS * dt / dryAirMassKg);
                indoorHumidityRatio -= removedRatio;
                condensateKg += removedRatio * dryAirMassKg;
            }
            const saturationRatio = humidityRatioFromRH(indoorTemp, 100, pressureHpa);
            if (indoorHumidityRatio > saturationRatio) {
                condensateKg += (indoorHumidityRatio - saturationRatio) * dryAirMassKg;
                indoorHumidityRatio = saturationRatio;
            }
            indoorHumidity = relativeHumidityFromRatio(indoorTemp, indoorHumidityRatio, pressureHpa);

            const co2Source = (isHumanActive ? ((0.018 * metabolicRate) / 3600) * numOccupants / Volume * 1e6 : 0)
                + inlets.reduce((sum, inlet) => sum + inlet.q * inlet.co2 / Volume, 0);
            indoorCO2 = solveLinearState(indoorCO2, co2Source, totalOutM3s / Volume, dt);

            const tvocSource = C.TVOC_EMISSION_BASE / 3600 * (roomArea / 15)
                + (isHumanActive ? C.TVOC_EMISSION_HUMAN / 3600 * metabolicRate : 0)
                + inlets.reduce((sum, inlet) => sum + inlet.q * inlet.tvoc / Volume, 0);
            indoorTVOC = solveLinearState(indoorTVOC, tvocSource, totalOutM3s / Volume + C.TVOC_DEGRADATION, dt);

            let purifierCadrM3s = 0;
            components.forEach(c => { if (c.type === 'purifier') purifierCadrM3s += Math.max(0, c.cadr ?? C.PURIFIER_DEFAULT_CADR_M3H) / 3600; });
            const humanPm1UgS = isHumanActive ? 0.5 / 3600 : 0;
            const humanPm25UgS = isHumanActive ? 2.0 / 3600 : 0;
            const humanPm10UgS = isHumanActive ? 8.0 / 3600 : 0;
            const pmInputs = {
                pm1: inlets.reduce((sum, inlet) => sum + inlet.q * inlet.pm1 / Volume, 0) + humanPm1UgS / Volume,
                pm25: inlets.reduce((sum, inlet) => sum + inlet.q * inlet.pm25 / Volume, 0) + humanPm25UgS / Volume,
                pm10: inlets.reduce((sum, inlet) => sum + inlet.q * inlet.pm10 / Volume, 0) + humanPm10UgS / Volume
            };
            const baseRemoval = totalOutM3s / Volume + purifierCadrM3s / Volume;
            const pmBefore = { pm1: indoorPM1_0, pm25: indoorPM2_5, pm10: indoorPM10 };
            indoorPM1_0 = solveLinearState(indoorPM1_0, pmInputs.pm1, baseRemoval + SETTLING_VS.pm1_0 * roomArea / Volume, dt);
            indoorPM2_5 = solveLinearState(indoorPM2_5, pmInputs.pm25, baseRemoval + SETTLING_VS.pm2_5 * roomArea / Volume, dt);
            indoorPM10 = solveLinearState(indoorPM10, pmInputs.pm10, baseRemoval + SETTLING_VS.pm10 * roomArea / Volume, dt);
            updateDepositionGrid(
                Math.min(pmBefore.pm1 * Volume, SETTLING_VS.pm1_0 * roomArea * pmBefore.pm1 * dt) * 0.001,
                Math.min(pmBefore.pm25 * Volume, SETTLING_VS.pm2_5 * roomArea * pmBefore.pm25 * dt) * 0.001,
                Math.min(pmBefore.pm10 * Volume, SETTLING_VS.pm10 * roomArea * pmBefore.pm10 * dt) * 0.001
            );

            let maxLocalWindSpeed = 0;
            components.forEach(c => {
                if ((c.type === 'fan' || c.type === 'circulator') && c.speed > 0) maxLocalWindSpeed = Math.max(maxLocalWindSpeed, c.speed * 1.05);
            });
            if (maxLocalWindSpeed > RESUSPEND_THRESHOLD) {
                let resuspendPM1 = 0, resuspendPM25 = 0, resuspendPM10 = 0;
                for (let row = 0; row < DEPO_ROWS; row++) {
                    for (let col = 0; col < DEPO_COLS; col++) {
                        const cell = depoGrid[row][col];
                        const total = cell.pm1 + cell.pm2_5 + cell.pm10;
                        if (total <= 0 || cell.resuspendable <= 0) continue;
                        const fraction = 1 - Math.exp(-RESUSPEND_RATE * (maxLocalWindSpeed - RESUSPEND_THRESHOLD) * dt);
                        const mass = Math.min(cell.resuspendable, cell.resuspendable * fraction);
                        const mass1 = mass * cell.pm1 / total;
                        const mass25 = mass * cell.pm2_5 / total;
                        const mass10 = mass - mass1 - mass25;
                        cell.pm1 -= mass1; cell.pm2_5 -= mass25; cell.pm10 -= mass10; cell.resuspendable -= mass;
                        resuspendPM1 += mass1; resuspendPM25 += mass25; resuspendPM10 += mass10;
                    }
                }
                indoorPM1_0 += resuspendPM1 * 1000 / Volume;
                indoorPM2_5 += resuspendPM25 * 1000 / Volume;
                indoorPM10 += resuspendPM10 * 1000 / Volume;
                totalResuspended += resuspendPM1 + resuspendPM25 + resuspendPM10;
            }

            environmentPower = {
                acThermalPowerW,
                acElectricalPowerW,
                componentElectricalPowerW: componentPowerW,
                totalElectricalPowerW: acElectricalPowerW + componentPowerW
            };
            environmentEnergyKWh += environmentPower.totalElectricalPowerW * dt / 3600000;
            if (appMode === 'game') gameEnergyTotal += environmentPower.totalElectricalPowerW * dt / 3600000;

            PMV = calculatePMV(indoorTemp, indoorHumidity, metabolicRate, clothingInsulation);
            PPD = calculatePPD(PMV);
            const totalInjectedFlow = totalInM3s * 3600;
            const totalEjectedFlow = totalOutM3s * 3600;
            lastEnvironmentDiagnostics = {
                flows: {
                    supplyM3h: mechanicalInM3s * 3600,
                    openingInM3h: openingInM3s * 3600,
                    openingOutM3h: openingOutM3s * 3600,
                    openingExchangeM3h: openingExchangeM3s * 3600,
                    reliefInM3h: reliefInM3s * 3600,
                    reliefOutM3h: reliefOutM3s * 3600,
                    infiltrationM3h: infiltrationM3s * 3600,
                    adjacentExchangeM3h: adjacentExchangeM3s * 3600,
                    totalInM3h: totalInjectedFlow,
                    totalOutM3h: totalEjectedFlow,
                    massBalanceErrorM3h: massBalanceErrorM3s * 3600
                },
                pressureNetwork: {
                    openingCount: outdoorOpenings.length,
                    zonePressurePa: pressureTarget,
                    solverResidualM3h: pressureResidualM3s * 3600,
                    solverSaturated: pressureSolverSaturated
                },
                electricalPowerW: environmentPower.totalElectricalPowerW,
                internalDeviceHeatW: componentHeatW,
                purifierCadrM3h: purifierCadrM3s * 3600,
                purifierPowerW: components.filter(c => c.type === 'purifier').reduce((sum, c) => sum + componentElectricalPower(c), 0),
                thermalPowerW: acThermalPowerW,
                humidityRatio: indoorHumidityRatio,
                condensateKg
            };
            window.__IAQ_DIAGNOSTICS__ = {
                state: {
                    tempC: indoorTemp,
                    relativeHumidityPct: indoorHumidity,
                    humidityRatio: indoorHumidityRatio,
                    co2Ppm: indoorCO2,
                    tvocUgM3: indoorTVOC,
                    pm1UgM3: indoorPM1_0,
                    pm25UgM3: indoorPM2_5,
                    pm10UgM3: indoorPM10,
                    pressurePa: indoorPressure,
                    condensateKg,
                    energyKWh: environmentEnergyKWh
                },
                ...lastEnvironmentDiagnostics
            };
            document.documentElement.dataset.physicsFinite = String([
                indoorTemp, indoorHumidity, indoorHumidityRatio, indoorCO2, indoorTVOC,
                indoorPM1_0, indoorPM2_5, indoorPM10, indoorPressure,
                condensateKg, environmentEnergyKWh, environmentPower.totalElectricalPowerW
            ].every(Number.isFinite));
            document.documentElement.dataset.physicsMassBalanceM3h = lastEnvironmentDiagnostics.flows.massBalanceErrorM3h.toFixed(6);
            document.documentElement.dataset.physicsHumidityRatio = indoorHumidityRatio.toFixed(8);
            document.documentElement.dataset.physicsPowerW = environmentPower.totalElectricalPowerW.toFixed(2);
            document.documentElement.dataset.physicsEnergyKwh = environmentEnergyKWh.toFixed(8);

            if (updateVisuals) {
                updateACPowerDisplay(acElectricalPowerW);
                updateHUD(totalInjectedFlow, totalEjectedFlow);
                updateParticles(isHumanActive);
                const nowSeconds = simDay * 86400 + simHour * 3600;
                co2History.push({ time: nowSeconds, co2: indoorCO2 });
                while (co2History.length > 0 && co2History[0].time < nowSeconds - 60) co2History.shift();
                if (Math.floor(Date.now() / 500) !== Math.floor((Date.now() - 16) / 500)) {
                    renderComfortScore(calculateComfortScore());
                    evaluateSuggestions(totalInjectedFlow, totalEjectedFlow, Volume);
                }
            }
            return lastEnvironmentDiagnostics;
        }

        function stepSimulation(dtSeconds = getSimulationDtSeconds()) {
            return stepEnvironment(dtSeconds, { updateVisuals: true });
        }

'''


def replace_function_region(text: str) -> str:
    core_start = text.find(CORE_COMMENT)
    if core_start < 0:
        core_start = text.find(CORE_START)
    if core_start < 0 and "function stepEnvironment(dt, options = {})" in text:
        engine_start = text.find(UNIFIED_ENGINE_MARKER)
        engine_end = text.find(HUD_MARKER, engine_start)
        if engine_start < 0 or engine_end < 0:
            raise RuntimeError("existing unified engine markers not found")
        return text[:engine_start] + ENGINE + text[engine_end:]
    core_end = text.find(CORE_END, core_start)
    if core_start < 0 or core_end < 0:
        raise RuntimeError("legacy game solver markers not found")
    text = text[:core_start] + text[core_end:]

    engine_start = text.find(ENGINE_MARKER)
    engine_end = text.find(HUD_MARKER, engine_start)
    if engine_start < 0 or engine_end < 0:
        raise RuntimeError("sandbox solver markers not found")
    return text[:engine_start] + ENGINE + text[engine_end:]


def main() -> None:
    source = TARGETS[0].read_text(encoding="utf-8")
    transformed = replace_function_region(source)
    for target in TARGETS:
        target.write_text(transformed, encoding="utf-8")
        print(f"updated {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
