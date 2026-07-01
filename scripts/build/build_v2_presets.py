#!/usr/bin/env python3
"""Phase 2+ REQ-18: 场景预设库 — 在 v2.0-alpha.html 中添加 8 个典型预设场景"""
import re

with open('web/v2-comfort/v2.0-alpha.html', 'r', encoding='utf-8') as f:
    html = f.read()

# ===== 1. 插入 PRESET_SCENES 数据 (放在 initDepositionGrid 函数之前) =====
preset_scenes_js = '''        // ==================== 场景预设库 (REQ-18) ====================
        const PRESET_SCENES = [
            {
                id: 'preset_wuhan_summer',
                name: '☀️ 武汉夏季书房',
                desc: '七月酷暑·空调+新风+循环扇全开',
                tags: ['高温', '高湿', '制冷'],
                month: 6, area: 15, height: 2.9,
                temp: 26.0, humid: 65, co2: 650,
                pm1: 8, pm2_5: 18, pm10: 22,
                pmv: 0.5, ppd: 10, met: 1.0, clo: 0.5,
                hour: 14, day: 1, pressure: 2.0,
                components: [
                    {id:"w1",type:"window",side:"top",posRatio:0.5,width:120,height:140,openAngle:10},
                    {id:"d1",type:"door",side:"left",posRatio:0.7,width:90,height:200,openAngle:5},
                    {id:"f1",type:"fan",x:355,y:300,angle:0,speed:3,mode:"in",oscillate:true,oscAngle:0,oscDir:1},
                    {id:"c1",type:"circulator",x:535,y:410,angle:180,speed:3,mode:"in",oscillate:true,oscAngle:0,oscDir:1},
                    {id:"fa1",type:"freshair",side:"right",posRatio:0.4,capacity:150},
                    {id:"h1",type:"human",x:445,y:350}
                ]
            },
            {
                id: 'preset_wuhan_winter',
                name: '❄️ 武汉冬季书房',
                desc: '一月严寒·紧闭门窗+新风加热送风',
                tags: ['低温', '干燥', '取暖'],
                month: 0, area: 15, height: 2.9,
                temp: 20.0, humid: 40, co2: 900,
                pm1: 15, pm2_5: 35, pm10: 45,
                pmv: -0.8, ppd: 19, met: 1.0, clo: 1.0,
                hour: 8, day: 1, pressure: 1.5,
                components: [
                    {id:"w1",type:"window",side:"top",posRatio:0.5,width:120,height:140,openAngle:5},
                    {id:"d1",type:"door",side:"left",posRatio:0.7,width:90,height:200,openAngle:0},
                    {id:"f2",type:"fan",x:355,y:300,angle:0,speed:0,mode:"in",oscillate:false,oscAngle:0,oscDir:1},
                    {id:"c2",type:"circulator",x:535,y:410,angle:180,speed:0,mode:"in",oscillate:false,oscAngle:0,oscDir:1},
                    {id:"fa1",type:"freshair",side:"right",posRatio:0.4,capacity:150},
                    {id:"h1",type:"human",x:445,y:350}
                ]
            },
            {
                id: 'preset_wuhan_meiyu',
                name: '🌧 武汉梅雨季书房',
                desc: '六月梅雨·高湿闷热·除湿+大风量通风',
                tags: ['极端高湿', '闷热', '除湿'],
                month: 5, area: 15, height: 2.9,
                temp: 28.0, humid: 85, co2: 750,
                pm1: 10, pm2_5: 25, pm10: 30,
                pmv: 2.1, ppd: 80, met: 1.0, clo: 0.5,
                hour: 16, day: 1, pressure: 3.0,
                components: [
                    {id:"w1",type:"window",side:"top",posRatio:0.5,width:120,height:140,openAngle:0},
                    {id:"d1",type:"door",side:"left",posRatio:0.7,width:90,height:200,openAngle:0},
                    {id:"f3",type:"fan",x:355,y:300,angle:0,speed:3,mode:"in",oscillate:true,oscAngle:0,oscDir:1},
                    {id:"c3",type:"circulator",x:535,y:410,angle:180,speed:3,mode:"in",oscillate:true,oscAngle:0,oscDir:1},
                    {id:"fa1",type:"freshair",side:"right",posRatio:0.4,capacity:200},
                    {id:"h1",type:"human",x:445,y:350}
                ]
            },
            {
                id: 'preset_wuhan_spring',
                name: '🌸 武汉春秋季书房',
                desc: '四月宜人·开窗自然通风·无设备',
                tags: ['舒适', '自然通风', '节能'],
                month: 3, area: 15, height: 2.9,
                temp: 21.0, humid: 55, co2: 500,
                pm1: 8, pm2_5: 20, pm10: 25,
                pmv: -0.2, ppd: 6, met: 1.0, clo: 0.7,
                hour: 10, day: 1, pressure: 0.0,
                components: [
                    {id:"w1",type:"window",side:"top",posRatio:0.5,width:120,height:140,openAngle:90},
                    {id:"d1",type:"door",side:"left",posRatio:0.7,width:90,height:200,openAngle:30},
                    {id:"h1",type:"human",x:445,y:350}
                ]
            },
            {
                id: 'preset_summer_bedroom',
                name: '🌙 夏季卧室夜间',
                desc: '睡眠模式·低代谢·微正压·静音通风',
                tags: ['睡眠', '低代谢', '安静'],
                month: 6, area: 12, height: 2.9,
                temp: 25.0, humid: 60, co2: 800,
                pm1: 6, pm2_5: 12, pm10: 15,
                pmv: -0.3, ppd: 7, met: 0.7, clo: 0.3,
                hour: 23, day: 1, pressure: 1.0,
                components: [
                    {id:"w1",type:"window",side:"top",posRatio:0.5,width:120,height:140,openAngle:0},
                    {id:"d1",type:"door",side:"left",posRatio:0.7,width:90,height:200,openAngle:0},
                    {id:"f4",type:"fan",x:355,y:300,angle:0,speed:1,mode:"in",oscillate:false,oscAngle:0,oscDir:1},
                    {id:"fa1",type:"freshair",side:"right",posRatio:0.4,capacity:100},
                    {id:"h1",type:"human",x:445,y:350}
                ]
            },
            {
                id: 'preset_overpressure_opt',
                name: '💨 新风机正压优化',
                desc: '高风量新风300m³/h·密封门窗·强力正压',
                tags: ['正压', '过滤', '密封'],
                month: 6, area: 15, height: 2.9,
                temp: 24.0, humid: 55, co2: 420,
                pm1: 5, pm2_5: 10, pm10: 15,
                pmv: 0.0, ppd: 5, met: 1.0, clo: 0.5,
                hour: 12, day: 1, pressure: 8.0,
                components: [
                    {id:"w1",type:"window",side:"top",posRatio:0.5,width:120,height:140,openAngle:0},
                    {id:"d1",type:"door",side:"left",posRatio:0.7,width:90,height:200,openAngle:0},
                    {id:"fa1",type:"freshair",side:"right",posRatio:0.4,capacity:300},
                    {id:"h1",type:"human",x:445,y:350}
                ]
            },
            {
                id: 'preset_purifier_circ',
                name: '🔄 净化器+循环扇',
                desc: '无新风·全靠循环扇混合净化·冬季封闭',
                tags: ['净化', '循环', '封闭'],
                month: 0, area: 15, height: 2.9,
                temp: 22.0, humid: 45, co2: 1000,
                pm1: 3, pm2_5: 8, pm10: 10,
                pmv: -0.1, ppd: 5, met: 1.0, clo: 1.0,
                hour: 10, day: 1, pressure: 0.0,
                components: [
                    {id:"w1",type:"window",side:"top",posRatio:0.5,width:120,height:140,openAngle:0},
                    {id:"d1",type:"door",side:"left",posRatio:0.7,width:90,height:200,openAngle:0},
                    {id:"c4",type:"circulator",x:535,y:410,angle:180,speed:3,mode:"in",oscillate:true,oscAngle:0,oscDir:1},
                    {id:"h1",type:"human",x:445,y:350}
                ]
            },
            {
                id: 'preset_pollution_crisis',
                name: '🚨 极端污染日',
                desc: '室外PM2.5爆表·全密封+新风MAX过滤',
                tags: ['污染', '警报', '过滤'],
                month: 0, area: 15, height: 2.9,
                temp: 21.0, humid: 50, co2: 700,
                pm1: 60, pm2_5: 150, pm10: 200,
                pmv: -0.5, ppd: 11, met: 1.0, clo: 1.0,
                hour: 12, day: 1, pressure: 10.0,
                components: [
                    {id:"w1",type:"window",side:"top",posRatio:0.5,width:120,height:140,openAngle:0},
                    {id:"d1",type:"door",side:"left",posRatio:0.7,width:90,height:200,openAngle:0},
                    {id:"fa1",type:"freshair",side:"right",posRatio:0.4,capacity:300},
                    {id:"h1",type:"human",x:445,y:350}
                ]
            }
        ];

        function loadPreset(presetId) {
            let preset = PRESET_SCENES.find(p => p.id === presetId);
            if (!preset) return;
            if (!confirm('确认加载预设场景「' + preset.name + '」？\\n' + preset.desc + '\\n\\n当前未保存的数据将丢失。')) return;

            // 构建完整状态
            let state = {
                currentMonthIdx: preset.month,
                roomArea: preset.area,
                roomHeight: preset.height,
                indoorPressure: preset.pressure,
                indoorPM2_5: preset.pm2_5,
                indoorPM1_0: preset.pm1,
                indoorPM10: preset.pm10,
                indoorTemp: preset.temp,
                indoorHumidity: preset.humid,
                indoorCO2: preset.co2,
                PMV: preset.pmv,
                PPD: preset.ppd,
                metabolicRate: preset.met,
                clothingInsulation: preset.clo,
                simHour: preset.hour,
                simDay: preset.day,
                timeSpeed: 1,
                simPaused: false,
                components: JSON.parse(JSON.stringify(preset.components))
            };
            applyFullState(state);

            // 反馈
            let sidebar = document.querySelector('aside .flex-1');
            let existing = document.getElementById('presetToast');
            if (existing) existing.remove();
            let toast = document.createElement('div');
            toast.id = 'presetToast';
            toast.className = 'mx-4 mb-2 p-2 rounded border border-emerald-500/30 bg-emerald-500/15 text-xs text-emerald-400 text-center font-bold animate-pulse';
            toast.innerText = '✅ 已加载预设: ' + preset.name;
            sidebar.insertBefore(toast, sidebar.firstChild);
            setTimeout(() => { let t = document.getElementById('presetToast'); if (t) t.remove(); }, 2000);
        }
'''

# Find the insertion point — right before initDepositionGrid
insert_point = 'function initDepositionGrid()'
html = html.replace(insert_point, preset_scenes_js + '\n' + insert_point)

# ===== 2. 插入预设库 UI (在 "4. 数据管理" 标题后, 保存输入框之前) =====
preset_ui_html = '''
                <!-- 场景预设库 -->
                <div class="space-y-1.5 mb-3">
                    <div class="flex items-center justify-between">
                        <span class="text-[10px] text-slate-400 font-semibold">🎬 场景预设库（一键加载）</span>
                        <span class="text-[9px] text-slate-600">REQ-18</span>
                    </div>
                    <div id="presetCards" class="grid grid-cols-2 gap-1">
                        <!-- 由 initPresets() 动态生成 -->
                    </div>
                </div>
'''

old_section_header = '''<h2 class="text-xs font-semibold text-slate-400 uppercase tracking-wider">4. 数据管理</h2>

                <!-- 保存模拟状态 -->'''

new_section_header = '''<h2 class="text-xs font-semibold text-slate-400 uppercase tracking-wider">4. 数据管理</h2>
                ''' + preset_ui_html + '''
                <!-- 保存模拟状态 -->'''

html = html.replace(old_section_header, new_section_header)

# ===== 3. 在 initDataManagement 中调用 initPresets =====
old_init = 'function initDataManagement() {\n            loadAllRecordings();\n            refreshSavedStatesList();\n            refreshRecordingsList();\n        }'
new_init = '''function initDataManagement() {
            loadAllRecordings();
            refreshSavedStatesList();
            refreshRecordingsList();
            initPresets();
        }

        function initPresets() {
            let container = document.getElementById('presetCards');
            if (!container) return;
            container.innerHTML = '';
            PRESET_SCENES.forEach(p => {
                let card = document.createElement('div');
                card.className = 'bg-slate-950 border border-slate-800 rounded-lg p-2 hover:border-slate-700 transition group cursor-pointer';
                card.title = p.desc;
                card.onclick = () => loadPreset(p.id);
                card.innerHTML = '<div class="text-[11px] font-bold text-cyan-300 truncate">' + p.name + '</div>' +
                    '<div class="text-[9px] text-slate-500 mt-0.5 truncate">' + p.desc.substring(0, 16) + '</div>' +
                    '<div class="flex flex-wrap gap-0.5 mt-1.5">' +
                        p.tags.map(t => '<span class="px-1 py-px text-[8px] rounded bg-slate-800 text-slate-400 border border-slate-700/50">' + t + '</span>').join('') +
                    '</div>' +
                    '<div class="mt-1.5 opacity-0 group-hover:opacity-100 transition text-[9px] text-emerald-400 text-center bg-emerald-500/10 rounded py-0.5">点击加载 →</div>';
                container.appendChild(card);
            });
        }'''

html = html.replace(old_init, new_init)

# Write back
with open('web/v2-comfort/v2.0-alpha.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("✅ Preset scenes inserted successfully")
print(f"   File size: {len(html)} bytes")
print(f"   Lines: {html.count(chr(10)) + 1}")

# Verify
assert 'PRESET_SCENES' in html, "Missing PRESET_SCENES"
assert 'function loadPreset' in html, "Missing loadPreset"
assert 'function initPresets' in html, "Missing initPresets"
assert 'presetCards' in html, "Missing presetCards container"
assert 'preset_wuhan_summer' in html, "Missing summer preset"
assert 'preset_pollution_crisis' in html, "Missing pollution preset"
print("✅ All assertions passed")
