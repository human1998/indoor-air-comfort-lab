#!/usr/bin/env python3
"""
Phase 2 构建脚本 — 多粒径颗粒物 + 沉降热力图 + 再悬浮
对 v2.0-alpha.html 进行集中修改
"""
import re

with open("web/v2-comfort/v2.0-alpha.html", "r", encoding="utf-8") as f:
    html = f.read()

# ============================================================
# 1. 更新 header 注释
# ============================================================
html = html.replace(
    "  功能：湿度模拟 + PMV/PPD 舒适度 + CO₂ 动态模拟 + 风扇摇头 + 24h时间 + 动态建议",
    "  功能：多粒径颗粒物(PM1.0/2.5/10) + 沉降热力图 + 再悬浮 + 湿度/CO₂/PMV-PPD + 风扇摇头 + 24h时间 + 动态建议"
)
html = html.replace(
    "  物理模型：Fanger PMV (ISO 7730:2005), CO₂ 质量守恒, 热湿耦合, 昼夜温湿曲线",
    "  物理模型：Stokes 多粒径沉降 + 再悬浮 + Fanger PMV (ISO 7730:2005) + CO₂ 质量守恒 + 热湿耦合 + 昼夜温湿曲线"
)

# ============================================================
# 2. 替换标题和副标题
# ============================================================
html = html.replace(
    "<title>室内空气动力学沙盘 v2.0 — 湿度·舒适度·CO₂·时间</title>",
    "<title>室内空气动力学沙盘 v2.2 — Phase 2 颗粒物深化·沉降热力图·再悬浮</title>"
)
html = html.replace(
    "室内空气动力学沙盘 v2.0",
    "室内空气动力学沙盘 v2.2 · Phase 2"
)
html = html.replace(
    "湿度·舒适度·CO₂ · 时间 · 动态建议",
    "多粒径颗粒物 · 沉降热力图 · 再悬浮 · 舒适度"
)

# ============================================================
# 3. 版本号更新
# ============================================================
html = html.replace(
    "版本：v2.0-alpha (Phase 1 MVP + 增强)",
    "版本：v2.2 (Phase 2: 颗粒物深化)"
)
html = html.replace(
    "日期：2026-07-01",
    "日期：2026-07-06"
)

# ============================================================
# 4. 添加多粒径状态变量（在 particles 声明之后）
# ============================================================
multisize_state = '''
        // ====== Phase 2: 多粒径颗粒物 ======
        let indoorPM1_0 = 12.0;    // PM1.0 浓度 (µg/m³)
        let indoorPM2_5 = 25.0;    // PM2.5 浓度 (µg/m³)
        let indoorPM10  = 28.0;    // PM10 浓度 (µg/m³)

        // 室外多粒径参考浓度（按武汉典型比例：PM1/PM2.5≈0.6, PM10/PM2.5≈1.8）
        // 将在 getOutdoorData() 中动态计算

        // Stokes 沉降速率 (m/s) — 基于 1500kg/m³ 密度, 1.81e-5 Pa·s 粘度
        const SETTLING_VS = {
            pm1_0: 0.000007,   // ~60h 从 1.5m 落到桌面
            pm2_5: 0.0002,     // ~2h
            pm10:  0.003       // ~8min
        };

        // ====== 沉降热力图 ======
        const DEPO_COLS = 20;
        const DEPO_ROWS = 15;
        let depoGrid = [];           // [row][col] = { pm1: cum_mg, pm2_5: cum_mg, pm10: cum_mg, resuspendable: mg }
        let showHeatmap = true;

        // ====== 再悬浮 ======
        const RESUSPEND_THRESHOLD = 0.25;  // 风速阈值 m/s
        const RESUSPEND_RATE = 0.002;      // 再悬浮速率系数 (s⁻¹)
        let totalResuspended = 0;          // 累计再悬浮量 (mg)，用于统计
'''

html = html.replace(
    "        // 组件 & 粒子\n        let components = [];\n        let particles = [];",
    "        // 组件 & 粒子\n        let components = [];\n        let particles = [];\n" + multisize_state
)

# ============================================================
# 5. 修改 indoorPM25 全局声明为 indoorPM2_5
# ============================================================
html = html.replace(
    "        let indoorPM25 = 25.0;",
    ""
)

# ============================================================
# 6. 更新 getOutdoorData 以返回多粒径室外浓度
# ============================================================
old_outdoor = '''        function getOutdoorData() {
            let raw = wuhanClimateTable[currentMonthIdx];'''

new_outdoor = '''        function getOutdoorData() {
            let raw = wuhanClimateTable[currentMonthIdx];
            // Phase 2: 多粒径室外浓度（基于 PM2.5 推算 PM1.0 和 PM10）
            // PM1.0 通常占 PM2.5 的 50-70%，PM10 通常是 PM2.5 的 1.5-2.5 倍
            let basePM25 = raw.pm25;
            let pm10_ratio = 1.6 + 0.3 * Math.sin(simHour / 24 * 2 * Math.PI); // 1.3~1.9 波动
            let pm1_ratio  = 0.55 + 0.15 * Math.cos(simHour / 24 * 2 * Math.PI); // 0.4~0.7 波动'''

html = html.replace(old_outdoor, new_outdoor)

# 修改 return 语句
html = html.replace(
    "                return { temp: curTemp, pm25: basePM25, humidity: curHum };\n            }",
    '''                return {
                    temp: curTemp,
                    pm25: basePM25,
                    pm10: Math.round(basePM25 * pm10_ratio),
                    pm1_0: Math.round(basePM25 * pm1_ratio),
                    humidity: curHum
                };
            }'''
)

# ============================================================
# 7. 更新 syncEnvironmentMetrics 显示室外多粒径
# ============================================================
html = html.replace(
    "            document.getElementById('outPMDisplay').innerText = o.pm25 + \" µg\";",
    '''            document.getElementById('outPMDisplay').innerText = o.pm25 + " µg";
            // Phase 2: 更新室外多粒径显示
            let outPmEl = document.getElementById('outMultiPM');
            if (outPmEl) outPmEl.innerText = `PM1.0:${o.pm1_0} / PM10:${o.pm10} µg/m³`;'''
)

# 在室外数据显示区增加多粒径信息 —— 在 "outPMDisplay" div 结束之后
html = html.replace(
    '                    <div class="text-slate-500">外部 PM2.5</div>\n                        <div id="outPMDisplay" class="font-mono font-bold text-emerald-400">--</div>',
    '''                    <div class="text-slate-500">外部 PM2.5</div>
                        <div id="outPMDisplay" class="font-mono font-bold text-emerald-400">--</div>
                        <div id="outMultiPM" class="text-[9px] text-slate-500 font-mono leading-tight">--</div>'''
)

# ============================================================
# 8. 替换 PM2.5 物理计算为多粒径版本 (在 stepSimulation 中)
# ============================================================
old_pm_section = '''            // PM2.5
            let dt = 1 / 60;
            let pmSinks = (totalEjectedFlow / 3600) * indoorPM25; let pmSources = 0;
            components.forEach(c => {
                if (c.type === 'freshair') pmSources += (c.capacity / 3600) * outData.pm25 * 0.05;
                else if ((c.type === 'window' || c.type === 'door') && c.flowDirection === "in") pmSources += (c.flowRate / 3600) * outData.pm25;
                else if (c.type === 'fan' && c.mode === 'in') pmSources += ((55 * c.speed) / 3600) * outData.pm25;
            });
            if (isHumanActive) pmSources += 5.0 / 3600;
            let pmDep = 0.0035 * indoorPM25 * dt;
            indoorPM25 = Math.max(0, indoorPM25 + ((pmSources - pmSinks) / Volume) * dt - pmDep);'''

new_pm_section = '''            // ====== Phase 2: 多粒径颗粒物 ======
            let dt = 1 / 60;

            // 通用汇项：排风带走（所有粒径按浓度比例排出）
            let pm1Sinks  = (totalEjectedFlow / 3600) * indoorPM1_0;
            let pm25Sinks = (totalEjectedFlow / 3600) * indoorPM2_5;
            let pm10Sinks = (totalEjectedFlow / 3600) * indoorPM10;

            // 源项：各组件带入（H13滤网过滤效率 99.95%，即穿透率 0.05%）
            let pm1Sources = 0, pm25Sources = 0, pm10Sources = 0;
            components.forEach(c => {
                if (c.type === 'freshair') {
                    pm1Sources  += (c.capacity / 3600) * (outData.pm1_0 || Math.round(outData.pm25*0.6)) * 0.0005;
                    pm25Sources += (c.capacity / 3600) * outData.pm25 * 0.0005;
                    pm10Sources += (c.capacity / 3600) * (outData.pm10 || Math.round(outData.pm25*1.8)) * 0.0005;
                } else if ((c.type === 'window' || c.type === 'door') && c.flowDirection === "in") {
                    pm1Sources  += (c.flowRate / 3600) * (outData.pm1_0 || Math.round(outData.pm25*0.6));
                    pm25Sources += (c.flowRate / 3600) * outData.pm25;
                    pm10Sources += (c.flowRate / 3600) * (outData.pm10 || Math.round(outData.pm25*1.8));
                } else if (c.type === 'fan' && c.mode === 'in') {
                    let fanFlow = (55 * c.speed) / 3600;
                    pm1Sources  += fanFlow * (outData.pm1_0 || Math.round(outData.pm25*0.6));
                    pm25Sources += fanFlow * outData.pm25;
                    pm10Sources += fanFlow * (outData.pm10 || Math.round(outData.pm25*1.8));
                }
            });
            // 人体活动产尘（主要是 PM10 大颗粒：皮屑、纤维）
            if (isHumanActive) {
                pm10Sources += 8.0 / 3600;  // 皮屑/纤维主要是PM10级
                pm25Sources += 2.0 / 3600;
                pm1Sources  += 0.5 / 3600;
            }

            // 沉降项：基于 Stokes 沉降速率 v_s → 沉降损失 = v_s * 浓度 * 沉积面积 / 体积 * dt
            // 沉积面积 ≈ 地面面积（简化，实际还包括桌面等水平面）
            let floorArea = roomArea;  // m²
            let depRate_pm1  = SETTLING_VS.pm1_0 * floorArea / Volume * dt * indoorPM1_0;
            let depRate_pm25 = SETTLING_VS.pm2_5 * floorArea / Volume * dt * indoorPM2_5;
            let depRate_pm10 = SETTLING_VS.pm10  * floorArea / Volume * dt * indoorPM10;

            // 更新室内浓度
            indoorPM1_0  = Math.max(0, indoorPM1_0  + ((pm1Sources  - pm1Sinks)  / Volume) * dt - depRate_pm1);
            indoorPM2_5  = Math.max(0, indoorPM2_5  + ((pm25Sources - pm25Sinks) / Volume) * dt - depRate_pm25);
            indoorPM10   = Math.max(0, indoorPM10   + ((pm10Sources  - pm10Sinks)  / Volume) * dt - depRate_pm10);

            // 沉降到网格（单位：μg → 转换为 mg）
            updateDepositionGrid(depRate_pm1 * Volume * 0.001, depRate_pm25 * Volume * 0.001, depRate_pm10 * Volume * 0.001);

            // ====== 再悬浮 ======
            let maxLocalWindSpeed = 0;
            components.forEach(c => {
                if ((c.type === 'fan' || c.type === 'circulator') && c.speed > 0) {
                    // 风扇核心风速估测：档位1≈1.5m/s, 档位3≈4.5m/s
                    let vFan = c.speed * 1.5;
                    // 射流衰减：距离每增加1m风速减半（近似）
                    // 用房间对角线作为最大影响距离
                    let roomDiag = Math.sqrt(roomW * roomW + roomH * roomH);
                    let distRatio = 1 - Math.min(1, 0.3); // 最坏情况（离风扇近）
                    let localV = vFan * distRatio;
                    if (localV > maxLocalWindSpeed) maxLocalWindSpeed = localV;
                }
            });
            // 开门窗时有自然风
            components.forEach(c => {
                if ((c.type === 'window' || c.type === 'door') && c.openAngle > 45) {
                    maxLocalWindSpeed = Math.max(maxLocalWindSpeed, 0.15);
                }
            });

            if (maxLocalWindSpeed > RESUSPEND_THRESHOLD) {
                let resuspendMass = 0;
                // 遍历沉降网格，超过阈值区域再悬浮
                for (let r = 0; r < DEPO_ROWS; r++) {
                    for (let c = 0; c < DEPO_COLS; c++) {
                        // 简化：所有网格均匀受风（实际应按距离衰减）
                        let cell = depoGrid[r][c];
                        let excessV = maxLocalWindSpeed - RESUSPEND_THRESHOLD;
                        let resuspendable = cell.resuspendable; // mg
                        let resuspended = Math.min(resuspendable, resuspendable * RESUSPEND_RATE * excessV * 10);
                        cell.resuspendable -= resuspended;
                        cell.pm10 -= resuspended; // 从网格移除
                        resuspendMass += resuspended;
                    }
                }
                // 再悬浮质量加回室内 PM10 浓度 (mg → µg/m³)
                indoorPM10 += (resuspendMass * 1000) / Volume;
                totalResuspended += resuspendMass;
            }'''

html = html.replace(old_pm_section, new_pm_section)

# ============================================================
# 9. 更新 HUD → 三档 PM 显示
# ============================================================
old_hud_pm = '''            document.getElementById('hudPM25').innerHTML = `${indoorPM25.toFixed(1)} <span class="text-xs font-normal text-slate-400">µg/m³</span>`;'''

new_hud_pm = '''            document.getElementById('hudPM25').innerHTML = `${indoorPM2_5.toFixed(0)} <span class="text-xs font-normal text-slate-400">µg/m³</span>`;
            // Phase 2: 多粒径 HUD
            let pm1El = document.getElementById('hudPM1');
            let pm10El = document.getElementById('hudPM10');
            if (pm1El) pm1El.innerHTML = `${indoorPM1_0.toFixed(0)}`;
            if (pm10El) pm10El.innerHTML = `${indoorPM10.toFixed(0)}`;
            // PM1.0 颜色
            if (pm1El) pm1El.className = indoorPM1_0 > 50 ? 'text-lg font-bold font-mono text-rose-400' : 'text-lg font-bold font-mono text-sky-400';
            // PM10 颜色
            if (pm10El) pm10El.className = indoorPM10 > 75 ? 'text-lg font-bold font-mono text-rose-400' : 'text-lg font-bold font-mono text-amber-400';'''

html = html.replace(old_hud_pm, new_hud_pm)

# ============================================================
# 10. 更新氛围灯 badge（改为综合三档 PM）
# ============================================================
old_badge = '''            const badge = document.getElementById('hudAqiBadge');
            if (indoorPM25 <= 35) { badge.className = "px-2 py-0.5 text-[10px] font-bold rounded col-span-1 bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"; badge.innerText = "空气优"; }
            else if (indoorPM25 <= 75) { badge.className = "px-2 py-0.5 text-[10px] font-bold rounded col-span-1 bg-amber-500/20 text-amber-400 border border-amber-500/30"; badge.innerText = "良/轻度"; }
            else { badge.className = "px-2 py-0.5 text-[10px] font-bold rounded col-span-1 bg-rose-500/20 text-rose-400 border border-rose-500/30"; badge.innerText = "室内污染"; }'''

new_badge = '''            const badge = document.getElementById('hudAqiBadge');
            let worstPM = Math.max(indoorPM2_5, indoorPM10 * 0.6); // PM10 权重较低
            if (worstPM <= 35) { badge.className = "px-2 py-0.5 text-[10px] font-bold rounded col-span-1 bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"; badge.innerText = "空气优"; }
            else if (worstPM <= 75) { badge.className = "px-2 py-0.5 text-[10px] font-bold rounded col-span-1 bg-amber-500/20 text-amber-400 border border-amber-500/30"; badge.innerText = "良/轻度"; }
            else { badge.className = "px-2 py-0.5 text-[10px] font-bold rounded col-span-1 bg-rose-500/20 text-rose-400 border border-rose-500/30"; badge.innerText = "室内污染"; }'''

html = html.replace(old_badge, new_badge)

# ============================================================
# 11. 添加沉积网格更新函数 + 热力图渲染 (在 updateParticles 之前)
# ============================================================
depo_funcs = '''
        // ==================== Phase 2: 沉降热力图 ====================
        function initDepositionGrid() {
            depoGrid = [];
            for (let r = 0; r < DEPO_ROWS; r++) {
                depoGrid[r] = [];
                for (let c = 0; c < DEPO_COLS; c++) {
                    depoGrid[r][c] = { pm1: 0, pm2_5: 0, pm10: 0, resuspendable: 0 };
                }
            }
            totalResuspended = 0;
        }

        function updateDepositionGrid(dm1, dm25, dm10) {
            // dm* 是当前帧沉降总量 (mg)，均分到网格
            let perCell_m1  = dm1  / (DEPO_ROWS * DEPO_COLS);
            let perCell_m25 = dm25 / (DEPO_ROWS * DEPO_COLS);
            let perCell_m10 = dm10 / (DEPO_ROWS * DEPO_COLS);
            for (let r = 0; r < DEPO_ROWS; r++) {
                for (let c = 0; c < DEPO_COLS; c++) {
                    depoGrid[r][c].pm1   += perCell_m1;
                    depoGrid[r][c].pm2_5 += perCell_m25;
                    depoGrid[r][c].pm10  += perCell_m10;
                    // PM10 沉降量是可再悬浮的
                    depoGrid[r][c].resuspendable += perCell_m10;
                }
            }
        }

        function renderHeatmap() {
            if (!showHeatmap) return;
            let cellW = roomW / DEPO_COLS;
            let cellH = roomH / DEPO_ROWS;
            // 找最大沉降量用于归一化
            let maxVal = 0;
            for (let r = 0; r < DEPO_ROWS; r++)
                for (let c = 0; c < DEPO_COLS; c++)
                    maxVal = Math.max(maxVal, depoGrid[r][c].pm1 + depoGrid[r][c].pm2_5 + depoGrid[r][c].pm10);
            if (maxVal <= 0) return;

            for (let r = 0; r < DEPO_ROWS; r++) {
                for (let c = 0; c < DEPO_COLS; c++) {
                    let cell = depoGrid[r][c];
                    let total = cell.pm1 + cell.pm2_5 + cell.pm10;
                    let ratio = Math.min(1, total / Math.max(0.001, maxVal));
                    // 绿(低) → 黄(中) → 红(高)
                    let rCol, gCol, bCol;
                    if (ratio < 0.5) {
                        rCol = Math.floor(34  + (234-34)  * ratio * 2);
                        gCol = Math.floor(197 + (179-197) * ratio * 2);
                        bCol = Math.floor(94  + (8-94)    * ratio * 2);
                    } else {
                        rCol = Math.floor(234 + (239-234) * (ratio-0.5) * 2);
                        gCol = Math.floor(179 + (68-179)  * (ratio-0.5) * 2);
                        bCol = Math.floor(8   + (68-8)    * (ratio-0.5) * 2);
                    }
                    ctx.fillStyle = `rgba(${rCol},${gCol},${bCol},${0.15 + ratio * 0.25})`;
                    ctx.fillRect(roomX + c * cellW, roomY + r * cellH, cellW, cellH);
                }
            }
        }

        // 获取总沉降质量 (mg)
        function getTotalDeposition() {
            let total = 0;
            for (let r = 0; r < DEPO_ROWS; r++)
                for (let c = 0; c < DEPO_COLS; c++)
                    total += depoGrid[r][c].pm1 + depoGrid[r][c].pm2_5 + depoGrid[r][c].pm10;
            return total;
        }
'''

html = html.replace(
    "        // ==================== 粒子系统 ====================",
    depo_funcs + "\n        // ==================== 粒子系统 ===================="
)

# ============================================================
# 12. 渲染顺序：房间背景 → 热力图 → 流动指示器 → 粒子 → 组件
# ============================================================
# 在 "// 流动指示器" 之前插入热力图渲染
html = html.replace(
    "            // 流动指示器",
    "            // Phase 2: 沉降热力图\n            renderHeatmap();\n\n            // 流动指示器"
)

# ============================================================
# 13. 粒子系统：按沉积量调整陈腐粒子颜色
# (粒子系统本身不需要大幅修改——类型区分已经够用，但可增加尺寸变化)
# 让 stale (灰色) 粒子代表再悬浮大颗粒：稍大一些
# ============================================================
html = html.replace(
    "            // 粒子\n            particles.forEach(p => {\n                if (p.type === 'fresh') ctx.fillStyle = `rgba(52, 211, 153, ${Math.min(1, p.life / 50)})`;\n                else if (p.type === 'ambient') ctx.fillStyle = `rgba(56, 189, 248, ${Math.min(1, p.life / 50)})`;\n                else ctx.fillStyle = `rgba(148, 163, 184, ${Math.min(0.4, p.life / 40)})`;\n                ctx.beginPath(); ctx.arc(p.x, p.y, 2, 0, Math.PI * 2); ctx.fill();\n            });",
    '''            // 粒子 (Phase 2: 粒径尺寸区分)
            particles.forEach(p => {
                let radius = 2;
                if (p.type === 'fresh') {
                    ctx.fillStyle = `rgba(52, 211, 153, ${Math.min(1, p.life / 50)})`;
                    radius = 1.5; // 经过滤的细小颗粒
                } else if (p.type === 'ambient') {
                    ctx.fillStyle = `rgba(56, 189, 248, ${Math.min(1, p.life / 50)})`;
                    radius = 2;
                } else {
                    ctx.fillStyle = `rgba(148, 163, 184, ${Math.min(0.5, p.life / 40)})`;
                    radius = p.life < 60 ? 3.5 : 2.5; // 陈腐大颗粒更大(再悬浮PM10)
                }
                ctx.beginPath(); ctx.arc(p.x, p.y, radius, 0, Math.PI * 2); ctx.fill();
            });'''
)

# ============================================================
# 14. 更新 resetSimulation
# ============================================================
html = html.replace(
    "            indoorPM25 = 25.0;",
    '''            // Phase 2: 多粒径初始浓度
            indoorPM1_0 = 12.0;
            indoorPM2_5 = 25.0;
            indoorPM10 = 28.0;'''
)
html = html.replace(
    "            particles = [];",
    "            particles = [];\n            initDepositionGrid();"
)

# ============================================================
# 15. 更新保存/加载——spawnSimulation
# ============================================================
# 更新保存数据
html = html.replace(
    "                indoorPressure, indoorPM25, indoorTemp, indoorHumidity, indoorCO2,",
    "                indoorPressure, indoorPM2_5, indoorPM1_0, indoorPM10, indoorTemp, indoorHumidity, indoorCO2,"
)

# 更新加载数据
html = html.replace(
    "            indoorPM25 = state.indoorPM25;",
    '''            indoorPM2_5 = state.indoorPM2_5 !== undefined ? state.indoorPM2_5 : state.indoorPM25 || 25.0;
            indoorPM1_0 = state.indoorPM1_0 !== undefined ? state.indoorPM1_0 : 12.0;
            indoorPM10  = state.indoorPM10  !== undefined ? state.indoorPM10  : 28.0;'''
)

# 更新 snapshot 保存
html = html.replace(
    "                indoorPM25: round2(indoorPM25),",
    '''                indoorPM1_0: round2(indoorPM1_0),
                indoorPM2_5: round2(indoorPM2_5),
                indoorPM10: round2(indoorPM10),'''
)

# ============================================================
# 16. 更新录制数据表格（在录制弹窗中）——扩展表头
# ============================================================
# 更新表头
old_table_header = '''                            <th class="px-1.5 py-1">PM2.5</th>
                            <th class="px-1.5 py-1">压差</th>
                            <th class="px-1.5 py-1">PMV</th>'''

new_table_header = '''                            <th class="px-1.5 py-1">PM1.0</th>
                            <th class="px-1.5 py-1">PM2.5</th>
                            <th class="px-1.5 py-1">PM10</th>
                            <th class="px-1.5 py-1">压差</th>
                            <th class="px-1.5 py-1">PMV</th>'''

html = html.replace(old_table_header, new_table_header)

# 更新数据行
old_table_cell = '''                                <td class="px-1.5 py-0.5 text-emerald-400">${s.indoorPM25.toFixed(0)}</td>
                                <td class="px-1.5 py-0.5 ${s.indoorPressure > 0 ? 'text-rose-400' : 'text-blue-400'}">${s.indoorPressure.toFixed(2)}</td>'''

new_table_cell = '''                                <td class="px-1.5 py-0.5 text-sky-400">${(s.indoorPM1_0 || Math.round(s.indoorPM25*0.6)).toFixed(0)}</td>
                                <td class="px-1.5 py-0.5 text-emerald-400">${s.indoorPM2_5 !== undefined ? s.indoorPM2_5.toFixed(0) : s.indoorPM25.toFixed(0)}</td>
                                <td class="px-1.5 py-0.5 text-amber-400">${(s.indoorPM10 || Math.round(s.indoorPM25*1.8)).toFixed(0)}</td>
                                <td class="px-1.5 py-0.5 ${s.indoorPressure > 0 ? 'text-rose-400' : 'text-blue-400'}">${s.indoorPressure.toFixed(2)}</td>'''

html = html.replace(old_table_cell, new_table_cell)

# 更新 CSV 导出表头
html = html.replace(
    "                           'PM2.5(µg/m³)', '压差(Pa)', 'PMV', 'PPD(%)',",
    "                           'PM1.0(µg/m³)', 'PM2.5(µg/m³)', 'PM10(µg/m³)', '压差(Pa)', 'PMV', 'PPD(%)',"
)

# 更新 CSV 数据行
html = html.replace(
    "                    s.indoorTemp, s.indoorHumidity, s.indoorCO2, s.indoorPM25,",
    "                    s.indoorTemp, s.indoorHumidity, s.indoorCO2, (s.indoorPM1_0||Math.round(s.indoorPM25*0.6)), (s.indoorPM2_5!==undefined?s.indoorPM2_5:s.indoorPM25), (s.indoorPM10||Math.round(s.indoorPM25*1.8)),"
)

# ============================================================
# 17. 更新建议引擎 —— 多粒径 PM + 积灰 + 扬尘警告
# ============================================================
old_pm_suggestion = '''            // 4. PM2.5 建议
            if (indoorPM25 > 75) {
                suggestions.push({
                    type: 'pm25', level: 'danger',
                    icon: '😷', text: `室内 PM2.5 ${indoorPM25.toFixed(0)} µg/m³ 污染严重，建议开启空气净化器并关闭门窗`,
                    action: 'purify'
                });
            } else if (indoorPM25 > 35) {
                suggestions.push({
                    type: 'pm25', level: 'warning',
                    icon: '🍃', text: `室内 PM2.5 ${indoorPM25.toFixed(0)} µg/m³ 轻度污染，建议加强新风过滤或减少室内尘源`,
                    action: 'ventilate'
                });
            }'''

new_pm_suggestion = '''            // 4. 多粒径 PM 建议
            let worstPM = Math.max(indoorPM2_5, indoorPM10 * 0.7);
            if (worstPM > 75) {
                suggestions.push({
                    type: 'pm25', level: 'danger',
                    icon: '😷', text: `室内颗粒物超标（PM2.5=${indoorPM2_5.toFixed(0)}, PM10=${indoorPM10.toFixed(0)} µg/m³），建议开启空气净化器并关闭门窗`,
                    action: 'purify'
                });
            } else if (worstPM > 35) {
                let pmSuffix = indoorPM10 > 60 ? ` (PM10 ${indoorPM10.toFixed(0)}µg/m³ 大颗粒偏高，注意积灰)` : '';
                suggestions.push({
                    type: 'pm25', level: 'warning',
                    icon: '🍃', text: `室内颗粒物轻度污染 PM2.5=${indoorPM2_5.toFixed(0)}µg/m³${pmSuffix}，建议加强新风过滤`,
                    action: 'ventilate'
                });
            }'''

html = html.replace(old_pm_suggestion, new_pm_suggestion)

# 添加积灰/扬尘建议（在 PMV 建议之后）
html = html.replace(
    "            // 6. 压差建议",
    '''            // 5.5 积灰/扬尘警告
            let totalDep = getTotalDeposition();
            if (totalDep > 10) {
                suggestions.push({
                    type: 'dust', level: 'warning',
                    icon: '🧹', text: `累计沉降 ${totalDep.toFixed(1)} mg 颗粒物，桌面/地面可能已有可见积灰，建议清洁`,
                    action: 'clean'
                });
            }
            if (totalResuspended > 5) {
                suggestions.push({
                    type: 'resuspension', level: 'info',
                    icon: '💨', text: `气流已扬起 ${totalResuspended.toFixed(1)} mg 沉积灰尘，注意避免风扇直吹桌面`,
                    action: 'reduce_wind'
                });
            }

            // 6. 压差建议'''
)

# ============================================================
# 18. 添加侧边栏颗粒物图层控制 UI（在 "3. 室内组件" 之后、"4. 数据管理" 之前）
# ============================================================
pm_layer_ui = '''
            <hr class="border-slate-800" />

            <section class="space-y-2.5">
                <h2 class="text-xs font-semibold text-slate-400 uppercase tracking-wider">3.5 颗粒物图层</h2>
                <div class="bg-slate-950 p-2 rounded border border-slate-800 space-y-1.5">
                    <div class="flex items-center justify-between">
                        <span class="text-[10px] text-slate-400">🟡 PM10 大颗粒 (可见灰尘)</span>
                        <span id="pm10Label" class="text-[10px] font-mono text-amber-400">-- µg/m³</span>
                    </div>
                    <div class="flex items-center justify-between">
                        <span class="text-[10px] text-slate-400">🟢 PM2.5 细颗粒物</span>
                        <span id="pm25Label" class="text-[10px] font-mono text-emerald-400">-- µg/m³</span>
                    </div>
                    <div class="flex items-center justify-between">
                        <span class="text-[10px] text-slate-400">🔵 PM1.0 超细颗粒物</span>
                        <span id="pm1Label" class="text-[10px] font-mono text-sky-400">-- µg/m³</span>
                    </div>
                    <hr class="border-slate-800 my-1">
                    <div class="flex items-center justify-between">
                        <span class="text-[10px] text-slate-400">沉降热力图</span>
                        <button id="heatmapToggle" onclick="showHeatmap=!showHeatmap;updateHeatmapBtn()" class="text-[10px] px-2 py-0.5 rounded border transition cursor-pointer bg-emerald-500/20 text-emerald-400 border-emerald-500/30">ON</button>
                    </div>
                    <div class="flex items-center justify-between">
                        <span class="text-[10px] text-slate-400">累计沉降量</span>
                        <span id="totalDepLabel" class="text-[10px] font-mono text-yellow-400">0 mg</span>
                    </div>
                    <div class="flex items-center justify-between">
                        <span class="text-[10px] text-slate-400">再悬浮量</span>
                        <span id="resuspendLabel" class="text-[10px] font-mono text-rose-400">0 mg</span>
                    </div>
                    <button onclick="initDepositionGrid()" class="w-full py-1 text-[10px] rounded border transition cursor-pointer bg-slate-800 text-slate-400 border-slate-700 hover:bg-slate-700">🗑 重置沉降图</button>
                </div>
            </section>
'''

html = html.replace(
    "            <hr class=\"border-slate-800\" />\n\n            <section class=\"space-y-2.5\">\n                <h2 class=\"text-xs font-semibold text-slate-400 uppercase tracking-wider\">4. 数据管理</h2>",
    pm_layer_ui + "\n            <hr class=\"border-slate-800\" />\n\n            <section class=\"space-y-2.5\">\n                <h2 class=\"text-xs font-semibold text-slate-400 uppercase tracking-wider\">4. 数据管理</h2>"
)

# ============================================================
# 19. 添加 HUD 多粒径显示 (在室内 PM2.5 显示后面增加 PM1.0/PM10)
# ============================================================
hud_multi_pm = '''
                    <div class="bg-slate-950/50 border border-slate-800 rounded p-1 text-center col-span-1 flex flex-col justify-center">
                        <div class="text-[9px] text-slate-500 font-medium">PM1.0</div>
                        <div id="hudPM1" class="text-lg font-bold font-mono text-sky-400">--</div>
                    </div>
                    <div class="bg-slate-950/50 border border-slate-800 rounded p-1 text-center col-span-1 flex flex-col justify-center">
                        <div class="text-[9px] text-slate-500 font-medium">PM10</div>
                        <div id="hudPM10" class="text-lg font-bold font-mono text-amber-400">--</div>
                    </div>'''

# 在 hudPM25 的 div 结束后插入
# 找 "室内 PM2.5" 所在的 HUD div 块
hud_pm25_block = '''                    <div class="bg-slate-950/50 border border-slate-800 rounded p-1 text-center col-span-1 flex flex-col justify-center">
                        <div class="text-xs text-slate-400 font-medium">室内 PM2.5</div>
                        <div id="hudPM25" class="text-2xl font-bold font-mono text-emerald-400 mt-0.5">-- <span class="text-xs font-normal text-slate-400">µg/m³</span></div>
                    </div>'''

html = html.replace(hud_pm25_block, hud_pm25_block + "\n" + hud_multi_pm)

# ============================================================
# 20. 更新 HUD 更新函数，增加热力图按钮状态和颗粒物标签更新
# ============================================================
# 在 updateHUD 尾部（last closing brace before next function）添加 layer stats 更新
html = html.replace(
    "            }\n        }\n\n        // ==================== 粒子系统 ====================",
    '''            }
            // Phase 2: 颗粒物图层标签
            let pm1l = document.getElementById('pm1Label');
            let pm25l = document.getElementById('pm25Label');
            let pm10l = document.getElementById('pm10Label');
            let tdl = document.getElementById('totalDepLabel');
            let rsl = document.getElementById('resuspendLabel');
            if (pm1l) pm1l.innerText = indoorPM1_0.toFixed(0) + ' µg/m³';
            if (pm25l) pm25l.innerText = indoorPM2_5.toFixed(0) + ' µg/m³';
            if (pm10l) pm10l.innerText = indoorPM10.toFixed(0) + ' µg/m³';
            if (tdl) tdl.innerText = getTotalDeposition().toFixed(1) + ' mg';
            if (rsl) rsl.innerText = totalResuspended.toFixed(1) + ' mg';
        }

        function updateHeatmapBtn() {
            let btn = document.getElementById('heatmapToggle');
            if (!btn) return;
            if (showHeatmap) {
                btn.className = "text-[10px] px-2 py-0.5 rounded border transition cursor-pointer bg-emerald-500/20 text-emerald-400 border-emerald-500/30";
                btn.innerText = "ON";
            } else {
                btn.className = "text-[10px] px-2 py-0.5 rounded border transition cursor-pointer bg-slate-800 text-slate-500 border-slate-700";
                btn.innerText = "OFF";
            }
        }

        // ==================== 粒子系统 ===================='''
)

# ============================================================
# 21. 初始化时调用 initDepositionGrid
# ============================================================
html = html.replace(
    "        // ==================== 初始化 ====================",
    '''        // ==================== 初始化 ====================
        initDepositionGrid();'''
)

# ============================================================
# 22. 更新 recording snapshot 的 summary（平均 PM 显示）
# ============================================================
old_avg_pmv = '''                    <div class="text-[10px] text-slate-500">平均PMV</div>
                    <div class="text-sm font-bold ${Math.abs(avgStat(snaps, 'PMV')) > 1.5 ? 'text-rose-400' : 'text-yellow-400'}">${avgStat(snaps, 'PMV').toFixed(1)}</div>'''

new_avg_pmv = '''                    <div class="text-[10px] text-slate-500">平均PM2.5/PM10</div>
                    <div class="text-sm font-bold text-emerald-400">${avgStat(snaps, 'indoorPM2_5', 'indoorPM25').toFixed(0)}/${avgStat(snaps, 'indoorPM10').toFixed(0)}</div>
                </div>
                <div class="bg-slate-900/50 rounded p-1 text-center">
                    <div class="text-[10px] text-slate-500">平均PMV</div>
                    <div class="text-sm font-bold ${Math.abs(avgStat(snaps, 'PMV')) > 1.5 ? 'text-rose-400' : 'text-yellow-400'}">${avgStat(snaps, 'PMV').toFixed(1)}</div>'''

html = html.replace(old_avg_pmv, new_avg_pmv)

# Fix avgStat: allow fallback field name for backwards compat
html = html.replace(
    "        function avgStat(snaps, key) {",
    "        function avgStat(snaps, key, fallbackKey) {"
)
html = html.replace(
    "            let vals = snaps.filter(s => typeof s[key] === 'number').map(s => s[key]);",
    "            let vals = snaps.filter(s => typeof s[key] === 'number').map(s => s[key]);\n            if (vals.length === 0 && fallbackKey) { vals = snaps.filter(s => typeof s[fallbackKey] === 'number').map(s => s[fallbackKey]); }"
)

# ============================================================
# 23. 图例更新
# ============================================================
html = html.replace(
    "            <div class=\"flex items-center gap-2\"><span class=\"w-2 h-2 rounded-full bg-slate-600 inline-block\"></span> 灰色颗粒：滞留时间久、因人体活动引起扬尘沉积的受污染陈旧混浊废气</div>",
    '''            <div class="flex items-center gap-2"><span class="w-2 h-2 rounded-full bg-slate-600 inline-block\"></span> 灰色大颗粒：滞留/再悬浮 PM10 大颗粒 (可见灰尘级)</div>
            <div class="flex items-center gap-2 mt-1"><span class="text-[10px] text-amber-400\">🟨 热力图黄色</span><span class="text-[10px] text-slate-400 ml-1">→ 沉降热点区 (桌面/角落积灰)</span></div>'''
)

# ============================================================
# 写入文件
# ============================================================
with open("web/v2-comfort/v2.0-alpha.html", "w", encoding="utf-8") as f:
    f.write(html)

print("✅ Phase 2 修改完成")
print(f"文件大小: {len(html)} 字节")
print(f"行数: {html.count(chr(10)) + 1}")
