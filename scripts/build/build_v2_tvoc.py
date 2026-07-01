#!/usr/bin/env python3
"""REQ-22: VOC/TVOC 模拟 + 空气新鲜度评价 — 构建脚本"""

import re

SRC = "web/v2-comfort/v2.0-alpha.html"

with open(SRC, "r", encoding="utf-8") as f:
    html = f.read()

patches = 0

# ============ PATCH 1: 更新版本头部注释 ============
old = """  项目：人体舒适度与空间空气质量·温湿度评估模型
  版本：v2.3 (REQ-18: 场景预设库)
  日期：2026-07-01
  功能：多粒径颗粒物(PM1.0/2.5/10) + 沉降热力图 + 再悬浮 + 湿度/CO₂/PMV-PPD + 风扇摇头 + 24h时间 + 动态建议 + 场景预设库(8个)
  物理模型：Stokes 多粒径沉降 + 再悬浮 + Fanger PMV (ISO 7730:2005) + CO₂ 质量守恒 + 热湿耦合 + 昼夜温湿曲线"""
new = """  项目：人体舒适度与空间空气质量·温湿度评估模型
  版本：v2.6 (REQ-22: VOC/TVOC + 空气新鲜度)
  日期：2026-07-01
  功能：VOC/TVOC模拟·空气新鲜度·多粒径颗粒物(PM1.0/2.5/10) + 沉降热力图 + 再悬浮 + 湿度/CO₂/PMV-PPD + 风扇摇头 + 24h时间 + 动态建议 + 场景预设库(8个) + 综合舒适度 + 移动端
  物理模型：TVOC质量守恒 + Stokes 多粒径沉降 + 再悬浮 + Fanger PMV (ISO 7730:2005) + CO₂ 质量守恒 + 热湿耦合 + 昼夜温湿曲线"""
assert old in html, "PATCH 1: old header not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 2: 更新 <title> ============
old = """    <title>室内空气动力学沙盘 v2.3 — 场景预设库·颗粒物深化·舒适度评估</title>"""
new = """    <title>室内空气动力学沙盘 v2.6 — TVOC·新鲜度·场景预设库·颗粒物·舒适度</title>"""
assert old in html, "PATCH 2: old title not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 3: 更新页头 h1 和副标题 ============
old = """                室内空气动力学沙盘 v2.3 · 场景预设库
            </h1>
            <p class="text-xs text-slate-400 mt-1"> 多粒径颗粒物 · 沉降热力图 · 再悬浮 · 舒适度 · 8套预设</p>"""
new = """                室内空气动力学沙盘 v2.6 · TVOC + 空气新鲜度
            </h1>
            <p class="text-xs text-slate-400 mt-1"> TVOC模拟 · 新鲜度评价 · 颗粒物 · 舒适度 · 8套预设</p>"""
assert old in html, "PATCH 3: old h1 not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 4: 添加 indoorTVOC 状态变量 (在 indoorCO2 之后) ============
old = """        let indoorCO2 = 450.0;"""
new = """        let indoorCO2 = 450.0;
        let indoorTVOC = 300.0;  // TVOC 浓度 (µg/m³) — REQ-22"""
assert old in html, "PATCH 4: indoorCO2 not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 5: 添加 TVOC 模拟 (在 CO₂ 模拟之后) ============
old = """            indoorCO2 += co2Delta;
            indoorCO2 = Math.max(400, Math.min(5000, indoorCO2));

            // PMV/PPD"""
new = """            indoorCO2 += co2Delta;
            indoorCO2 = Math.max(400, Math.min(5000, indoorCO2));

            // ── REQ-22: TVOC 模拟 ──
            // 源项: ① 材料持续散发 (~80 µg/m³·h 基线) ② 人体生物散发 (代谢相关, ~60 µg/m³·h @1.0 met)
            // 汇项: ① 新风/通风稀释 ② 自然降解 (半衰期 ~2h = 9.6e-5 s⁻¹)
            let tvocDelta = 0;
            const tvocEmissionBase = 80 / 3600;           // 材料本底散发 (µg/m³·s)
            const tvocEmissionHuman = 60 / 3600;          // 单人散发 (µg/m³·s)
            const tvocDegradationRate = 9.6e-5;           // 自然降解速率 (s⁻¹)
            const tvocOutdoorRef = 80.0;                  // 室外 TVOC 参考浓度 (µg/m³)

            // 材料散发 + 人体散发(与代谢率相关)
            tvocDelta += tvocEmissionBase * (roomArea / 15);           // 面积比例缩放
            if (isHumanActive) {
                tvocDelta += tvocEmissionHuman * metabolicRate / 1.0;   // met 越高散发越大
            }
            // 新风/通风去除 (与 CO₂ 相同机制)
            components.forEach(c => {
                if (c.type === 'freshair') {
                    tvocDelta += (c.capacity / 3600) / Volume * (tvocOutdoorRef - indoorTVOC);
                }
                if ((c.type === 'window' || c.type === 'door') && c.flowDirection === 'in') {
                    tvocDelta += (c.flowRate / 3600) / Volume * (tvocOutdoorRef - indoorTVOC);
                }
            });
            // 自然降解
            tvocDelta -= indoorTVOC * tvocDegradationRate;

            indoorTVOC += tvocDelta;
            indoorTVOC = Math.max(10, Math.min(5000, indoorTVOC));

            // PMV/PPD"""
assert old in html, "PATCH 5: CO2/PVMPPD transition not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 6: 在 calculateComfortScore 之前添加 calculateFreshnessIndex ============
old = """        function calculateComfortScore() {"""
freshness_code = """
        // ── REQ-22: 空气新鲜度评价 ──
        const FRESHNESS_GRADES = [
            { min: 85, label: '清新', emoji: '🌿', color: '#4ade80', textColor: '#86efac' },
            { min: 65, label: '良好', emoji: '🍃', color: '#22d3ee', textColor: '#67e8f9' },
            { min: 45, label: '一般', emoji: '💨', color: '#facc15', textColor: '#fde047' },
            { min: 25, label: '沉闷', emoji: '😟', color: '#fb923c', textColor: '#fdba74' },
            { min: 0,  label: '污浊', emoji: '☠️', color: '#f87171', textColor: '#fca5a5' }
        ];

        function calculateFreshnessIndex() {
            // TVOC 评分 (0-100): 50→100, 2000→0
            let tvocScore = Math.max(0, 100 - (indoorTVOC / 2000) * 100);
            // CO₂ 评分 (0-100): 400→100, 2000→0
            let co2Fresh = Math.max(0, 100 - ((indoorCO2 - 400) / 1600) * 100);
            // 湿度适配 (偏离 50% 衰减)
            let humFresh = Math.max(0, 100 * (1 - Math.pow(Math.abs(indoorHumidity - 50) / 40, 2)));
            // 综合新鲜度: TVOC 60% + CO₂ 30% + 湿度 10%
            let raw = tvocScore * 0.60 + co2Fresh * 0.30 + humFresh * 0.10;
            let idx = Math.round(Math.max(0, Math.min(100, raw)));
            // 确定等级
            let grade = FRESHNESS_GRADES[FRESHNESS_GRADES.length - 1];
            for (let i = 0; i < FRESHNESS_GRADES.length; i++) {
                if (idx >= FRESHNESS_GRADES[i].min) { grade = FRESHNESS_GRADES[i]; break; }
            }
            return { index: idx, grade: grade, tvoc: tvocScore };
        }
"""
assert old in html, "PATCH 6: calculateComfortScore not found"
html = html.replace(old, freshness_code + "\n" + old, 1)
patches += 1

# ============ PATCH 7: 更新 calculateComfortScore — 添加 freshness 子维度并重新平衡权重 ============
old = """            // ── 加权综合（0-100）──
            let rawScore = pmvScore * 0.40 + pm25Score * 0.25 + co2Score * 0.20 + humScore * 0.15;"""
new = """            // ── 5. 新鲜度评分 (REQ-22): 基于 TVOC — 
            let freshness = calculateFreshnessIndex();
            let freshScore = freshness.index;

            // ── 加权综合（0-100）──  PMV 37% + PM2.5 23% + CO₂ 18% + 湿度 14% + 新鲜度 8%
            let rawScore = pmvScore * 0.37 + pm25Score * 0.23 + co2Score * 0.18 + humScore * 0.14 + freshScore * 0.08;"""
assert old in html, "PATCH 7: weighted score line not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 8: 更新 calculateComfortScore 返回值 — 包含 freshness ============
old = """            return { score: finalScore, grade: grade, subs: { pmv: pmvScore, pm25: pm25Score, co2: co2Score, humidity: humScore } };"""
new = """            return { score: finalScore, grade: grade, subs: { pmv: pmvScore, pm25: pm25Score, co2: co2Score, humidity: humScore, fresh: freshScore } };"""
assert old in html, "PATCH 8: return subs not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 9: 在 CO₂ HUD 卡后添加 TVOC 子行 ============
old = """            <div class="bg-slate-900/85 backdrop-blur border border-slate-800 rounded-xl p-2.5 shadow-xl flex items-center justify-between">
                <div>
                    <div class="text-[10px] text-slate-400 font-medium">室内 CO₂</div>
                    <div id="hudCO2" class="text-lg font-bold font-mono text-green-400 mt-0.5">-- <span class="text-[10px] font-normal text-slate-400">ppm</span></div>
                </div>
            </div>

            <div class="bg-slate-900/85 backdrop-blur border border-slate-800 rounded-xl p-2.5 shadow-xl flex items-center justify-between">
                <div>
                    <div class="text-[10px] text-slate-400 font-medium">PMV 舒适度</div>
                    <div id="hudPMV" class="text-lg font-bold font-mono text-yellow-400 mt-0.5">-- <span class="text-[10px] font-normal text-slate-400">PMV</span></div>
                </div>
            </div>"""

new = """            <div class="bg-slate-900/85 backdrop-blur border border-slate-800 rounded-xl p-2.5 shadow-xl">
                <div class="flex items-center justify-between">
                    <div class="text-[10px] text-slate-400 font-medium">室内 CO₂</div>
                    <div id="hudTVOCGrade" class="text-[9px] font-bold px-1.5 py-0.5 rounded bg-slate-800 text-slate-500">--</div>
                </div>
                <div id="hudCO2" class="text-lg font-bold font-mono text-green-400 mt-0.5">-- <span class="text-[10px] font-normal text-slate-400">ppm</span></div>
                <div class="flex items-center justify-between mt-1 pt-1 border-t border-slate-800/50">
                    <span class="text-[9px] text-slate-500">TVOC</span>
                    <span id="hudTVOC" class="text-xs font-mono text-purple-400">-- <span class="text-[9px] text-slate-500">µg/m³</span></span>
                </div>
            </div>

            <div class="bg-slate-900/85 backdrop-blur border border-slate-800 rounded-xl p-2.5 shadow-xl flex items-center justify-between">
                <div>
                    <div class="text-[10px] text-slate-400 font-medium">PMV 舒适度</div>
                    <div id="hudPMV" class="text-lg font-bold font-mono text-yellow-400 mt-0.5">-- <span class="text-[10px] font-normal text-slate-400">PMV</span></div>
                </div>
            </div>"""

assert old in html, "PATCH 9: CO2 card + PMV card sequence not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 10: 更新 renderComfortScore — 添加新鲜度分维度条 ============
old = """            subtext.textContent = `综合 PMV · PM2.5 · CO₂ · 湿度`;"""
new = """            subtext.textContent = `综合 PMV · PM2.5 · CO₂ · 湿度 · 新鲜度`;
            // REQ-22: 新鲜度条形 — 使用已有的 barCO2 之后的 bar (barFresh)
            let barFresh = document.getElementById('barFresh');
            if (barFresh) barFresh.style.width = cs.subs.fresh.toFixed(0) + '%';"""
assert old in html, "PATCH 10: subtext not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 11: 在舒适度仪表盘 HTML 中添加 barFresh ============
old = """                        <span class="text-[9px] text-slate-500 w-9">湿度</span>
                        <div class="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden"><div id="barHumidity" class="h-full rounded-full bg-blue-400" style="width:50%"></div></div>
                    </div>"""
new = """                        <span class="text-[9px] text-slate-500 w-9">湿度</span>
                        <div class="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden"><div id="barHumidity" class="h-full rounded-full bg-blue-400" style="width:50%"></div></div>
                    </div>
                    <div class="flex items-center gap-1.5">
                        <span class="text-[9px] text-slate-500 w-9">新鲜度</span>
                        <div class="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden"><div id="barFresh" class="h-full rounded-full bg-purple-400" style="width:50%"></div></div>
                    </div>"""
assert old in html, "PATCH 11: barHumidity not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 12: 更新 CO₂ HUD 更新逻辑 — 同时更新 TVOC ============
old = """            const co2Elem = document.getElementById('hudCO2');
            if (co2Elem) {
                co2Elem.innerHTML = `${indoorCO2.toFixed(0)} <span class="text-[10px] font-normal text-slate-400">ppm</span>`;
                if (indoorCO2 > 1000) co2Elem.parentElement.classList.add('border-red-500/50');
                else co2Elem.parentElement.classList.remove('border-red-500/50');
            }"""
new = """            const co2Elem = document.getElementById('hudCO2');
            if (co2Elem) {
                co2Elem.innerHTML = `${indoorCO2.toFixed(0)} <span class="text-[10px] font-normal text-slate-400">ppm</span>`;
                if (indoorCO2 > 1000) co2Elem.parentElement.parentElement.classList.add('border-red-500/50');
                else co2Elem.parentElement.parentElement.classList.remove('border-red-500/50');
            }

            // ── REQ-22: TVOC HUD 更新 ──
            const tvocElem = document.getElementById('hudTVOC');
            const tvocGrade = document.getElementById('hudTVOCGrade');
            if (tvocElem) {
                tvocElem.innerHTML = `${indoorTVOC.toFixed(0)} <span class="text-[9px] text-slate-500">µg/m³</span>`;
                let fi = calculateFreshnessIndex();
                tvocElem.className = `text-xs font-mono`;
                if (indoorTVOC > 1000) tvocElem.classList.add('text-rose-400');
                else if (indoorTVOC > 500) tvocElem.classList.add('text-amber-400');
                else tvocElem.classList.add('text-purple-400');
            }
            if (tvocGrade) {
                let fi = calculateFreshnessIndex();
                tvocGrade.textContent = fi.grade.emoji + ' ' + fi.grade.label;
                tvocGrade.style.color = fi.grade.textColor;
                tvocGrade.style.backgroundColor = fi.grade.color + '20';
            }"""
assert old in html, "PATCH 12: co2Elem update not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 13: 在建议引擎中新增 TVOC 建议 ============
old = """            // 5. PMV/PPD 建议"""
new = """            // 4.5 TVOC 建议 (REQ-22)
            if (indoorTVOC > 2000) {
                suggestions.push({
                    type: 'tvoc', level: 'danger',
                    icon: '☠️', text: `室内 TVOC ${indoorTVOC.toFixed(0)} µg/m³ 严重超标（>2000µg/m³），空气已污浊，请立即大量通风换气`,
                    action: 'ventilate'
                });
            } else if (indoorTVOC > 1000) {
                suggestions.push({
                    type: 'tvoc', level: 'warning',
                    icon: '💨', text: `室内 TVOC ${indoorTVOC.toFixed(0)} µg/m³ 偏高（>1000µg/m³），空气较沉闷，建议增加新风量`,
                    action: 'ventilate_fresh'
                });
            } else if (indoorTVOC > 500) {
                suggestions.push({
                    type: 'tvoc', level: 'info',
                    icon: '🍃', text: `室内 TVOC ${indoorTVOC.toFixed(0)} µg/m³，新鲜度一般，可适当通风保持`,
                    action: 'ventilate_light'
                });
            }

            // 5. PMV 建议 (REQ-02 + PMV fix)"""
assert old in html, "PATCH 13: PMV suggestion section not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 14: 更新 collectFullState — 包含 indoorTVOC ============
old = """                indoorPressure, indoorPM2_5, indoorPM1_0, indoorPM10, indoorTemp, indoorHumidity, indoorCO2,"""
new = """                indoorPressure, indoorPM2_5, indoorPM1_0, indoorPM10, indoorTemp, indoorHumidity, indoorCO2, indoorTVOC,"""
assert old in html, "PATCH 14: collectFullState not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 15: 更新 applyFullState — 包含 indoorTVOC ============
old = """            indoorCO2 = state.indoorCO2;
            PMV = state.PMV;"""
new = """            indoorCO2 = state.indoorCO2;
            indoorTVOC = state.indoorTVOC || 300.0;  // REQ-22: 后向兼容旧保存
            PMV = state.PMV;"""
assert old in html, "PATCH 15: applyFullState CO2 not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 16: 更新 resetSimulation — 包含 indoorTVOC ============
old = """            indoorCO2 = 450.0;
            PMV = 0.0;"""
new = """            indoorCO2 = 450.0;
            indoorTVOC = 300.0;  // REQ-22
            PMV = 0.0;"""
assert old in html, "PATCH 16: resetSimulation CO2/PVMPPD not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 17: 在录制 snapshot 中添加 indoorTVOC ============
old = """                indoorCO2: Math.round(indoorCO2),
                indoorPM1_0: round2(indoorPM1_0),"""
new = """                indoorCO2: Math.round(indoorCO2),
                indoorTVOC: Math.round(indoorTVOC),
                indoorPM1_0: round2(indoorPM1_0),"""
assert old in html, "PATCH 17: recording snapshot not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 18: 录制表格表头 添加 TVOC 列 ============
old = """                            <th class="px-1.5 py-1">CO₂</th>
                            <th class="px-1.5 py-1">PM2.5</th>"""
new = """                            <th class="px-1.5 py-1">CO₂</th>
                            <th class="px-1.5 py-1">TVOC</th>
                            <th class="px-1.5 py-1">PM2.5</th>"""
assert old in html, "PATCH 18: recording table header not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 19: 录制数据行 添加 TVOC 列 ============
old = """                                <td class="px-1.5 py-0.5 ${s.indoorCO2>1000?'text-red-400':'text-green-400'}">${s.indoorCO2}</td>
                                <td class="px-1.5 py-0.5 text-sky-400">${(s.indoorPM1_0 || Math.round(s.indoorPM2_5*0.6)).toFixed(0)}</td>"""
new = """                                <td class="px-1.5 py-0.5 ${s.indoorCO2>1000?'text-red-400':'text-green-400'}">${s.indoorCO2}</td>
                                <td class="px-1.5 py-0.5 text-purple-300">${(s.indoorTVOC||300).toFixed(0)}</td>
                                <td class="px-1.5 py-0.5 text-sky-400">${(s.indoorPM1_0 || Math.round(s.indoorPM2_5*0.6)).toFixed(0)}</td>"""
assert old in html, "PATCH 19: recording data row not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 20: 录制摘要卡片 添加 TVOC 峰值 ============
old = """                <div class="text-center">
                    <div class="text-[10px] text-slate-500">CO₂峰值</div>
                    <div class="text-sm font-bold ${maxStat(snaps, 'indoorCO2') > 1000 ? 'text-red-400' : 'text-green-400'}">${maxStat(snaps, 'indoorCO2')}ppm</div>
                    <div class="text-[10px] text-slate-500">${first.indoorCO2} → ${last.indoorCO2}</div>
                </div>"""
new = """                <div class="text-center">
                    <div class="text-[10px] text-slate-500">CO₂峰值</div>
                    <div class="text-sm font-bold ${maxStat(snaps, 'indoorCO2') > 1000 ? 'text-red-400' : 'text-green-400'}">${maxStat(snaps, 'indoorCO2')}ppm</div>
                    <div class="text-[10px] text-slate-500">${first.indoorCO2} → ${last.indoorCO2}</div>
                </div>
                <div class="text-center">
                    <div class="text-[10px] text-slate-500">TVOC峰值</div>
                    <div class="text-sm font-bold ${maxStat(snaps, 'indoorTVOC') > 1000 ? 'text-red-400' : 'text-purple-400'}">${maxStat(snaps, 'indoorTVOC', 300)}µg/m³</div>
                    <div class="text-[10px] text-slate-500">${first.indoorTVOC||300} → ${last.indoorTVOC||300}</div>
                </div>"""
assert old in html, "PATCH 20: CO2 peak card not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 21: CSV 导出 添加 TVOC 列 ============
old = """            let headers = ['#', '模拟天数', '模拟时间', '室内温度(°C)', '室内湿度(%)', 'CO₂(ppm)',
                           'PM1.0(µg/m³)', 'PM2.5(µg/m³)', 'PM10(µg/m³)', '压差(Pa)', 'PMV', 'PPD(%)',"""
new = """            let headers = ['#', '模拟天数', '模拟时间', '室内温度(°C)', '室内湿度(%)', 'CO₂(ppm)', 'TVOC(µg/m³)',
                           'PM1.0(µg/m³)', 'PM2.5(µg/m³)', 'PM10(µg/m³)', '压差(Pa)', 'PMV', 'PPD(%)',"""
assert old in html, "PATCH 21: CSV header not found"
html = html.replace(old, new, 1)
patches += 1

# PATCH 21B: CSV 数据行 添加 TVOC
old = """                    s.indoorTemp, s.indoorHumidity, s.indoorCO2, (s.indoorPM1_0||Math.round(s.indoorPM25*0.6)), (s.indoorPM2_5!==undefined?s.indoorPM2_5:s.indoorPM25), (s.indoorPM10||Math.round(s.indoorPM25*1.8)),"""
new = """                    s.indoorTemp, s.indoorHumidity, s.indoorCO2, (s.indoorTVOC||300), (s.indoorPM1_0||Math.round(s.indoorPM25*0.6)), (s.indoorPM2_5!==undefined?s.indoorPM2_5:s.indoorPM25), (s.indoorPM10||Math.round(s.indoorPM25*1.8)),"""
assert old in html, "PATCH 21B: CSV data row not found"
html = html.replace(old, new, 1)
patches += 1

# ============ PATCH 22: 更新所有 8 个预设场景 — 添加 tvoc 字段 ============
# 武汉夏季书房
old = """                temp: 26.0, humid: 65, co2: 650,
                pm1: 8, pm2_5: 18, pm10: 22,
                pmv: 0.5, ppd: 10, met: 1.0, clo: 0.5,"""
new = """                temp: 26.0, humid: 65, co2: 650, tvoc: 350,
                pm1: 8, pm2_5: 18, pm10: 22,
                pmv: 0.5, ppd: 10, met: 1.0, clo: 0.5,"""
assert old in html, "PATCH 22a: wuhan summer not found"
html = html.replace(old, new, 1)

# 武汉冬季书房
old = """                temp: 20.0, humid: 40, co2: 900,
                pm1: 15, pm2_5: 35, pm10: 45,
                pmv: -0.8, ppd: 19, met: 1.0, clo: 1.0,"""
new = """                temp: 20.0, humid: 40, co2: 900, tvoc: 650,
                pm1: 15, pm2_5: 35, pm10: 45,
                pmv: -0.8, ppd: 19, met: 1.0, clo: 1.0,"""
assert old in html, "PATCH 22b: wuhan winter not found"
html = html.replace(old, new, 1)

# 武汉梅雨季书房
old = """                temp: 28.0, humid: 85, co2: 750,
                pm1: 10, pm2_5: 25, pm10: 30,
                pmv: 2.1, ppd: 80, met: 1.0, clo: 0.5,"""
new = """                temp: 28.0, humid: 85, co2: 750, tvoc: 500,
                pm1: 10, pm2_5: 25, pm10: 30,
                pmv: 2.1, ppd: 80, met: 1.0, clo: 0.5,"""
assert old in html, "PATCH 22c: wuhan meiyu not found"
html = html.replace(old, new, 1)

# 武汉春秋季书房
old = """                temp: 21.0, humid: 55, co2: 500,
                pm1: 8, pm2_5: 20, pm10: 25,"""
new = """                temp: 21.0, humid: 55, co2: 500, tvoc: 200,
                pm1: 8, pm2_5: 20, pm10: 25,"""
assert old in html, "PATCH 22d: wuhan spring not found"
html = html.replace(old, new, 1)

# 夏季卧室夜间
old = """                temp: 25.0, humid: 60, co2: 800,
                pm1: 6, pm2_5: 12, pm10: 15,"""
new = """                temp: 25.0, humid: 60, co2: 800, tvoc: 400,
                pm1: 6, pm2_5: 12, pm10: 15,"""
assert old in html, "PATCH 22e: summer bedroom not found"
html = html.replace(old, new, 1)

# 新风机正压优化
old = """                temp: 24.0, humid: 55, co2: 420,
                pm1: 5, pm2_5: 10, pm10: 15,"""
new = """                temp: 24.0, humid: 55, co2: 420, tvoc: 150,
                pm1: 5, pm2_5: 10, pm10: 15,"""
assert old in html, "PATCH 22f: overpressure not found"
html = html.replace(old, new, 1)

# 净化器+循环扇
old = """                temp: 22.0, humid: 45, co2: 1000,
                pm1: 3, pm2_5: 8, pm10: 10,"""
new = """                temp: 22.0, humid: 45, co2: 1000, tvoc: 800,
                pm1: 3, pm2_5: 8, pm10: 10,"""
assert old in html, "PATCH 22g: purifier+circulator not found"
html = html.replace(old, new, 1)

# 极端污染日
old = """                temp: 21.0, humid: 50, co2: 700,
                pm1: 60, pm2_5: 150, pm10: 200,"""
new = """                temp: 21.0, humid: 50, co2: 700, tvoc: 300,
                pm1: 60, pm2_5: 150, pm10: 200,"""
assert old in html, "PATCH 22h: pollution crisis not found"
html = html.replace(old, new, 1)
patches += 8  # 8 sub-patches for presets

# ============ PATCH 23: 更新 loadPreset — 设置 indoorTVOC ============
old = """                indoorCO2: preset.co2,"""
new = """                indoorCO2: preset.co2,
                indoorTVOC: preset.tvoc || 300,"""
assert old in html, "PATCH 23: loadPreset CO2 not found"
html = html.replace(old, new, 1)
patches += 1

# ============ Write result ============
with open(SRC, "w", encoding="utf-8") as f:
    f.write(html)

print(f"✅ REQ-22 build complete: {patches} patches applied")
print(f"   File: {SRC}")
print(f"   Lines: {len(html.splitlines())}")
print(f"   Size:  {len(html.encode('utf-8')) / 1024:.0f} KB")
