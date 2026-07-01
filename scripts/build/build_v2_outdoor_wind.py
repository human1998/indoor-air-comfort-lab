#!/usr/bin/env python3
"""
v2.7 构建脚本：室外环境可视化 + 风压模型
- 室外风速/风向（手动 + 武汉季节预设 + API 预留）
- 室外 PM 颗粒物随风流动可视化
- 风向箭头 + 风向罗盘
- 风压影响门窗通风量
- 全量集成（保存/录制/预设/建议）
"""

import re, sys, os

SRC = "web/latest/v2.0-alpha.html"
DST = "web/latest/v2.0-alpha.html"

def load():
    with open(SRC, "r", encoding="utf-8") as f:
        return f.read()

def apply(html, old, new, label):
    """精确单次替换，失败时报错退出"""
    count = html.count(old)
    if count == 0:
        print(f"  ❌ [{label}] 未找到目标字符串 (已搜索 0 次)")
        # 打印前后50字符帮助调试
        snippet = old[:80].replace("\n","\\n")
        print(f"     搜索内容(前80字符): {snippet}")
        sys.exit(1)
    if count > 1:
        print(f"  ⚠️  [{label}] 找到 {count} 处匹配，将全部替换")
    html = html.replace(old, new)
    print(f"  ✅ [{label}] 完成 (替换 {count} 处)")
    return html

def main():
    print("=" * 60)
    print("🏗  构建 v2.7：室外环境可视化 + 风压模型")
    print("=" * 60)

    html = load()
    orig_lines = html.count('\n')
    print(f"📄 源文件: {SRC} ({orig_lines} 行, {len(html)} 字符)")

    # ═══════════════════════════════════════════════════
    # Patch 1: 更新武汉气候表 - 添加风向风速
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """        const wuhanClimateTable = [
            { month: "Jan", temp: 4, pm25: 70, humidity: 75 },
            { month: "Feb", temp: 7, pm25: 60, humidity: 75 },
            { month: "Mar", temp: 12, pm25: 50, humidity: 75 },
            { month: "Apr", temp: 18, pm25: 40, humidity: 75 },
            { month: "May", temp: 24, pm25: 30, humidity: 75 },
            { month: "Jun", temp: 27, pm25: 35, humidity: 80 },
            { month: "Jul", temp: 30, pm25: 25, humidity: 80 },
            { month: "Aug", temp: 29, pm25: 25, humidity: 78 },
            { month: "Sep", temp: 25, pm25: 35, humidity: 75 },
            { month: "Oct", temp: 19, pm25: 45, humidity: 75 },
            { month: "Nov", temp: 13, pm25: 55, humidity: 75 },
            { month: "Dec", temp: 6, pm25: 65, humidity: 75 }
        ];""",
        """        // 武汉月度气候数据 (含风向/风速)
        // windDir: 0=N北 90=E东 180=S南 270=W西 (气象学约定: 来向)
        // windSpeed: m/s, 武汉年均约 2.5m/s, 受季风影响冬北夏南
        const wuhanClimateTable = [
            { month: "Jan", temp: 4,  pm25: 70, humidity: 75, windDir: 0,   windSpeed: 2.8 },
            { month: "Feb", temp: 7,  pm25: 60, humidity: 75, windDir: 20,  windSpeed: 3.0 },
            { month: "Mar", temp: 12, pm25: 50, humidity: 75, windDir: 45,  windSpeed: 2.8 },
            { month: "Apr", temp: 18, pm25: 40, humidity: 75, windDir: 135, windSpeed: 2.5 },
            { month: "May", temp: 24, pm25: 30, humidity: 75, windDir: 160, windSpeed: 2.2 },
            { month: "Jun", temp: 27, pm25: 35, humidity: 80, windDir: 180, windSpeed: 2.5 },
            { month: "Jul", temp: 30, pm25: 25, humidity: 80, windDir: 190, windSpeed: 2.5 },
            { month: "Aug", temp: 29, pm25: 25, humidity: 78, windDir: 180, windSpeed: 2.2 },
            { month: "Sep", temp: 25, pm25: 35, humidity: 75, windDir: 120, windSpeed: 2.0 },
            { month: "Oct", temp: 19, pm25: 45, humidity: 75, windDir: 45,  windSpeed: 2.3 },
            { month: "Nov", temp: 13, pm25: 55, humidity: 75, windDir: 350, windSpeed: 2.5 },
            { month: "Dec", temp: 6,  pm25: 65, humidity: 75, windDir: 10,  windSpeed: 2.8 }
        ];

        // 风向 8 方位名称表
        const WIND_DIR_NAMES = ['北','东北','东','东南','南','西南','西','西北'];
        function windDirToName(deg) {
            let idx = Math.round(((deg % 360 + 360) % 360) / 45) % 8;
            return WIND_DIR_NAMES[idx];
        }

        // ── 室外风速/风向 (v2.7) ──
        // 管理级: windManualOverride=false → 跟随季节自动; true → 手动控制
        let outdoorWindSpeed = 2.5;       // m/s
        let outdoorWindDirection = 180;   // ° 气象学方向 (来向)
        let windManualOverride = false;   // 手动/季节自动切换

        // API 数据预留 (v2.7)
        // ── 供未来接入 OpenWeatherMap / 和风天气等在线 API ──
        // applyOutdoorWeatherData(apiJson) 已定义在下方
        const OUTDOOR_API_SCHEMA = {
            // 支持的 API 格式示例:
            // OpenWeatherMap: { wind: {speed, deg}, main: {temp, humidity}, ... }
            // 和风天气:       { now: {windDir, windSpeed, temp, humidity, ...} }
            // 标准化输入:     { temp, humidity, pm25, pm10, windSpeed, windDir }
            description: '室外天气 API 数据接口预留',
            usage: 'applyOutdoorWeatherData(jsonObj) → 覆盖当前室外数据',
            supported: ['OpenWeatherMap', 'QWeather(和风)', '自定义JSON']
        };""",
        "P1-气候表+风向常量"
    )

    # ═══════════════════════════════════════════════════
    # Patch 2: 更新 getOutdoorData() - 加入风数据
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """        function getOutdoorData() {
            let m = wuhanClimateTable[currentMonthIdx];
            return {
                temp: getDiurnalTemp(m.temp),
                pm25: m.pm25,
                humidity: getDiurnalHumidity(m.humidity)
            };
        }""",
        """        function getOutdoorData() {
            let m = wuhanClimateTable[currentMonthIdx];
            // 室外多粒径 (v2.7 含风速风向)
            let wd = windManualOverride ? outdoorWindDirection : (m.windDir || 180);
            let ws = windManualOverride ? outdoorWindSpeed : (m.windSpeed || 2.5);
            return {
                temp: getDiurnalTemp(m.temp),
                pm25: m.pm25,
                humidity: getDiurnalHumidity(m.humidity),
                windDir: wd,
                windSpeed: ws,
                // 多粒径推算
                pm1_0: Math.round(m.pm25 * 0.6),
                pm10:  Math.round(m.pm25 * 1.8)
            };
        }

        // ── API 预留: 在线天气数据注入接口 ──
        // 调用后将 windManualOverride 设为 true 并覆盖室外数据
        function applyOutdoorWeatherData(data) {
            // data 支持多种格式，自动识别
            if (data.wind && typeof data.wind.speed === 'number') {
                // OpenWeatherMap 格式
                outdoorWindSpeed = data.wind.speed;
                outdoorWindDirection = data.wind.deg || 0;
                if (data.main) {
                    // 可扩展: 覆盖温度/湿度等
                }
            } else if (data.now) {
                // 和风天气格式
                outdoorWindSpeed = parseFloat(data.now.windSpeed) || outdoorWindSpeed;
                outdoorWindDirection = parseFloat(data.now.windDir) || outdoorWindDirection;
            } else {
                // 标准化格式
                if (typeof data.windSpeed === 'number') outdoorWindSpeed = data.windSpeed;
                if (typeof data.windDir === 'number') outdoorWindDirection = data.windDir;
            }
            windManualOverride = true;
            updateWindUI();
            syncEnvironmentMetrics();
            console.log('[API] 室外天气数据已注入: 风速=' + outdoorWindSpeed.toFixed(1) + 'm/s, 风向=' + windDirToName(outdoorWindDirection));
        }""",
        "P2-getOutdoorData+API预留"
    )

    # ═══════════════════════════════════════════════════
    # Patch 3: stepSimulation() - 添加风压影响门窗通风 + 室外粒子
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """            let netMechFlowM3s = (mechanicalInflow - mechanicalOutflow) / 3600;
            const Cd = 0.61; const rho = 1.2;

            if (totalVentilationArea > 0) {
                let sign = netMechFlowM3s >= 0 ? 1 : -1;
                let v = Math.abs(netMechFlowM3s) / (Cd * totalVentilationArea);
                let targetP = sign * 0.5 * rho * (v * v);
                indoorPressure += (targetP - indoorPressure) * 0.12;
            } else {
                let targetP = (mechanicalInflow - mechanicalOutflow) * 0.45;
                targetP = Math.max(-130, Math.min(130, targetP));
                indoorPressure += (targetP - indoorPressure) * 0.06;
            }""",
        """            let netMechFlowM3s = (mechanicalInflow - mechanicalOutflow) / 3600;
            const Cd = 0.61; const rho = 1.2;

            // ── v2.7: 室外风压附加项 ──
            // 风压 Pw = 0.5 * ρ * v² (Bernoulli)
            // 建筑迎风面正压系数 ~0.8, 背风面负压系数 ~-0.5
            // 简化: 按风向与门窗朝向计算净风压贡献
            let windPressureEffect = 0;
            if (outdoorWindSpeed > 0.5) {
                let windP = 0.5 * rho * outdoorWindSpeed * outdoorWindSpeed;
                // 门窗综合朝向系数: 基于风向角度
                let facingSum = 0;
                components.forEach(c => {
                    if ((c.type === 'window' || c.type === 'door') && c.openAngle > 5) {
                        // 组件朝向角度 (side→法向角度)
                        let compNormal = 0;
                        if (c.side === 'top') compNormal = 90;
                        else if (c.side === 'bottom') compNormal = 270;
                        else if (c.side === 'left') compNormal = 0;
                        else if (c.side === 'right') compNormal = 180;
                        // 计算风与组件法向夹角
                        let angleDiff = Math.abs(((outdoorWindDirection - compNormal) % 360 + 540) % 360 - 180);
                        // 迎风系数: cos(angleDiff), 0°=迎风→1.0, 90°=侧风→0, 180°=背风→-0.6
                        let cosA = Math.cos(angleDiff * Math.PI / 180);
                        let facingCoeff = cosA > 0 ? cosA * 0.8 : cosA * 0.5;
                        // 按开口面积加权
                        facingSum += facingCoeff * (c.computedArea || 0);
                    }
                });
                // 净风压 = 风压 × 迎风系数 × 开口面积因子
                windPressureEffect = windP * facingSum * 0.15;
            }

            if (totalVentilationArea > 0) {
                let sign = netMechFlowM3s >= 0 ? 1 : -1;
                let v = Math.abs(netMechFlowM3s) / (Cd * totalVentilationArea);
                let targetP = sign * 0.5 * rho * (v * v) + windPressureEffect;
                indoorPressure += (targetP - indoorPressure) * 0.12;
            } else {
                let targetP = (mechanicalInflow - mechanicalOutflow) * 0.45 + windPressureEffect;
                targetP = Math.max(-130, Math.min(130, targetP));
                indoorPressure += (targetP - indoorPressure) * 0.06;
            }""",
        "P3-风压物理"
    )

    # ═══════════════════════════════════════════════════
    # Patch 4a: 修改粒子墙壁弹跳逻辑 - 室外粒子特殊处理
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """                p.x += p.vx; p.y += p.vy; p.life -= 0.5;
                if (p.life < 70 && p.type === 'fresh') p.type = 'ambient';

                let b = 6; let outFlag = false;
                if (p.x < roomX + b || p.x > roomX + roomW - b || p.y < roomY + b || p.y > roomY + roomH - b) {
                    let esc = false;
                    components.forEach(c => { if (c.type === 'window' || c.type === 'door') { if (Math.hypot(c.x - p.x, c.y - p.y) < (c.width * 0.45)) esc = true; } });
                    if (!esc) {
                        if (p.x < roomX + b) { p.x = roomX + b; p.vx *= -0.4; }
                        if (p.x > roomX + roomW - b) { p.x = roomX + roomW - b; p.vx *= -0.4; }
                        if (p.y < roomY + b) { p.y = roomY + b; p.vy *= -0.4; }
                        if (p.y > roomY + roomH - b) { p.y = roomY + roomH - b; p.vy *= -0.4; }
                    } else { outFlag = true; }
                }
                if (p.life <= 0 || outFlag) particles.splice(index, 1);""",
        """                p.x += p.vx; p.y += p.vy; p.life -= 0.5;
                if (p.life < 70 && p.type === 'fresh') p.type = 'ambient';

                // ── v2.7: 室外粒子跳过墙壁碰撞 ──
                if (p.isOutdoor) {
                    // 室外粒子: 跑出可视区域则移除
                    let omargin = 60;
                    if (p.x < roomX - omargin || p.x > roomX + roomW + omargin ||
                        p.y < roomY - omargin || p.y > roomY + roomH + omargin) {
                        outFlag = true;
                    }
                } else {
                    let b = 6; let outFlag = false;
                    if (p.x < roomX + b || p.x > roomX + roomW - b || p.y < roomY + b || p.y > roomY + roomH - b) {
                        let esc = false;
                        components.forEach(c => { if (c.type === 'window' || c.type === 'door') { if (Math.hypot(c.x - p.x, c.y - p.y) < (c.width * 0.45)) esc = true; } });
                        if (!esc) {
                            if (p.x < roomX + b) { p.x = roomX + b; p.vx *= -0.4; }
                            if (p.x > roomX + roomW - b) { p.x = roomX + roomW - b; p.vx *= -0.4; }
                            if (p.y < roomY + b) { p.y = roomY + b; p.vy *= -0.4; }
                            if (p.y > roomY + roomH - b) { p.y = roomY + roomH - b; p.vy *= -0.4; }
                        } else { outFlag = true; }
                    }
                }
                if (p.life <= 0 || outFlag) particles.splice(index, 1);""",
        "P4a-室外粒子墙壁"
    )

    # ═══════════════════════════════════════════════════
    # Patch 4b: 在 updateParticles forEach 之前添加室外粒子生成
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """            particles.forEach((p, index) => {
                p.vx *= 0.98; p.vy *= 0.98;""",
        """            // ── v2.7: 生成室外 PM 粒子 ──
            const outWind = getOutdoorData();
            let outdoorPartCount = particles.filter(p => p.isOutdoor).length;
            let maxOutdoor = 120;
            if (outdoorPartCount < maxOutdoor && Math.random() < 0.30) {
                let opm = outWind.pm25;
                let spawnCount = Math.max(1, Math.floor(opm / 20));
                for (let si = 0; si < spawnCount; si++) {
                    let side = Math.floor(Math.random() * 4);
                    let px, py;
                    let margin = 35;
                    if (side === 0) { px = roomX + Math.random() * roomW; py = roomY - margin - Math.random() * 40; }
                    else if (side === 1) { px = roomX + Math.random() * roomW; py = roomY + roomH + margin + Math.random() * 40; }
                    else if (side === 2) { px = roomX - margin - Math.random() * 40; py = roomY + Math.random() * roomH; }
                    else { px = roomX + roomW + margin + Math.random() * 40; py = roomY + Math.random() * roomH; }
                    let windRad = (outWind.windDir * Math.PI) / 180;
                    let vx0 = -Math.sin(windRad) * outWind.windSpeed * 0.3;
                    let vy0 = Math.cos(windRad) * outWind.windSpeed * 0.3;
                    particles.push({
                        x: px, y: py,
                        vx: vx0 + (Math.random() - 0.5) * 0.6,
                        vy: vy0 + (Math.random() - 0.5) * 0.6,
                        life: 100 + Math.random() * 150,
                        type: 'outdoor',
                        isOutdoor: true
                    });
                }
            }

            particles.forEach((p, index) => {
                // ── v2.7: 室外粒子风受力 ──
                if (p.isOutdoor) {
                    const od = getOutdoorData();
                    let windRad = (od.windDir * Math.PI) / 180;
                    let windVx = -Math.sin(windRad) * od.windSpeed * 0.22;
                    let windVy = Math.cos(windRad) * od.windSpeed * 0.22;
                    p.vx += windVx * 0.15;
                    p.vy += windVy * 0.15;
                }
                p.vx *= 0.98; p.vy *= 0.98;""",
        "P4b-室外粒子生成+风力"
    )

    # ═══════════════════════════════════════════════════
    # Patch 5: syncEnvironmentMetrics() - 风数据显示
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """            document.getElementById('outHumidDisplay').innerText = o.humidity.toFixed(1) + "%";
            const vol = roomArea * roomHeight;""",
        """            document.getElementById('outHumidDisplay').innerText = o.humidity.toFixed(1) + "%";
            // v2.7: 室外风显示
            let windEl = document.getElementById('outWindDisplay');
            if (windEl) windEl.innerText = o.windSpeed.toFixed(1) + "m/s " + windDirToName(o.windDir);
            const vol = roomArea * roomHeight;""",
        "P5-syncWind"
    )

    # ═══════════════════════════════════════════════════
    # Patch 6: 侧边栏 Section 1 - 添加风速风向控件 HTML
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """                <div class="grid grid-cols-3 gap-2 bg-slate-950 p-2 rounded border border-slate-800 text-center text-[11px]">
                    <div>
                        <div class="text-slate-500">环境温度</div>
                        <div id="outTempDisplay" class="font-mono font-bold text-amber-400">--</div>
                    </div>
                    <div>
                        <div class="text-slate-500">外部 PM2.5</div>
                        <div id="outPMDisplay" class="font-mono font-bold text-emerald-400">--</div>
                        <div id="outMultiPM" class="text-[9px] text-slate-500 font-mono leading-tight">--</div>
                    </div>
                    <div>
                        <div class="text-slate-500">大气湿度</div>
                        <div id="outHumidDisplay" class="font-mono font-bold text-blue-400">--</div>
                    </div>
                </div>""",
        """                <div class="grid grid-cols-3 gap-2 bg-slate-950 p-2 rounded border border-slate-800 text-center text-[11px]">
                    <div>
                        <div class="text-slate-500">环境温度</div>
                        <div id="outTempDisplay" class="font-mono font-bold text-amber-400">--</div>
                    </div>
                    <div>
                        <div class="text-slate-500">外部 PM2.5</div>
                        <div id="outPMDisplay" class="font-mono font-bold text-emerald-400">--</div>
                        <div id="outMultiPM" class="text-[9px] text-slate-500 font-mono leading-tight">--</div>
                    </div>
                    <div>
                        <div class="text-slate-500">大气湿度</div>
                        <div id="outHumidDisplay" class="font-mono font-bold text-blue-400">--</div>
                    </div>
                </div>

                <!-- v2.7: 室外风环境 -->
                <div class="bg-slate-950 p-2 rounded border border-slate-800 space-y-2 mt-2">
                    <div class="flex items-center justify-between">
                        <span class="text-[10px] font-semibold text-slate-400 uppercase tracking-wider">🌬 1.2 室外风环境</span>
                        <span id="windSourceLabel" class="text-[9px] px-1.5 py-0.5 rounded bg-sky-500/10 text-sky-400 border border-sky-500/20">季节自动</span>
                    </div>
                    <div class="grid grid-cols-2 gap-2 text-center text-[11px]">
                        <div>
                            <div class="text-slate-500">风速</div>
                            <div id="outWindDisplay" class="font-mono font-bold text-sky-400">--</div>
                        </div>
                        <div>
                            <div class="text-slate-500">风向 (来向)</div>
                            <div id="outWindDirDisplay" class="font-mono font-bold text-teal-400">--</div>
                        </div>
                    </div>
                    <!-- 风速滑块 -->
                    <div class="flex items-center gap-1.5">
                        <span class="text-[10px] text-slate-500 w-6">v</span>
                        <input id="windSpeedSlider" type="range" min="0" max="15" value="2.5" step="0.1" oninput="onWindSpeedChange(this.value)" class="w-full accent-sky-500 cursor-pointer">
                        <span id="windSpeedVal" class="text-[10px] text-sky-400 font-mono w-10 text-right">2.5</span>
                    </div>
                    <!-- 风向滑块 -->
                    <div class="flex items-center gap-1.5">
                        <span class="text-[10px] text-slate-500 w-6">→</span>
                        <input id="windDirSlider" type="range" min="0" max="359" value="180" step="1" oninput="onWindDirChange(this.value)" class="w-full accent-teal-500 cursor-pointer">
                        <span id="windDirVal" class="text-[10px] text-teal-400 font-mono w-10 text-right">南</span>
                    </div>
                    <!-- 风向快捷按钮 -->
                    <div class="grid grid-cols-4 gap-1">
                        <button onclick="setWindDir(0)" class="py-0.5 text-[9px] rounded border border-slate-700 bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white transition cursor-pointer">N北</button>
                        <button onclick="setWindDir(90)" class="py-0.5 text-[9px] rounded border border-slate-700 bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white transition cursor-pointer">E东</button>
                        <button onclick="setWindDir(180)" class="py-0.5 text-[9px] rounded border border-slate-700 bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white transition cursor-pointer">S南</button>
                        <button onclick="setWindDir(270)" class="py-0.5 text-[9px] rounded border border-slate-700 bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white transition cursor-pointer">W西</button>
                    </div>
                    <!-- 手动/自动切换 -->
                    <button id="windToggleBtn" onclick="toggleWindManual()" class="w-full py-1 text-[10px] rounded border text-center transition cursor-pointer bg-slate-800 text-slate-400 border-slate-700 hover:bg-slate-700">
                        🔄 切换为手动设置
                    </button>
                </div>""",
        "P6-侧边栏风控件"
    )

    # ═══════════════════════════════════════════════════
    # Patch 7: JS 风控制函数 (在 updateSpeedButtons 之后)
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """        // ==================== 环境同步 ====================""",
        """        // ==================== v2.7: 室外风控制 ====================
        function updateWindUI() {
            let ws = outdoorWindSpeed;
            let wd = outdoorWindDirection;
            document.getElementById('windSpeedSlider').value = ws;
            document.getElementById('windSpeedVal').innerText = ws.toFixed(1);
            document.getElementById('windDirSlider').value = wd;
            document.getElementById('windDirVal').innerText = windDirToName(wd);
            // 更新预设按钮高亮
            document.querySelectorAll('.wind-dir-btn').forEach(b => {
                let target = parseInt(b.dataset.dir);
                b.className = (target === Math.round(wd / 90) * 90 % 360)
                    ? 'py-0.5 text-[9px] rounded border border-teal-800 bg-teal-900/50 text-teal-400 font-bold transition cursor-pointer'
                    : 'py-0.5 text-[9px] rounded border border-slate-700 bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white transition cursor-pointer';
            });
            // 更新来源标签
            let label = document.getElementById('windSourceLabel');
            let btn = document.getElementById('windToggleBtn');
            if (windManualOverride) {
                if (label) { label.innerText = '手动设置'; label.className = 'text-[9px] px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20'; }
                if (btn) btn.innerText = '🔄 切换为季节自动';
            } else {
                if (label) { label.innerText = '季节自动'; label.className = 'text-[9px] px-1.5 py-0.5 rounded bg-sky-500/10 text-sky-400 border border-sky-500/20'; }
                if (btn) btn.innerText = '🔄 切换为手动设置';
            }
        }

        function onWindSpeedChange(val) {
            outdoorWindSpeed = parseFloat(val);
            if (!windManualOverride) windManualOverride = true;
            updateWindUI();
            syncEnvironmentMetrics();
        }

        function onWindDirChange(val) {
            outdoorWindDirection = parseInt(val);
            if (!windManualOverride) windManualOverride = true;
            updateWindUI();
            syncEnvironmentMetrics();
        }

        function setWindDir(deg) {
            outdoorWindDirection = deg;
            if (!windManualOverride) windManualOverride = true;
            updateWindUI();
            syncEnvironmentMetrics();
        }

        function toggleWindManual() {
            windManualOverride = !windManualOverride;
            if (!windManualOverride) {
                // 恢复季节默认
                let m = wuhanClimateTable[currentMonthIdx];
                outdoorWindSpeed = m.windSpeed || 2.5;
                outdoorWindDirection = m.windDir || 180;
            }
            updateWindUI();
            syncEnvironmentMetrics();
        }

        // ==================== 环境同步 ====================""",
        "P7-风控制JS"
    )

    # ═══════════════════════════════════════════════════
    # Patch 8: renderScene() - 室外风可视化 (风箭头+粒子+罗盘)
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """        function renderScene() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            arrowOffset = (arrowOffset + 0.4) % 20;

            // 压差热力图""",
        """        function renderScene() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            arrowOffset = (arrowOffset + 0.4) % 20;

            // ── v2.7: 室外风可视化 ──
            renderOutdoorWind();

            // 压差热力图""",
        "P8a-renderScene入口"
    )

    # Patch 8b: 添加 renderOutdoorWind 函数 (在 renderScene 之前)
    html = apply(html,
        """        // ==================== 场景渲染 ====================
        let arrowOffset = 0;

        function renderScene() {""",
        """        // ==================== 场景渲染 ====================
        let arrowOffset = 0;

        // ── v2.7: 室外风可视化函数 ──
        function renderOutdoorWind() {
            const od = getOutdoorData();
            const ws = od.windSpeed;
            const wd = od.windDir; // 气象学方向(来向)
            if (ws < 0.1) return;

            let windRad = (wd * Math.PI) / 180;
            // 笛卡尔: 风从(windDir)吹来→吹向(windDir+180), 即矢量 (-sin, cos)
            let vx = -Math.sin(windRad);
            let vy = Math.cos(windRad);

            // ── 1. 风向箭头 (房间四角外侧) ──
            let arrowSpacing = 42;
            ctx.save();
            ctx.globalAlpha = Math.min(0.55, ws / 10);

            // 上侧箭头
            for (let ax = roomX + 30; ax < roomX + roomW; ax += arrowSpacing) {
                drawWindArrow(ax, roomY - 28, vx, vy, ws);
            }
            // 下侧箭头
            for (let ax = roomX + 30; ax < roomX + roomW; ax += arrowSpacing) {
                drawWindArrow(ax, roomY + roomH + 28, vx, vy, ws);
            }
            // 左侧箭头
            for (let ay = roomY + 30; ay < roomY + roomH; ay += arrowSpacing) {
                drawWindArrow(roomX - 28, ay, vx, vy, ws);
            }
            // 右侧箭头
            for (let ay = roomY + 30; ay < roomY + roomH; ay += arrowSpacing) {
                drawWindArrow(roomX + roomW + 28, ay, vx, vy, ws);
            }

            ctx.restore();

            // ── 2. 风向罗盘 (右上角) ──
            let compX = roomX + roomW + 55;
            let compY = roomY - 10;
            drawWindCompass(compX, compY, wd, ws);

            // ── 3. 室外 PM 浓度指示条 (房间左侧) ──
            let barX = roomX - 45;
            let barY = roomY + roomH / 2 - 60;
            let barW = 8;
            let barH = 120;
            // PM2.5 色条
            let pmLevel = Math.min(1, od.pm25 / 200);
            let pmR = Math.floor(22 + pmLevel * 200);
            let pmG = Math.floor(180 - pmLevel * 120);
            let pmB = Math.floor(50 - pmLevel * 30);
            ctx.fillStyle = `rgba(${pmR},${pmG},${pmB},0.85)`;
            ctx.fillRect(barX, barY + barH * (1 - pmLevel), barW, barH * pmLevel);
            ctx.strokeStyle = 'rgba(255,255,255,0.2)';
            ctx.lineWidth = 1;
            ctx.strokeRect(barX, barY, barW, barH);
            ctx.fillStyle = '#94a3b8';
            ctx.font = '9px sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText('室外', barX + barW/2, barY - 6);
            ctx.fillText('PM2.5', barX + barW/2, barY + barH + 14);
            ctx.font = 'bold 8px monospace';
            ctx.fillText(od.pm25 + '', barX + barW/2, barY - 16);
        }

        function drawWindArrow(x, y, vx, vy, speed) {
            let len = 12 + speed * 2.5;
            let tipX = x + vx * len;
            let tipY = y + vy * len;
            let baseX = x;
            let baseY = y;

            // 箭杆
            ctx.strokeStyle = `rgba(56, 189, 248, ${0.3 + speed * 0.04})`;
            ctx.lineWidth = 1.5;
            ctx.beginPath();
            ctx.moveTo(baseX, baseY);
            ctx.lineTo(tipX, tipY);
            ctx.stroke();

            // 箭头
            let headLen = 6;
            let headAngle = 0.6;
            let perpX = -vy;
            let perpY = vx;
            ctx.fillStyle = `rgba(56, 189, 248, ${0.4 + speed * 0.04})`;
            ctx.beginPath();
            ctx.moveTo(tipX, tipY);
            ctx.lineTo(
                tipX - vx * headLen + perpX * headLen * Math.sin(headAngle),
                tipY - vy * headLen + perpY * headLen * Math.sin(headAngle)
            );
            ctx.lineTo(
                tipX - vx * headLen - perpX * headLen * Math.sin(headAngle),
                tipY - vy * headLen - perpY * headLen * Math.sin(headAngle)
            );
            ctx.closePath();
            ctx.fill();
        }

        function drawWindCompass(cx, cy, windDir, speed) {
            ctx.save();
            // 罗盘背景
            ctx.fillStyle = 'rgba(15, 23, 42, 0.85)';
            ctx.strokeStyle = 'rgba(100, 116, 139, 0.4)';
            ctx.lineWidth = 1.5;
            ctx.beginPath();
            ctx.arc(cx, cy, 30, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();

            // 方向标记 N/S/E/W
            const dirs = [
                { label: 'N', angle: 0, x: cx, y: cy - 22 },
                { label: 'E', angle: Math.PI/2, x: cx + 22, y: cy },
                { label: 'S', angle: Math.PI, x: cx, y: cy + 22 },
                { label: 'W', angle: -Math.PI/2, x: cx - 22, y: cy },
            ];
            ctx.fillStyle = '#64748b';
            ctx.font = 'bold 8px sans-serif';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            dirs.forEach(d => ctx.fillText(d.label, d.x, d.y));

            // 风向指针 (气象学: 来向, 指针指向圆心=风吹来的方向)
            let arrowAngle = (windDir - 90) * Math.PI / 180; // 转换为画布角度
            let arrowLen = 18;

            // 风矢量主体
            let tipX = cx + Math.cos(arrowAngle) * arrowLen;
            let tipY = cy + Math.sin(arrowAngle) * arrowLen;

            ctx.fillStyle = `rgba(56, 189, 248, 0.9)`;
            ctx.beginPath();
            ctx.moveTo(tipX, tipY);
            // 箭头两翼
            let wingLen = 7;
            let wingAngle = 0.8;
            ctx.lineTo(
                cx + Math.cos(arrowAngle + Math.PI - wingAngle) * wingLen,
                cy + Math.sin(arrowAngle + Math.PI - wingAngle) * wingLen
            );
            ctx.lineTo(
                cx + Math.cos(arrowAngle + Math.PI + wingAngle) * wingLen,
                cy + Math.sin(arrowAngle + Math.PI + wingAngle) * wingLen
            );
            ctx.closePath();
            ctx.fill();

            // 风速文字
            ctx.fillStyle = '#e2e8f0';
            ctx.font = 'bold 10px monospace';
            ctx.textAlign = 'center';
            ctx.fillText(speed.toFixed(1), cx, cy + 3);
            ctx.font = '7px sans-serif';
            ctx.fillText('m/s', cx, cy + 14);

            ctx.restore();
        }

        function renderScene() {""",
        "P8b-室外渲染函数"
    )

    # ═══════════════════════════════════════════════════
    # Patch 9: 更新 collectFullState - 加入风数据
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """            return {
                currentMonthIdx,
                roomArea, roomHeight,
                indoorPressure, indoorPM2_5, indoorPM1_0, indoorPM10, indoorTemp, indoorHumidity, indoorCO2, indoorTVOC,
                PMV, PPD, metabolicRate, clothingInsulation,
                simHour, simDay, timeSpeed, simPaused,
                components: JSON.parse(JSON.stringify(components))
            };""",
        """            return {
                currentMonthIdx,
                roomArea, roomHeight,
                indoorPressure, indoorPM2_5, indoorPM1_0, indoorPM10, indoorTemp, indoorHumidity, indoorCO2, indoorTVOC,
                PMV, PPD, metabolicRate, clothingInsulation,
                simHour, simDay, timeSpeed, simPaused,
                // v2.7: 室外风
                outdoorWindSpeed, outdoorWindDirection, windManualOverride,
                components: JSON.parse(JSON.stringify(components))
            };""",
        "P9-collectFullState风"
    )

    # ═══════════════════════════════════════════════════
    # Patch 10: 更新 applyFullState - 恢复风数据
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """            indoorTVOC = state.indoorTVOC || 300.0;  // REQ-22: 后向兼容旧保存
            PMV = state.PMV;""",
        """            indoorTVOC = state.indoorTVOC || 300.0;  // REQ-22: 后向兼容旧保存
            // v2.7: 室外风 (后向兼容)
            outdoorWindSpeed = state.outdoorWindSpeed !== undefined ? state.outdoorWindSpeed : 2.5;
            outdoorWindDirection = state.outdoorWindDirection !== undefined ? state.outdoorWindDirection : 180;
            windManualOverride = state.windManualOverride !== undefined ? state.windManualOverride : false;
            PMV = state.PMV;""",
        "P10-applyFullState风"
    )

    # Patch 10b: applyFullState 末尾加 updateWindUI
    html = apply(html,
        """            updateCanvasDimensions();
            syncEnvironmentMetrics();
            updateTimeDisplay();
            updateSpeedButtons();""",
        """            updateCanvasDimensions();
            syncEnvironmentMetrics();
            updateTimeDisplay();
            updateSpeedButtons();
            updateWindUI();  // v2.7""",
        "P10b-updateWindUI"
    )

    # ═══════════════════════════════════════════════════
    # Patch 11: 更新 resetSimulation - 重置风
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """            simHour = 12.0;
            simDay = 1;
            timeSpeed = 1;
            simPaused = false;
            particles = [];
            initDepositionGrid();
            selectedId = null;
            seedInitialComponents();
            updateTimeDisplay();
            updateSpeedButtons();
            syncEnvironmentMetrics();""",
        """            simHour = 12.0;
            simDay = 1;
            timeSpeed = 1;
            simPaused = false;
            // v2.7: 重置室外风
            outdoorWindSpeed = 2.5;
            outdoorWindDirection = 180;
            windManualOverride = false;
            particles = [];
            initDepositionGrid();
            selectedId = null;
            seedInitialComponents();
            updateTimeDisplay();
            updateSpeedButtons();
            updateWindUI();
            syncEnvironmentMetrics();""",
        "P11-reset风"
    )

    # ═══════════════════════════════════════════════════
    # Patch 12: 更新 recordSnapshot - 加入风数据
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """                // 室外
                outdoorTemp: round2(outData.temp),
                outdoorHumidity: round2(outData.humidity),
                outdoorPM25: outData.pm25,
                // 系统""",
        """                // 室外
                outdoorTemp: round2(outData.temp),
                outdoorHumidity: round2(outData.humidity),
                outdoorPM25: outData.pm25,
                // v2.7: 室外风
                outdoorWindSpeed: round2(outData.windSpeed || 2.5),
                outdoorWindDir: outData.windDir || 180,
                // 系统""",
        "P12-recordSnapshot风"
    )

    # ═══════════════════════════════════════════════════
    # Patch 13: 更新录制摘要 - 加入风卡片
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """                <div class="text-center">
                    <div class="text-[10px] text-slate-500">压差范围</div>
                    <div class="text-sm font-bold text-slate-200">${minStat(snaps, 'indoorPressure').toFixed(1)}~${maxStat(snaps, 'indoorPressure').toFixed(1)}Pa</div>
                    <div class="text-[10px] text-slate-500">ΔP</div>
                </div>
            </div>`;""",
        """                <div class="text-center">
                    <div class="text-[10px] text-slate-500">压差范围</div>
                    <div class="text-sm font-bold text-slate-200">${minStat(snaps, 'indoorPressure').toFixed(1)}~${maxStat(snaps, 'indoorPressure').toFixed(1)}Pa</div>
                    <div class="text-[10px] text-slate-500">ΔP</div>
                </div>
                <div class="text-center">
                    <div class="text-[10px] text-slate-500">室外风速</div>
                    <div class="text-sm font-bold text-sky-400">${avgStat(snaps, 'outdoorWindSpeed').toFixed(1)} m/s</div>
                    <div class="text-[10px] text-slate-500">风向 ${windDirToName(Math.round(avgStat(snaps, 'outdoorWindDir')))}</div>
                </div>
            </div>`;""",
        "P13-录制摘要风"
    )

    # ═══════════════════════════════════════════════════
    # Patch 14: 更新录制表格列头 + 数据行
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """                            <th class="px-1.5 py-1">T_out</th>
                            <th class="px-1.5 py-1">ACH</th>""",
        """                            <th class="px-1.5 py-1">T_out</th>
                            <th class="px-1.5 py-1">风速</th>
                            <th class="px-1.5 py-1">ACH</th>""",
        "P14a-表头风"
    )

    html = apply(html,
        """                                <td class="px-1.5 py-0.5 text-amber-300">${s.outdoorTemp.toFixed(1)}</td>
                                <td class="px-1.5 py-0.5 text-cyan-400">${s.ACH.toFixed(2)}</td>""",
        """                                <td class="px-1.5 py-0.5 text-amber-300">${s.outdoorTemp.toFixed(1)}</td>
                                <td class="px-1.5 py-0.5 text-sky-400">${(s.outdoorWindSpeed||2.5).toFixed(1)}</td>
                                <td class="px-1.5 py-0.5 text-cyan-400">${s.ACH.toFixed(2)}</td>""",
        "P14b-数据行风"
    )

    # ═══════════════════════════════════════════════════
    # Patch 15: 更新 CSV 导出
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """                           '室外温度(°C)', '室外湿度(%)', '室外PM2.5', '总进风(m³/h)', '总排风(m³/h)', 'ACH'];""",
        """                           '室外温度(°C)', '室外湿度(%)', '室外PM2.5', '室外风速(m/s)', '室外风向(°)', '总进风(m³/h)', '总排风(m³/h)', 'ACH'];""",
        "P15a-CSV头风"
    )

    html = apply(html,
        """                    s.outdoorTemp, s.outdoorHumidity, s.outdoorPM25,
                    s.totalInflow, s.totalOutflow, s.ACH""",
        """                    s.outdoorTemp, s.outdoorHumidity, s.outdoorPM25, (s.outdoorWindSpeed||2.5), (s.outdoorWindDir||180),
                    s.totalInflow, s.totalOutflow, s.ACH""",
        "P15b-CSV行风"
    )

    # ═══════════════════════════════════════════════════
    # Patch 16: 更新 PRESET_SCENES - 为8个预设添加 wind 字段
    # ═══════════════════════════════════════════════════
    # 每个预设的 windSpeed/windDir/windManual 插入到 hour 之后
    html = apply(html,
        """                month: 6, area: 15, height: 2.9,
                temp: 26.0, humid: 65, co2: 650, tvoc: 350,
                pm1: 8, pm2_5: 18, pm10: 22,
                pmv: 0.5, ppd: 10, met: 1.0, clo: 0.5,
                hour: 14, day: 1, pressure: 2.0,""",
        """                month: 6, area: 15, height: 2.9,
                temp: 26.0, humid: 65, co2: 650, tvoc: 350,
                pm1: 8, pm2_5: 18, pm10: 22,
                pmv: 0.5, ppd: 10, met: 1.0, clo: 0.5,
                hour: 14, day: 1, pressure: 2.0,
                windSpeed: 2.5, windDir: 190, windManual: false,""",
        "P16a-预设1夏季"
    )

    html = apply(html,
        """                month: 0, area: 15, height: 2.9,
                temp: 20.0, humid: 40, co2: 900, tvoc: 650,
                pm1: 15, pm2_5: 35, pm10: 45,
                pmv: -0.8, ppd: 19, met: 1.0, clo: 1.0,
                hour: 8, day: 1, pressure: 1.5,""",
        """                month: 0, area: 15, height: 2.9,
                temp: 20.0, humid: 40, co2: 900, tvoc: 650,
                pm1: 15, pm2_5: 35, pm10: 45,
                pmv: -0.8, ppd: 19, met: 1.0, clo: 1.0,
                hour: 8, day: 1, pressure: 1.5,
                windSpeed: 2.8, windDir: 10, windManual: false,""",
        "P16b-预设2冬季"
    )

    html = apply(html,
        """                month: 5, area: 15, height: 2.9,
                temp: 28.0, humid: 85, co2: 750, tvoc: 500,
                pm1: 10, pm2_5: 25, pm10: 30,
                pmv: 2.1, ppd: 80, met: 1.0, clo: 0.5,
                hour: 16, day: 1, pressure: 3.0,""",
        """                month: 5, area: 15, height: 2.9,
                temp: 28.0, humid: 85, co2: 750, tvoc: 500,
                pm1: 10, pm2_5: 25, pm10: 30,
                pmv: 2.1, ppd: 80, met: 1.0, clo: 0.5,
                hour: 16, day: 1, pressure: 3.0,
                windSpeed: 2.5, windDir: 180, windManual: false,""",
        "P16c-预设3梅雨"
    )

    html = apply(html,
        """                month: 3, area: 15, height: 2.9,
                temp: 21.0, humid: 55, co2: 500, tvoc: 200,
                pm1: 8, pm2_5: 20, pm10: 25,
                pmv: -0.2, ppd: 6, met: 1.0, clo: 0.7,
                hour: 10, day: 1, pressure: 0.0,""",
        """                month: 3, area: 15, height: 2.9,
                temp: 21.0, humid: 55, co2: 500, tvoc: 200,
                pm1: 8, pm2_5: 20, pm10: 25,
                pmv: -0.2, ppd: 6, met: 1.0, clo: 0.7,
                hour: 10, day: 1, pressure: 0.0,
                windSpeed: 2.5, windDir: 135, windManual: false,""",
        "P16d-预设4春秋"
    )

    html = apply(html,
        """                month: 6, area: 12, height: 2.9,
                temp: 25.0, humid: 60, co2: 800, tvoc: 400,
                pm1: 6, pm2_5: 12, pm10: 15,
                pmv: -0.3, ppd: 7, met: 0.7, clo: 0.3,
                hour: 23, day: 1, pressure: 1.0,""",
        """                month: 6, area: 12, height: 2.9,
                temp: 25.0, humid: 60, co2: 800, tvoc: 400,
                pm1: 6, pm2_5: 12, pm10: 15,
                pmv: -0.3, ppd: 7, met: 0.7, clo: 0.3,
                hour: 23, day: 1, pressure: 1.0,
                windSpeed: 1.5, windDir: 190, windManual: false,""",
        "P16e-预设5卧室"
    )

    html = apply(html,
        """                month: 6, area: 15, height: 2.9,
                temp: 24.0, humid: 55, co2: 420, tvoc: 150,
                pm1: 5, pm2_5: 10, pm10: 15,""",
        """                month: 6, area: 15, height: 2.9,
                temp: 24.0, humid: 55, co2: 420, tvoc: 150,
                pm1: 5, pm2_5: 10, pm10: 15,
                windSpeed: 3.0, windDir: 180, windManual: true,""",
        "P16f-预设6正压"
    )

    html = apply(html,
        """                month: 0, area: 15, height: 2.9,
                temp: 22.0, humid: 45, co2: 1000, tvoc: 800,
                pm1: 3, pm2_5: 8, pm10: 10,
                pmv: -0.1, ppd: 5, met: 1.0, clo: 1.0,""",
        """                month: 0, area: 15, height: 2.9,
                temp: 22.0, humid: 45, co2: 1000, tvoc: 800,
                pm1: 3, pm2_5: 8, pm10: 10,
                windSpeed: 2.0, windDir: 45, windManual: false,
                pmv: -0.1, ppd: 5, met: 1.0, clo: 1.0,""",
        "P16g-预设7净化器"
    )

    html = apply(html,
        """                month: 0, area: 15, height: 2.9,
                temp: 21.0, humid: 50, co2: 700, tvoc: 300,
                pm1: 60, pm2_5: 150, pm10: 200,
                pmv: -0.5, ppd: 11, met: 1.0, clo: 1.0,""",
        """                month: 0, area: 15, height: 2.9,
                temp: 21.0, humid: 50, co2: 700, tvoc: 300,
                pm1: 60, pm2_5: 150, pm10: 200,
                windSpeed: 3.5, windDir: 0, windManual: true,
                pmv: -0.5, ppd: 11, met: 1.0, clo: 1.0,""",
        "P16h-预设8极端"
    )

    # ═══════════════════════════════════════════════════
    # Patch 17: 更新 loadPreset - 恢复风数据
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """                indoorTVOC: preset.tvoc || 300,
                PMV: preset.pmv,""",
        """                indoorTVOC: preset.tvoc || 300,
                // v2.7: 室外风
                outdoorWindSpeed: preset.windSpeed !== undefined ? preset.windSpeed : 2.5,
                outdoorWindDirection: preset.windDir !== undefined ? preset.windDir : 180,
                windManualOverride: preset.windManual !== undefined ? preset.windManual : false,
                PMV: preset.pmv,""",
        "P17-loadPreset风"
    )

    # ═══════════════════════════════════════════════════
    # Patch 18: evaluateSuggestions - 风力相关建议
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """            // 4. 多粒径 PM 建议""",
        """            // ── v2.7: 3.5 室外风力建议 ──
            if (outdoorWindSpeed > 8) {
                suggestions.push({
                    type: 'wind', level: 'warning',
                    icon: '💨', text: `室外风速 ${outdoorWindSpeed.toFixed(1)}m/s (${windDirToName(outdoorWindDirection)}风)，大风天气建议关闭门窗防止扬尘`,
                    action: 'close_windows'
                });
            } else if (outdoorWindSpeed > 4 && outData.pm25 < 35 && indoorCO2 > 800 && indoorTVOC < 500) {
                suggestions.push({
                    type: 'wind', level: 'info',
                    icon: '🌬️', text: `室外 ${outdoorWindSpeed.toFixed(1)}m/s ${windDirToName(outdoorWindDirection)}风 + 空气良好，适合开窗自然通风`,
                    action: 'open_windows'
                });
            }
            if (outdoorWindSpeed < 0.5 && indoorCO2 > 1000) {
                suggestions.push({
                    type: 'wind', level: 'warning',
                    icon: '🪟', text: `室外几乎无风，自然通风效果差，CO₂ ${indoorCO2.toFixed(0)}ppm偏高，建议开启机械新风`,
                    action: 'use_fresh_air'
                });
            }

            // 4. 多粒径 PM 建议""",
        "P18-风力建议"
    )

    # ═══════════════════════════════════════════════════
    # Patch 19: 更新版本号/标题
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """  版本：v2.6 (REQ-22: VOC/TVOC + 空气新鲜度)
  日期：2026-07-01
  功能：VOC/TVOC模拟·空气新鲜度·多粒径颗粒物(PM1.0/2.5/10) + 沉降热力图 + 再悬浮 + 湿度/CO₂/PMV-PPD + 风扇摇头 + 24h时间 + 动态建议 + 场景预设库(8个) + 综合舒适度 + 移动端
  物理模型：TVOC质量守恒 + Stokes 多粒径沉降 + 再悬浮 + Fanger PMV (ISO 7730:2005) + CO₂ 质量守恒 + 热湿耦合 + 昼夜温湿曲线""",
        """  版本：v2.7 (室外环境可视化 + 风压模型)
  日期：2026-07-01
  功能：室外风+PM可视化·风压通风增强·多粒径颗粒物(PM1.0/2.5/10) + 沉降热力图 + 再悬浮 + 湿度/CO₂/PMV-PPD + 风扇摇头 + 24h时间 + 动态建议 + 场景预设库(8个) + 综合舒适度 + TVOC/新鲜度 + 移动端
  物理模型：风压Bernoulli + TVOC质量守恒 + Stokes 多粒径沉降 + 再悬浮 + Fanger PMV (ISO 7730:2005) + CO₂ 质量守恒 + 热湿耦合 + 昼夜温湿曲线""",
        "P19-版本号"
    )

    html = apply(html,
        """    <title>室内空气动力学沙盘 v2.6 — TVOC·新鲜度·场景预设库·颗粒物·舒适度</title>""",
        """    <title>室内空气动力学沙盘 v2.7 — 室外风·TVOC·新鲜度·颗粒物·舒适度</title>""",
        "P19b-title"
    )

    html = apply(html,
        """                室内空气动力学沙盘 v2.6 · TVOC + 空气新鲜度""",
        """                室内空气动力学沙盘 v2.7 · 室外风环境 + TVOC + 空气新鲜度""",
        "P19c-h1"
    )

    html = apply(html,
        """            <p class="text-xs text-slate-400 mt-1"> TVOC模拟 · 新鲜度评价 · 颗粒物 · 舒适度 · 8套预设</p>""",
        """            <p class="text-xs text-slate-400 mt-1">室外风环境 · TVOC模拟 · 新鲜度评价 · 颗粒物 · 舒适度 · 8套预设</p>""",
        "P19d-subtitle"
    )

    # ═══════════════════════════════════════════════════
    # Patch 20: 初始化时调用 updateWindUI
    # ═══════════════════════════════════════════════════
    html = apply(html,
        """            syncEnvironmentMetrics();
            updateTimeDisplay();
            updateSpeedButtons();
            seedInitialComponents();""",
        """            syncEnvironmentMetrics();
            updateTimeDisplay();
            updateSpeedButtons();
            updateWindUI();  // v2.7
            seedInitialComponents();""",
        "P20-initWindUI"
    )

    # ═══════════════════════════════════════════════════
    # 写入输出
    # ═══════════════════════════════════════════════════
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(DST, "w", encoding="utf-8") as f:
        f.write(html)

    new_lines = html.count('\n')
    print(f"\n📄 输出文件: {DST} ({new_lines} 行, {len(html)} 字符)")
    print(f"📈 增长: +{new_lines - orig_lines} 行, +{len(html) - orig_lines * 0.8:.0f} 字符(估)")
    print("\n✅ v2.7 构建完成!")

if __name__ == "__main__":
    main()
