#!/usr/bin/env python3
"""
修改 v2.0-alpha.html，增加：
1. 模拟数据保存/加载功能 (localStorage)
2. 手动录制按钮与数据采集
"""
import re

src = "web/v2-comfort/v2.0-alpha.html"
dst = src  # 覆盖写入

with open(src, 'r', encoding='utf-8') as f:
    html = f.read()

# ============================================================
# Insert A: Sidebar - 数据管理 section
# 插入位置：在 "3. 实体组件加工厂" 的 <hr> 之前
# ============================================================
sidebar_insert = '''
            <hr class="border-slate-800" />

            <section class="space-y-2.5">
                <h2 class="text-xs font-semibold text-slate-400 uppercase tracking-wider">4. 数据管理</h2>

                <!-- 保存模拟状态 -->
                <div class="space-y-1.5">
                    <div class="flex items-center gap-1.5">
                        <input id="saveName" type="text" placeholder="输入保存名称..." class="flex-1 bg-slate-800 border border-slate-700 rounded px-2.5 py-1 text-xs text-slate-200 focus:outline-none focus:border-indigo-500" onkeydown="if(event.key==='Enter')saveSimulation()">
                        <button onclick="saveSimulation()" class="shrink-0 px-2.5 py-1 bg-indigo-500/20 hover:bg-indigo-500/30 border border-indigo-500/30 rounded text-xs font-bold text-indigo-300 transition cursor-pointer">💾 保存</button>
                    </div>
                </div>

                <!-- 加载/删除保存状态 -->
                <div class="space-y-1.5">
                    <select id="savedStatesList" onchange="onSavedStateSelected()" class="w-full bg-slate-800 border border-slate-700 rounded px-2.5 py-1 text-xs text-slate-200 focus:outline-none focus:border-indigo-500">
                        <option value="">-- 选择已保存的状态 --</option>
                    </select>
                    <div class="grid grid-cols-2 gap-1.5">
                        <button id="loadStateBtn" onclick="loadSimulation()" class="py-1 text-[10px] rounded border text-center transition cursor-pointer bg-green-500/20 text-green-400 border-green-500/30 hover:bg-green-500/30 disabled:opacity-30 disabled:cursor-not-allowed" disabled>📂 加载</button>
                        <button id="deleteStateBtn" onclick="deleteSavedState()" class="py-1 text-[10px] rounded border text-center transition cursor-pointer bg-rose-500/20 text-rose-400 border-rose-500/30 hover:bg-rose-500/30 disabled:opacity-30 disabled:cursor-not-allowed" disabled>🗑 删除</button>
                    </div>
                </div>

                <!-- 手动记录 -->
                <div class="space-y-1.5">
                    <div class="flex items-center justify-between">
                        <span class="text-[10px] text-slate-400 font-semibold">📊 数据录制</span>
                        <span id="recordStatus" class="text-[10px] text-slate-500">⏸ 待命</span>
                    </div>
                    <div class="flex items-center gap-1.5">
                        <button id="recordBtn" onclick="toggleRecording()" class="flex-1 py-1 text-xs rounded border text-center transition cursor-pointer bg-slate-800 text-slate-400 border-slate-700 hover:bg-slate-700">🔴 开始录制</button>
                        <select id="recordIntervalSelect" class="w-20 bg-slate-800 border border-slate-700 rounded px-1 py-1 text-[10px] text-slate-200 focus:outline-none focus:border-indigo-500">
                            <option value="1">每1秒</option>
                            <option value="2" selected>每2秒</option>
                            <option value="5">每5秒</option>
                            <option value="10">每10秒</option>
                        </select>
                    </div>
                    <div id="recordInfo" class="hidden text-[10px] text-slate-400 bg-slate-950 p-1.5 rounded border border-slate-800 space-y-0.5">
                        <div class="flex justify-between"><span>录制时长</span><span id="recordDuration">0s</span></div>
                        <div class="flex justify-between"><span>采样点数</span><span id="recordSamples">0</span></div>
                        <div class="flex justify-between"><span>时段覆盖</span><span id="recordTimeRange">--</span></div>
                    </div>

                    <!-- 录制列表 -->
                    <div id="recordingList" class="space-y-1 max-h-24 overflow-y-auto">
                        <div class="text-[10px] text-slate-500 italic text-center py-1">暂无录制数据</div>
                    </div>
                </div>
            </section>

            <hr class="border-slate-800" />
'''

# Find the marker and insert
marker_a = '<hr class="border-slate-800" />\n\n            <section class="space-y-2.5">\n                <h2 class="text-xs font-semibold text-slate-400 uppercase tracking-wider">3. 实体组件加工厂</h2>'
if marker_a not in html:
    raise Exception("Marker A not found")
html = html.replace(marker_a, sidebar_insert + '\n            <section class="space-y-2.5">\n                <h2 class="text-xs font-semibold text-slate-400 uppercase tracking-wider">3. 实体组件加工厂</h2>', 1)

# ============================================================
# Insert B: Recording modal (after suggestion panel, before </body>)
# ============================================================
modal_html = '''
        <!-- 录制数据查看弹窗 -->
        <div id="recordViewModal" class="hidden fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
            <div class="bg-slate-900 border border-slate-700 rounded-2xl w-[640px] max-h-[80vh] flex flex-col shadow-2xl">
                <div class="p-4 border-b border-slate-800 flex items-center justify-between shrink-0">
                    <div>
                        <h2 class="text-sm font-bold text-slate-100" id="modalTitle">录制数据详情</h2>
                        <span id="modalMeta" class="text-[10px] text-slate-400">--</span>
                    </div>
                    <div class="flex items-center gap-2">
                        <button onclick="exportRecordingCSV()" class="px-2.5 py-1 text-[10px] rounded border border-emerald-500/30 bg-emerald-500/20 text-emerald-400 hover:bg-emerald-500/30 transition cursor-pointer">📥 导出 CSV</button>
                        <button onclick="closeRecordView()" class="px-2 py-1 text-lg text-slate-400 hover:text-slate-200 transition cursor-pointer leading-none">&times;</button>
                    </div>
                </div>
                <div class="flex-1 overflow-y-auto p-4">
                    <div id="recordDataTable" class="text-xs space-y-2"></div>
                </div>
                <div class="p-3 border-t border-slate-800 shrink-0 flex items-center gap-3">
                    <div class="grid grid-cols-3 gap-1.5 text-[10px] text-slate-400 flex-1">
                        <span class="text-amber-400">T_in</span><span class="text-blue-400">RH_in</span><span class="text-green-400">CO₂</span>
                        <span class="text-rose-400">ΔP</span><span class="text-yellow-400">PMV</span><span class="text-emerald-400">PM2.5</span>
                    </div>
                    <button onclick="deleteCurrentRecording()" class="px-2.5 py-1 text-[10px] rounded border border-rose-500/30 bg-rose-500/20 text-rose-400 hover:bg-rose-500/30 transition cursor-pointer">🗑 删除此录制</button>
                </div>
            </div>
        </div>
'''
html = html.replace('</body>', modal_html + '\n</body>', 1)

# ============================================================
# Insert C: JavaScript functions
# Insert before `window.onload = initFramework;`
# ============================================================
js_insert = '''
        // ==================== 保存/加载模拟状态 ====================
        const STORAGE_KEY = 'iaq_sim_saves';

        function getAllSavedStates() {
            try {
                let raw = localStorage.getItem(STORAGE_KEY);
                return raw ? JSON.parse(raw) : [];
            } catch(e) { return []; }
        }

        function saveSavedStates(list) {
            try {
                // 限制最多 20 个保存
                if (list.length > 20) list = list.slice(-20);
                localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
            } catch(e) {
                alert('保存失败：localStorage 空间不足，请删除旧数据后重试。');
            }
        }

        function collectFullState() {
            // 收集完整的模拟状态
            return {
                currentMonthIdx,
                roomArea, roomHeight,
                indoorPressure, indoorPM25, indoorTemp, indoorHumidity, indoorCO2,
                PMV, PPD, metabolicRate, clothingInsulation,
                simHour, simDay, timeSpeed, simPaused,
                components: JSON.parse(JSON.stringify(components))
            };
        }

        function applyFullState(state) {
            currentMonthIdx = state.currentMonthIdx;
            roomArea = state.roomArea;
            roomHeight = state.roomHeight;
            indoorPressure = state.indoorPressure;
            indoorPM25 = state.indoorPM25;
            indoorTemp = state.indoorTemp;
            indoorHumidity = state.indoorHumidity;
            indoorCO2 = state.indoorCO2;
            PMV = state.PMV;
            PPD = state.PPD;
            metabolicRate = state.metabolicRate;
            clothingInsulation = state.clothingInsulation;
            simHour = state.simHour;
            simDay = state.simDay;
            timeSpeed = state.timeSpeed;
            simPaused = state.simPaused;
            components = state.components;

            // 更新 UI
            particles = [];
            selectedId = null;
            document.getElementById('monthSelect').value = currentMonthIdx;
            document.getElementById('roomArea').value = roomArea;
            document.getElementById('areaVal').innerText = roomArea + " m²";
            document.getElementById('roomHeight').value = roomHeight;
            document.getElementById('heightVal').innerText = roomHeight + " m";
            document.getElementById('metSelect').value = metabolicRate;
            const metLabel = metabolicRate <= 0.7 ? "睡眠" : metabolicRate <= 1.0 ? "静坐" : metabolicRate <= 1.3 ? "轻度办公" : "中度活动";
            document.getElementById('metVal').innerText = metabolicRate.toFixed(1) + " " + metLabel;
            document.getElementById('cloSelect').value = clothingInsulation;
            const cloLabel = clothingInsulation <= 0.5 ? "夏" : clothingInsulation <= 1.0 ? "春秋" : "冬";
            document.getElementById('cloVal').innerText = clothingInsulation.toFixed(1) + " " + cloLabel;
            document.getElementById('inspectorPanel').classList.add('hidden');

            // 重新计算组件坐标（房间尺寸可能变了）
            updateCanvasDimensions();
            syncEnvironmentMetrics();
            updateTimeDisplay();
            updateSpeedButtons();
        }

        function saveSimulation() {
            let nameInput = document.getElementById('saveName');
            let name = nameInput.value.trim();
            if (!name) {
                let now = new Date();
                name = '模拟快照 ' + now.toLocaleDateString('zh-CN') + ' ' +
                       String(now.getHours()).padStart(2,'0') + ':' +
                       String(now.getMinutes()).padStart(2,'0');
            }

            let saves = getAllSavedStates();
            let entry = {
                id: 'save_' + Date.now(),
                name: name,
                timestamp: Date.now(),
                simDay: simDay,
                simHour: simHour,
                state: collectFullState()
            };
            saves.push(entry);
            saveSavedStates(saves);
            refreshSavedStatesList();
            nameInput.value = '';

            // 短暂高亮反馈
            let btn = document.getElementById('saveBtn');
            btn.innerText = '✅ 已保存';
            setTimeout(() => { btn.innerText = '💾 保存'; }, 1500);
        }

        function loadSimulation() {
            let select = document.getElementById('savedStatesList');
            let id = select.value;
            if (!id) return;

            let saves = getAllSavedStates();
            let entry = saves.find(s => s.id === id);
            if (!entry) return;

            if (!confirm('确认加载「' + entry.name + '」？当前未保存的数据将丢失。')) return;

            applyFullState(entry.state);

            let btn = document.getElementById('loadStateBtn');
            btn.innerText = '✅ 已加载';
            setTimeout(() => { btn.innerText = '📂 加载'; }, 1500);
        }

        function deleteSavedState() {
            let select = document.getElementById('savedStatesList');
            let id = select.value;
            if (!id) return;

            let saves = getAllSavedStates();
            let entry = saves.find(s => s.id === id);
            if (!entry) return;

            if (!confirm('确认删除「' + entry.name + '」？此操作不可恢复。')) return;

            saves = saves.filter(s => s.id !== id);
            saveSavedStates(saves);
            refreshSavedStatesList();
        }

        function onSavedStateSelected() {
            let select = document.getElementById('savedStatesList');
            let hasVal = !!select.value;
            document.getElementById('loadStateBtn').disabled = !hasVal;
            document.getElementById('deleteStateBtn').disabled = !hasVal;
        }

        function refreshSavedStatesList() {
            let saves = getAllSavedStates();
            let select = document.getElementById('savedStatesList');
            let currentVal = select.value;

            select.innerHTML = '<option value="">-- 选择已保存的状态 (' + saves.length + '条) --</option>';
            saves.slice().reverse().forEach(s => {
                let d = new Date(s.timestamp);
                let label = s.name + ' (D' + s.simDay + ' ' +
                           String(Math.floor(s.simHour)).padStart(2,'0') + ':' +
                           String(Math.floor((s.simHour%1)*60)).padStart(2,'0') + ')';
                let opt = document.createElement('option');
                opt.value = s.id;
                opt.textContent = label;
                select.appendChild(opt);
            });

            // 保持选中项
            if (saves.some(s => s.id === currentVal)) select.value = currentVal;
            onSavedStateSelected();
        }

        // ==================== 手动录制系统 ====================
        let activeRecording = null;  // { id, startTime, simStartHour, simStartDay, snapshots: [] }
        let recordingIntervalId = null;
        let allRecordings = [];      // 所有已完成的录制
        let currentViewRecordingId = null;

        const RECORDINGS_STORAGE_KEY = 'iaq_sim_recordings';

        function loadAllRecordings() {
            try {
                let raw = localStorage.getItem(RECORDINGS_STORAGE_KEY);
                allRecordings = raw ? JSON.parse(raw) : [];
            } catch(e) { allRecordings = []; }
        }

        function saveAllRecordings() {
            try {
                // 限制最多 30 条录制
                if (allRecordings.length > 30) allRecordings = allRecordings.slice(-30);
                localStorage.setItem(RECORDINGS_STORAGE_KEY, JSON.stringify(allRecordings));
            } catch(e) {
                alert('录制存储空间不足，请删除旧录制后重试。');
            }
        }

        function toggleRecording() {
            if (activeRecording) {
                stopRecording();
            } else {
                startRecording();
            }
        }

        function startRecording() {
            activeRecording = {
                id: 'rec_' + Date.now(),
                startTime: Date.now(),
                simStartHour: simHour,
                simStartDay: simDay,
                snapshots: []
            };

            let intervalSec = parseInt(document.getElementById('recordIntervalSelect').value);
            recordingIntervalId = setInterval(() => {
                recordSnapshot();
            }, intervalSec * 1000);

            // 立即采集第一个点
            recordSnapshot();

            // 更新 UI
            document.getElementById('recordBtn').innerHTML = '⏹ 停止录制';
            document.getElementById('recordBtn').className = 'flex-1 py-1 text-xs rounded border text-center transition cursor-pointer bg-rose-500/20 text-rose-400 border-rose-500/30 font-bold';
            document.getElementById('recordStatus').innerHTML = '🔴 录制中';
            document.getElementById('recordStatus').className = 'text-[10px] text-rose-400 font-bold';
            document.getElementById('recordInfo').classList.remove('hidden');
            document.getElementById('recordIntervalSelect').disabled = true;
        }

        function stopRecording() {
            if (recordingIntervalId) {
                clearInterval(recordingIntervalId);
                recordingIntervalId = null;
            }

            // 最终采集
            recordSnapshot();

            // 保存录制
            activeRecording.endTime = Date.now();
            activeRecording.simEndHour = simHour;
            activeRecording.simEndDay = simDay;

            allRecordings.push(JSON.parse(JSON.stringify(activeRecording)));
            saveAllRecordings();

            // 重置
            activeRecording = null;

            // 更新 UI
            document.getElementById('recordBtn').innerHTML = '🔴 开始录制';
            document.getElementById('recordBtn').className = 'flex-1 py-1 text-xs rounded border text-center transition cursor-pointer bg-slate-800 text-slate-400 border-slate-700 hover:bg-slate-700';
            document.getElementById('recordStatus').innerHTML = '⏸ 待命';
            document.getElementById('recordStatus').className = 'text-[10px] text-slate-500';
            document.getElementById('recordInfo').classList.add('hidden');
            document.getElementById('recordIntervalSelect').disabled = false;

            refreshRecordingsList();
        }

        function recordSnapshot() {
            if (!activeRecording) return;

            const outData = getOutdoorData();
            const Volume = roomArea * roomHeight;

            // 计算当前总进风/排风
            let totalIn = 0, totalOut = 0;
            let hasHuman = false;
            components.forEach(c => {
                if (c.type === 'human') hasHuman = true;
                else if (c.type === 'freshair') totalIn += c.capacity;
                else if (c.type === 'fan' || c.type === 'circulator') {
                    if (c.speed > 0) {
                        let fVol = (c.type === 'circulator' ? 85 : 55) * c.speed;
                        if (c.mode === 'in') totalIn += fVol; else totalOut += fVol;
                    }
                } else if (c.type === 'window' || c.type === 'door') {
                    if (c.flowDirection === 'in') totalIn += (c.flowRate || 0);
                    else if (c.flowDirection === 'out') totalOut += (c.flowRate || 0);
                }
            });

            let ach = Volume > 0 ? totalIn / Volume : 0;

            let snap = {
                t: Date.now(),
                simHour: simHour,
                simDay: simDay,
                // 室内
                indoorTemp: round2(indoorTemp),
                indoorHumidity: round2(indoorHumidity),
                indoorCO2: Math.round(indoorCO2),
                indoorPM25: round2(indoorPM25),
                indoorPressure: round2(indoorPressure),
                PMV: round2(PMV),
                PPD: round2(PPD),
                // 室外
                outdoorTemp: round2(outData.temp),
                outdoorHumidity: round2(outData.humidity),
                outdoorPM25: outData.pm25,
                // 系统
                totalInflow: Math.round(totalIn),
                totalOutflow: Math.round(totalOut),
                ACH: round2(ach),
                occupants: hasHuman ? 1 : 0,
                volume: Volume
            };

            activeRecording.snapshots.push(snap);

            // 更新实时录制信息
            if (activeRecording) {
                let elapsed = Math.floor((Date.now() - activeRecording.startTime) / 1000);
                document.getElementById('recordDuration').innerText = elapsed + 's';
                document.getElementById('recordSamples').innerText = activeRecording.snapshots.length;
                let h1 = Math.floor(activeRecording.simStartHour);
                let h2 = Math.floor(simHour);
                document.getElementById('recordTimeRange').innerText =
                    'D' + activeRecording.simStartDay + ' ' + String(h1).padStart(2,'0') + ':00 → D' + simDay + ' ' + String(h2).padStart(2,'0') + ':00';
            }
        }

        function round2(v) { return Math.round(v * 100) / 100; }

        function refreshRecordingsList() {
            let list = document.getElementById('recordingList');
            if (allRecordings.length === 0) {
                list.innerHTML = '<div class="text-[10px] text-slate-500 italic text-center py-1">暂无录制数据</div>';
                return;
            }

            list.innerHTML = allRecordings.slice().reverse().map((r, idx) => {
                let d = new Date(r.startTime);
                let tLabel = d.toLocaleDateString('zh-CN') + ' ' +
                             String(d.getHours()).padStart(2,'0') + ':' +
                             String(d.getMinutes()).padStart(2,'0');
                let snaps = r.snapshots.length;
                let dur = r.endTime ? Math.floor((r.endTime - r.startTime) / 1000) : 0;
                let durLabel = dur >= 60 ? Math.floor(dur/60) + 'min' : dur + 's';

                return `<div class="flex items-center justify-between bg-slate-950/60 border border-slate-800 rounded px-2 py-1.5 hover:border-indigo-500/30 transition cursor-pointer group" onclick="viewRecording('${r.id}')">
                    <div class="flex-1 min-w-0">
                        <div class="text-[10px] text-slate-200 truncate">📊 ${tLabel}</div>
                        <div class="text-[10px] text-slate-500 flex items-center gap-1.5 mt-0.5">
                            <span>${snaps}个采样</span>
                            <span>·</span>
                            <span>${durLabel}</span>
                            <span>·</span>
                            <span>D${r.simStartDay}→D${r.simEndDay||r.simStartDay}</span>
                        </div>
                    </div>
                    <button onclick="event.stopPropagation(); deleteRecordingById('${r.id}')" class="text-[10px] text-slate-500 hover:text-rose-400 opacity-0 group-hover:opacity-100 transition px-1">🗑</button>
                </div>`;
            }).join('');
        }

        function viewRecording(id) {
            let rec = allRecordings.find(r => r.id === id);
            if (!rec) return;

            currentViewRecordingId = id;
            let d = new Date(rec.startTime);
            document.getElementById('modalTitle').innerText = '录制数据 · ' + d.toLocaleDateString('zh-CN');
            document.getElementById('modalMeta').innerText =
                rec.snapshots.length + ' 个采样点 · ' +
                'D' + rec.simStartDay + '→D' + (rec.simEndDay || rec.simStartDay) +
                ' · ' + Math.floor((rec.endTime - rec.startTime) / 1000) + 's';

            // 构建数据展示
            let tableHtml = buildRecordingTable(rec);
            document.getElementById('recordDataTable').innerHTML = tableHtml;
            document.getElementById('recordViewModal').classList.remove('hidden');
        }

        function buildRecordingTable(rec) {
            let snaps = rec.snapshots;
            if (snaps.length === 0) return '<div class="text-slate-500 italic">无数据</div>';

            // 简略模式：显示关键统计摘要 + 可滚动表格
            let first = snaps[0], last = snaps[snaps.length - 1];

            // 计算变化趋势
            function trend(val, base) {
                if (Math.abs(val) < 0.01 && Math.abs(base) < 0.01) return '<span class="text-slate-400">→</span>';
                let diff = val - base;
                if (Math.abs(diff) < 0.05) return '<span class="text-slate-400">→</span>';
                return diff > 0 ? '<span class="text-rose-400">↑' + diff.toFixed(1) + '</span>' : '<span class="text-green-400">↓' + Math.abs(diff).toFixed(1) + '</span>';
            }

            let summaryHtml = `<div class="grid grid-cols-5 gap-2 p-3 bg-slate-950 rounded-lg border border-slate-800 mb-3">
                <div class="text-center">
                    <div class="text-[10px] text-slate-500">平均温度</div>
                    <div class="text-sm font-bold text-amber-400">${avgStat(snaps, 'indoorTemp').toFixed(1)}°C</div>
                    <div class="text-[10px] text-slate-500">${first.indoorTemp.toFixed(1)} ${trend(last.indoorTemp, first.indoorTemp)}</div>
                </div>
                <div class="text-center">
                    <div class="text-[10px] text-slate-500">平均湿度</div>
                    <div class="text-sm font-bold text-blue-400">${avgStat(snaps, 'indoorHumidity').toFixed(0)}%</div>
                    <div class="text-[10px] text-slate-500">${first.indoorHumidity.toFixed(0)} ${trend(last.indoorHumidity, first.indoorHumidity)}</div>
                </div>
                <div class="text-center">
                    <div class="text-[10px] text-slate-500">CO₂峰值</div>
                    <div class="text-sm font-bold ${maxStat(snaps, 'indoorCO2') > 1000 ? 'text-red-400' : 'text-green-400'}">${maxStat(snaps, 'indoorCO2')}ppm</div>
                    <div class="text-[10px] text-slate-500">${first.indoorCO2} → ${last.indoorCO2}</div>
                </div>
                <div class="text-center">
                    <div class="text-[10px] text-slate-500">平均PMV</div>
                    <div class="text-sm font-bold ${Math.abs(avgStat(snaps, 'PMV')) > 1.5 ? 'text-rose-400' : 'text-yellow-400'}">${avgStat(snaps, 'PMV').toFixed(1)}</div>
                    <div class="text-[10px] text-slate-500">PPD ${avgStat(snaps, 'PPD').toFixed(0)}%</div>
                </div>
                <div class="text-center">
                    <div class="text-[10px] text-slate-500">压差范围</div>
                    <div class="text-sm font-bold text-slate-200">${minStat(snaps, 'indoorPressure').toFixed(1)}~${maxStat(snaps, 'indoorPressure').toFixed(1)}Pa</div>
                    <div class="text-[10px] text-slate-500">ΔP</div>
                </div>
            </div>`;

            // 数据表格（可滚动，显示最多 50 行）
            let displaySnaps = snaps;
            let skipLabel = '';
            if (snaps.length > 50) {
                // 均匀采样 50 行
                let step = snaps.length / 50;
                displaySnaps = [];
                for (let i = 0; i < 50; i++) displaySnaps.push(snaps[Math.floor(i * step)]);
                skipLabel = '<div class="text-[10px] text-slate-500 mb-1">共 ' + snaps.length + ' 个采样点，显示均匀抽样的 50 个</div>';
            }

            let tableHtml = skipLabel + `<div class="overflow-x-auto max-h-64 overflow-y-auto border border-slate-800 rounded-lg">
                <table class="w-full text-[10px] text-slate-300">
                    <thead class="sticky top-0 bg-slate-800 text-slate-400">
                        <tr>
                            <th class="px-1.5 py-1 text-left">#</th>
                            <th class="px-1.5 py-1">时间</th>
                            <th class="px-1.5 py-1">T_in</th>
                            <th class="px-1.5 py-1">RH_in</th>
                            <th class="px-1.5 py-1">CO₂</th>
                            <th class="px-1.5 py-1">PM2.5</th>
                            <th class="px-1.5 py-1">ΔP</th>
                            <th class="px-1.5 py-1">PMV</th>
                            <th class="px-1.5 py-1">PPD</th>
                            <th class="px-1.5 py-1">T_out</th>
                            <th class="px-1.5 py-1">ACH</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${displaySnaps.map((s, i) => {
                            let h = Math.floor(s.simHour);
                            let m = Math.floor((s.simHour - h) * 60);
                            let timeStr = 'D' + s.simDay + ' ' + String(h).padStart(2,'0') + ':' + String(m).padStart(2,'0');
                            let rowBg = i % 2 === 0 ? 'bg-slate-900/50' : '';
                            return `<tr class="${rowBg} hover:bg-slate-800/50">
                                <td class="px-1.5 py-0.5 text-slate-500">${i+1}</td>
                                <td class="px-1.5 py-0.5 font-mono text-slate-300">${timeStr}</td>
                                <td class="px-1.5 py-0.5 text-amber-400">${s.indoorTemp.toFixed(1)}</td>
                                <td class="px-1.5 py-0.5 text-blue-400">${s.indoorHumidity.toFixed(0)}</td>
                                <td class="px-1.5 py-0.5 ${s.indoorCO2>1000?'text-red-400':'text-green-400'}">${s.indoorCO2}</td>
                                <td class="px-1.5 py-0.5 text-emerald-400">${s.indoorPM25.toFixed(0)}</td>
                                <td class="px-1.5 py-0.5 text-slate-300">${s.indoorPressure.toFixed(1)}</td>
                                <td class="px-1.5 py-0.5 ${Math.abs(s.PMV)>1.5?'text-red-400':'text-yellow-400'}">${s.PMV.toFixed(1)}</td>
                                <td class="px-1.5 py-0.5 text-slate-400">${s.PPD.toFixed(0)}%</td>
                                <td class="px-1.5 py-0.5 text-amber-300">${s.outdoorTemp.toFixed(1)}</td>
                                <td class="px-1.5 py-0.5 text-cyan-400">${s.ACH.toFixed(2)}</td>
                            </tr>`;
                        }).join('')}
                    </tbody>
                </table>
            </div>`;

            return summaryHtml + tableHtml;
        }

        function avgStat(snaps, key) {
            if (snaps.length === 0) return 0;
            return snaps.reduce((a, s) => a + s[key], 0) / snaps.length;
        }

        function maxStat(snaps, key) {
            if (snaps.length === 0) return 0;
            return Math.max(...snaps.map(s => s[key]));
        }

        function minStat(snaps, key) {
            if (snaps.length === 0) return 0;
            return Math.min(...snaps.map(s => s[key]));
        }

        function closeRecordView() {
            document.getElementById('recordViewModal').classList.add('hidden');
            currentViewRecordingId = null;
        }

        function deleteCurrentRecording() {
            if (!currentViewRecordingId) return;
            deleteRecordingById(currentViewRecordingId);
            closeRecordView();
        }

        function deleteRecordingById(id) {
            if (!confirm('确认删除此录制？此操作不可恢复。')) return;
            allRecordings = allRecordings.filter(r => r.id !== id);
            saveAllRecordings();
            refreshRecordingsList();
            if (currentViewRecordingId === id) closeRecordView();
        }

        function exportRecordingCSV() {
            let rec = allRecordings.find(r => r.id === currentViewRecordingId);
            if (!rec || rec.snapshots.length === 0) return;

            let headers = ['#', '模拟天数', '模拟时间', '室内温度(°C)', '室内湿度(%)', 'CO₂(ppm)',
                           'PM2.5(µg/m³)', '压差(Pa)', 'PMV', 'PPD(%)',
                           '室外温度(°C)', '室外湿度(%)', '室外PM2.5', '总进风(m³/h)', '总排风(m³/h)', 'ACH'];

            let rows = rec.snapshots.map((s, i) => {
                let h = Math.floor(s.simHour);
                let m = Math.floor((s.simHour - h) * 60);
                return [
                    i + 1, s.simDay, String(h).padStart(2,'0') + ':' + String(m).padStart(2,'0'),
                    s.indoorTemp, s.indoorHumidity, s.indoorCO2, s.indoorPM25,
                    s.indoorPressure, s.PMV, s.PPD,
                    s.outdoorTemp, s.outdoorHumidity, s.outdoorPM25,
                    s.totalInflow, s.totalOutflow, s.ACH
                ].join(',');
            });

            let csv = headers.join(',') + '\\n' + rows.join('\\n');
            let blob = new Blob(['\\uFEFF' + csv], { type: 'text/csv;charset=utf-8' });
            let url = URL.createObjectURL(blob);
            let a = document.createElement('a');
            a.href = url;
            a.download = 'IAQ_Recording_' + rec.id + '.csv';
            a.click();
            URL.revokeObjectURL(url);
        }

        // 初始化数据管理
        function initDataManagement() {
            loadAllRecordings();
            refreshSavedStatesList();
            refreshRecordingsList();
        }
'''

# Insert before window.onload = initFramework;
marker_c = '        window.onload = initFramework;'
if marker_c not in html:
    raise Exception("Marker C not found")
html = html.replace(marker_c, js_insert + '\n' + marker_c, 1)

# ============================================================
# Insert D: Call initDataManagement in initFramework
# ============================================================
marker_d = '            requestAnimationFrame(loop);\n        }'
init_call = '            initDataManagement();\n            requestAnimationFrame(loop);\n        }'
if marker_d not in html:
    raise Exception("Marker D not found")
html = html.replace(marker_d, init_call, 1)

# ============================================================
# Write result
# ============================================================
with open(dst, 'w', encoding='utf-8') as f:
    f.write(html)

print(f"OK: Written {len(html)} chars to {dst}")
print("All 4 insertions completed successfully.")
