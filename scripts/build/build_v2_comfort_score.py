#!/usr/bin/env python3
"""REQ-07: 综合舒适度评分 — 将 PMV/PM2.5/CO₂/湿度/压差整合为 0-100 单一评分"""

HTML_PATH = "web/v2-comfort/v2.0-alpha.html"

with open(HTML_PATH, "r", encoding="utf-8") as f:
    html = f.read()

modified = html

# ──────────────────────────────────────────────
# 1. Title & meta update
# ──────────────────────────────────────────────
modified = modified.replace(
    'v2.3 (预设场景库)',
    'v2.4 (综合舒适度评分)'
)
modified = modified.replace(
    '功能：场景预设库(8场景) + 多粒径颗粒物(PM1.0/2.5/10) + 沉降热力图 + 再悬浮',
    '功能：综合舒适度评分(0-100) + 场景预设库(8场景) + 多粒径颗粒物(PM1.0/2.5/10) + 沉降热力图 + 再悬浮'
)
modified = modified.replace(
    '>室内空气动力学沙盘 v2.3 · 预设场景库</title>',
    '>室内空气动力学沙盘 v2.4 · 综合舒适度评分</title>'
)
modified = modified.replace(
    '<h1 class="text-lg font-bold text-white tracking-tight">\n                室内空气动力学沙盘 v2.3 · 场景预设库\n            </h1>',
    '<h1 class="text-lg font-bold text-white tracking-tight">\n                室内空气动力学沙盘 v2.4 · 综合舒适度评分\n            </h1>'
)
modified = modified.replace(
    '<p class="text-xs text-slate-400 mt-1">场景预设库 · 多粒径颗粒物 · 沉降热力图</p>',
    '<p class="text-xs text-slate-400 mt-1">综合舒适度评分 · 场景预设 · 多粒径颗粒物 · 沉降热力图</p>'
)

# ──────────────────────────────────────────────
# 2. 在 HUD 开头插入综合舒适度评分仪表盘
# ──────────────────────────────────────────────
old_hud_start = '''    <main class="flex-1 relative bg-slate-950 flex flex-col items-center justify-center p-4">
        <div class="absolute top-6 left-6 right-6 grid grid-cols-6 gap-3 z-10 pointer-events-none">
            <div class="bg-slate-900/85 backdrop-blur border border-slate-800 rounded-xl p-2.5 shadow-xl flex items-center justify-between">
                <div>
                    <div class="text-[10px] text-slate-400 font-medium">室内湿度</div>'''

# 综合舒适度评分仪表盘 HTML — 放在整个 grid 之前，独立一行
comfort_gauge_html = '''    <main class="flex-1 relative bg-slate-950 flex flex-col items-center justify-center p-4">
        <!-- REQ-07: 综合舒适度评分仪表盘 -->
        <div id="comfortGauge" class="absolute top-6 left-1/2 -translate-x-1/2 z-20 pointer-events-none transition-opacity duration-500">
            <div class="bg-slate-900/95 backdrop-blur border border-slate-700 rounded-2xl px-6 py-3 shadow-2xl flex items-center gap-5">
                <!-- 评分圆环 -->
                <div class="relative w-16 h-16 flex-shrink-0">
                    <svg viewBox="0 0 80 80" class="w-16 h-16 -rotate-90">
                        <circle cx="40" cy="40" r="34" fill="none" stroke="#1e293b" stroke-width="6"/>
                        <circle id="comfortRing" cx="40" cy="40" r="34" fill="none" stroke="#fbbf24" stroke-width="6" stroke-linecap="round"
                            stroke-dasharray="0 214" />
                    </svg>
                    <div id="comfortScoreText" class="absolute inset-0 flex items-center justify-center text-xl font-extrabold font-mono text-amber-400">--</div>
                </div>
                <!-- 等级文字 -->
                <div class="flex flex-col">
                    <div id="comfortGrade" class="text-sm font-bold tracking-wide text-amber-400">评估中...</div>
                    <div id="comfortSubtext" class="text-[10px] text-slate-500 mt-0.5 max-w-[140px] leading-tight">综合 PMV · PM2.5 · CO₂ · 湿度</div>
                </div>
                <!-- 分维度小条 -->
                <div class="flex flex-col gap-1 ml-2">
                    <div class="flex items-center gap-1.5">
                        <span class="text-[9px] text-slate-500 w-9">热舒适</span>
                        <div class="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden"><div id="barThermal" class="h-full rounded-full bg-amber-400" style="width:50%"></div></div>
                    </div>
                    <div class="flex items-center gap-1.5">
                        <span class="text-[9px] text-slate-500 w-9">颗粒物</span>
                        <div class="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden"><div id="barParticles" class="h-full rounded-full bg-emerald-400" style="width:50%"></div></div>
                    </div>
                    <div class="flex items-center gap-1.5">
                        <span class="text-[9px] text-slate-500 w-9">CO₂</span>
                        <div class="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden"><div id="barCO2" class="h-full rounded-full bg-sky-400" style="width:50%"></div></div>
                    </div>
                    <div class="flex items-center gap-1.5">
                        <span class="text-[9px] text-slate-500 w-9">湿度</span>
                        <div class="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden"><div id="barHumidity" class="h-full rounded-full bg-blue-400" style="width:50%"></div></div>
                    </div>
                </div>
            </div>
        </div>

        <div class="absolute top-6 left-6 right-6 grid grid-cols-6 gap-3 z-10 pointer-events-none">
            <div class="bg-slate-900/85 backdrop-blur border border-slate-800 rounded-xl p-2.5 shadow-xl flex items-center justify-between">
                <div>
                    <div class="text-[10px] text-slate-400 font-medium">室内湿度</div>'''

modified = modified.replace(old_hud_start, comfort_gauge_html, 1)

# ──────────────────────────────────────────────
# 3. 在建议面板顶部插入综合评分摘要
# ──────────────────────────────────────────────
old_sugg_header = '''        <div id="suggestionPanel" class="absolute bottom-16 right-6 w-72 bg-slate-900/90 backdrop-blur border border-slate-700 rounded-xl p-3 shadow-2xl z-20 space-y-2">
            <div class="flex items-center justify-between border-b border-slate-800 pb-1.5">
                <h3 class="text-xs font-bold text-amber-400">💡 智能环境建议</h3>
                <span id="suggCount" class="text-[10px] text-slate-500 bg-slate-800 px-1.5 py-0.5 rounded">0条</span>
            </div>'''

new_sugg_header = '''        <div id="suggestionPanel" class="absolute bottom-16 right-6 w-72 bg-slate-900/90 backdrop-blur border border-slate-700 rounded-xl p-3 shadow-2xl z-20 space-y-2">
            <!-- REQ-07: 建议面板顶部分数摘要 -->
            <div id="suggScoreBar" class="flex items-center gap-3 pb-2 border-b border-slate-800">
                <div id="suggScoreCircle" class="w-10 h-10 rounded-full flex items-center justify-center text-sm font-extrabold font-mono bg-slate-800 text-slate-500">--</div>
                <div class="flex-1">
                    <div id="suggScoreLabel" class="text-xs font-bold text-slate-400">综合评分</div>
                    <div id="suggScoreGrade" class="text-[10px] text-slate-500">评估中...</div>
                </div>
            </div>
            <div class="flex items-center justify-between border-b border-slate-800 pb-1.5">
                <h3 class="text-xs font-bold text-amber-400">💡 智能环境建议</h3>
                <span id="suggCount" class="text-[10px] text-slate-500 bg-slate-800 px-1.5 py-0.5 rounded">0条</span>
            </div>'''

modified = modified.replace(old_sugg_header, new_sugg_header, 1)

# ──────────────────────────────────────────────
# 4. 在 evaluateSuggestions 函数之前插入 calculateComfortScore
# ──────────────────────────────────────────────
old_evaluate_start = '''        function evaluateSuggestions(totalIn, totalOut, Volume) {'''

new_comfort_score_fn = '''        // ==================== REQ-07: 综合舒适度评分 ====================
        // 分级定义
        const COMFORT_GRADES = [
            { min: 90, label: '极佳', emoji: '🌟', color: '#10b981', textColor: '#6ee7b7', bg: 'bg-emerald-500/20 border-emerald-400/30' },
            { min: 75, label: '良好', emoji: '👍', color: '#22c55e', textColor: '#86efac', bg: 'bg-green-500/20 border-green-400/30' },
            { min: 60, label: '一般', emoji: '😐', color: '#fbbf24', textColor: '#fde68a', bg: 'bg-amber-500/20 border-amber-400/30' },
            { min: 40, label: '较差', emoji: '😟', color: '#f97316', textColor: '#fdba74', bg: 'bg-orange-500/20 border-orange-400/30' },
            { min: 0,  label: '恶劣', emoji: '😰', color: '#ef4444', textColor: '#fca5a5', bg: 'bg-red-500/20 border-red-400/30' },
        ];

        function calculateComfortScore() {
            // ── 子项评分（0-100）──
            // 1. PMV 评分：PMV=0 → 100, PMV=±3 → 0
            let pmvScore = Math.max(0, 100 - Math.abs(PMV) * 33.33);
            
            // 2. PM2.5 评分：0 → 100, 150 → 0 (WHO 标准)
            let pm25Score = Math.max(0, 100 - (indoorPM2_5 / 150) * 100);
            
            // 3. CO₂ 评分：400 → 100, 2000 → 0
            let co2Score = Math.max(0, 100 - ((indoorCO2 - 400) / (2000 - 400)) * 100);
            co2Score = Math.min(100, co2Score);
            
            // 4. 湿度评分：40-60% → 100, <20% or >90% → 0 (高斯型)
            let humDist = Math.abs(indoorHumidity - 50) / 40; // 0 at 50%, 1 at 10% or 90%
            let humScore = Math.max(0, 100 * (1 - humDist * humDist)); // 平方衰减
            
            // ── 加权综合（0-100）──
            let rawScore = pmvScore * 0.40 + pm25Score * 0.25 + co2Score * 0.20 + humScore * 0.15;
            
            // ── 正压加成（0-5 分）──
            if (indoorPressure > 0 && indoorPressure <= 10) {
                rawScore = Math.min(100, rawScore + indoorPressure * 0.5);
            } else if (indoorPressure > 10) {
                rawScore = Math.min(100, rawScore + 5); // 上限 5 分
            }
            
            let finalScore = Math.round(Math.max(0, Math.min(100, rawScore)));
            
            // ── 确定等级 ──
            let grade = COMFORT_GRADES[COMFORT_GRADES.length - 1];
            for (let i = 0; i < COMFORT_GRADES.length; i++) {
                if (finalScore >= COMFORT_GRADES[i].min) {
                    grade = COMFORT_GRADES[i];
                    break;
                }
            }
            
            return { score: finalScore, grade: grade, subs: { pmv: pmvScore, pm25: pm25Score, co2: co2Score, humidity: humScore } };
        }

        function renderComfortScore(cs) {
            // ── 顶部仪表盘 ──
            const gauge = document.getElementById('comfortGauge');
            const ring = document.getElementById('comfortRing');
            const scoreText = document.getElementById('comfortScoreText');
            const gradeEl = document.getElementById('comfortGrade');
            const subtext = document.getElementById('comfortSubtext');
            
            if (!gauge) return;
            
            // 圆环周长 ≈ 2πr = 2 * π * 34 ≈ 213.6
            const circumference = 213.6;
            const dashLen = (cs.score / 100) * circumference;
            ring.setAttribute('stroke-dasharray', `${dashLen} ${circumference}`);
            ring.setAttribute('stroke', cs.grade.color);
            scoreText.textContent = cs.score;
            scoreText.style.color = cs.grade.textColor;
            gradeEl.textContent = `${cs.grade.emoji} ${cs.grade.label}`;
            gradeEl.style.color = cs.grade.textColor;
            subtext.textContent = `综合 PMV · PM2.5 · CO₂ · 湿度`;
            
            // 分维度小条
            document.getElementById('barThermal').style.width = cs.subs.pmv.toFixed(0) + '%';
            document.getElementById('barParticles').style.width = cs.subs.pm25.toFixed(0) + '%';
            document.getElementById('barCO2').style.width = cs.subs.co2.toFixed(0) + '%';
            document.getElementById('barHumidity').style.width = cs.subs.humidity.toFixed(0) + '%';
            
            // ── 建议面板顶部分数 ──
            const circle = document.getElementById('suggScoreCircle');
            const label = document.getElementById('suggScoreLabel');
            const gradeLabel = document.getElementById('suggScoreGrade');
            if (circle) {
                circle.textContent = cs.score;
                circle.style.background = cs.grade.bg.split(' ')[0].replace('500/20', '800');
                circle.style.color = cs.grade.textColor;
                circle.style.border = `2px solid ${cs.grade.color}40`;
            }
            if (label) label.style.color = cs.grade.textColor;
            if (gradeLabel) {
                gradeLabel.textContent = `${cs.grade.emoji} ${cs.grade.label}级舒适度`;
                gradeLabel.style.color = cs.grade.textColor;
            }
        }

        function evaluateSuggestions(totalIn, totalOut, Volume) {'''

modified = modified.replace(old_evaluate_start, new_comfort_score_fn, 1)

# ──────────────────────────────────────────────
# 5. 在主循环中调用舒适度评分
# ──────────────────────────────────────────────
old_sugg_call = '''                evaluateSuggestions(totalInjectedFlow, totalEjectedFlow, Volume);'''

new_sugg_call = '''                // REQ-07: 综合舒适度评分
                const comfortScore = calculateComfortScore();
                renderComfortScore(comfortScore);
                
                evaluateSuggestions(totalInjectedFlow, totalEjectedFlow, Volume);'''

modified = modified.replace(old_sugg_call, new_sugg_call, 1)

# ──────────────────────────────────────────────
# 6. 录制快照中加入舒适度评分
# ──────────────────────────────────────────────
old_record_snapshot = '''                const snapshot = {
                    time: simHour * 3600 + simMinute * 60,'''

new_record_snapshot = '''                const snapshot = {
                    time: simHour * 3600 + simMinute * 60,
                    comfortScore: comfortScore.score,'''

modified = modified.replace(old_record_snapshot, new_record_snapshot, 1)

# ──────────────────────────────────────────────
# 7. 录制摘要中加入舒适度评分平均
# ──────────────────────────────────────────────
old_record_summary_avg_temp = '''            let avgTemp = 0, avgHumidity = 0, maxCO2 = 0, avgPMV = 0, avgPPD = 0;'''

new_record_summary_avg_temp = '''            let avgTemp = 0, avgHumidity = 0, maxCO2 = 0, avgPMV = 0, avgPPD = 0, avgComfort = 0;'''

modified = modified.replace(old_record_summary_avg_temp, new_record_summary_avg_temp, 1)

old_summary_calc = '''                avgPPD += s.ppd || 0;'''

new_summary_calc = '''                avgPPD += s.ppd || 0;
                avgComfort += s.comfortScore || 0;'''

modified = modified.replace(old_summary_calc, new_summary_calc, 1)

old_summary_div = '''            avgPPD /= samples.length;'''

new_summary_div = '''            avgPPD /= samples.length;
            avgComfort /= samples.length;'''

modified = modified.replace(old_summary_div, new_summary_div, 1)

# ── 在摘要面板插入舒适度评分卡片 ──
old_summary_markup = '''                <div class="bg-slate-800/50 rounded-lg p-2.5">
                    <div class="text-[10px] text-slate-500 mb-1">平均 PMV / PPD</div>
                    <div class="text-base font-bold font-mono">
                        <span class="text-amber-400">${avgPMV.toFixed(2)}</span>
                        <span class="text-slate-500 text-xs mx-1">/</span>
                        <span class="text-rose-400">${avgPPD.toFixed(1)}%</span>
                    </div>
                    <div class="text-[10px] text-slate-600 mt-0.5">${avgPMV > 0.5 ? '↑ 偏热' : avgPMV < -0.5 ? '↓ 偏冷' : '✓ 舒适'}</div>
                </div>'''

new_summary_markup = '''                <div class="bg-slate-800/50 rounded-lg p-2.5">
                    <div class="text-[10px] text-slate-500 mb-1">综合舒适度评分</div>
                    <div class="text-xl font-extrabold font-mono" style="color:${avgComfort >= 75 ? '#6ee7b7' : avgComfort >= 60 ? '#fde68a' : '#fca5a5'}">${avgComfort.toFixed(0)}</div>
                    <div class="text-[10px] text-slate-600 mt-0.5">${avgComfort >= 90 ? '🌟 极佳' : avgComfort >= 75 ? '👍 良好' : avgComfort >= 60 ? '😐 一般' : avgComfort >= 40 ? '😟 较差' : '😰 恶劣'} · 全程平均</div>
                </div>
                <div class="bg-slate-800/50 rounded-lg p-2.5">
                    <div class="text-[10px] text-slate-500 mb-1">平均 PMV / PPD</div>
                    <div class="text-base font-bold font-mono">
                        <span class="text-amber-400">${avgPMV.toFixed(2)}</span>
                        <span class="text-slate-500 text-xs mx-1">/</span>
                        <span class="text-rose-400">${avgPPD.toFixed(1)}%</span>
                    </div>
                    <div class="text-[10px] text-slate-600 mt-0.5">${avgPMV > 0.5 ? '↑ 偏热' : avgPMV < -0.5 ? '↓ 偏冷' : '✓ 舒适'}</div>
                </div>'''

modified = modified.replace(old_summary_markup, new_summary_markup, 1)

# ──────────────────────────────────────────────
# 8. 录制数据表格中加入舒适度列
# ──────────────────────────────────────────────
old_table_header = '''                        <thead>
                            <tr class="text-[10px] text-slate-400 border-b border-slate-700">
                                <th class="px-1.5 py-1 text-left">时间</th>
                                <th class="px-1.5 py-1">室内温度</th>
                                <th class="px-1.5 py-1">湿度</th>
                                <th class="px-1.5 py-1">CO₂</th>
                                <th class="px-1.5 py-1">PMV</th>
                                <th class="px-1.5 py-1">PPD</th>
                                <th class="px-1.5 py-1">PM2.5</th>
                                <th class="px-1.5 py-1">PM1.0</th>
                                <th class="px-1.5 py-1">PM10</th>
                                <th class="px-1.5 py-1">压差</th>
                                <th class="px-1.5 py-1">ACH</th>
                            </tr>
                        </thead>'''

new_table_header = '''                        <thead>
                            <tr class="text-[10px] text-slate-400 border-b border-slate-700">
                                <th class="px-1.5 py-1 text-left">时间</th>
                                <th class="px-1.5 py-1">舒适度</th>
                                <th class="px-1.5 py-1">室内温度</th>
                                <th class="px-1.5 py-1">湿度</th>
                                <th class="px-1.5 py-1">CO₂</th>
                                <th class="px-1.5 py-1">PMV</th>
                                <th class="px-1.5 py-1">PPD</th>
                                <th class="px-1.5 py-1">PM2.5</th>
                                <th class="px-1.5 py-1">PM1.0</th>
                                <th class="px-1.5 py-1">PM10</th>
                                <th class="px-1.5 py-1">压差</th>
                                <th class="px-1.5 py-1">ACH</th>
                            </tr>
                        </thead>'''

modified = modified.replace(old_table_header, new_table_header, 1)

# ── 在表格行中插入舒适度单元格 ──
old_table_row_start = '''                                <td class="px-1.5 py-0.5 font-mono text-slate-500 text-[10px]">${fmtTime(s.time)}</td>
                                <td class="px-1.5 py-0.5 text-emerald-400">${s.indoorTemp.toFixed(1)}°C</td>'''

new_table_row_start = '''                                <td class="px-1.5 py-0.5 font-mono text-slate-500 text-[10px]">${fmtTime(s.time)}</td>
                                <td class="px-1.5 py-0.5 font-bold" style="color:${(s.comfortScore||0) >= 75 ? '#6ee7b7' : (s.comfortScore||0) >= 60 ? '#fde68a' : '#fca5a5'}">${s.comfortScore||'--'}</td>
                                <td class="px-1.5 py-0.5 text-emerald-400">${s.indoorTemp.toFixed(1)}°C</td>'''

modified = modified.replace(old_table_row_start, new_table_row_start, 1)

# ──────────────────────────────────────────────
# 9. CSV 导出加入舒适度列
# ──────────────────────────────────────────────
old_csv_header = '''            let csv = '\\uFEFF时间,室内温度(°C),湿度(%),CO₂(ppm),PMV,PPD(%),PM2.5(µg/m³),PM1.0(µg/m³),PM10(µg/m³),压差(Pa),换气次数(ACH)\\n';'''

new_csv_header = '''            let csv = '\\uFEFF时间,舒适度评分,室内温度(°C),湿度(%),CO₂(ppm),PMV,PPD(%),PM2.5(µg/m³),PM1.0(µg/m³),PM10(µg/m³),压差(Pa),换气次数(ACH)\\n';'''

modified = modified.replace(old_csv_header, new_csv_header, 1)

old_csv_row = '''                csv += `${fmtTime(s.time)},${s.indoorTemp.toFixed(1)},${s.indoorHumidity.toFixed(0)}`;'''

new_csv_row = '''                csv += `${fmtTime(s.time)},${s.comfortScore||0},${s.indoorTemp.toFixed(1)},${s.indoorHumidity.toFixed(0)}`;'''

modified = modified.replace(old_csv_row, new_csv_row, 1)

# ──────────────────────────────────────────────
# Write result
# ──────────────────────────────────────────────
with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(modified)

print("✅ REQ-07 综合舒适度评分 — 构建完成")
print(f"   HTML: {HTML_PATH}")
print(f"   新增: calculateComfortScore / renderComfortScore 函数")
print(f"   新增: comfortGauge 仪表盘 + suggestion 面板分数摘要")
print(f"   更新: 录制快照/摘要/表格/CSV 均纳入舒适度字段")
