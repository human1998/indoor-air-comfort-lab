# v2.9 建议引擎扩展 + 交互增强

**日期**：2026-07-01
**工具**：WorkBuddy
**执行者**：AI Agent（齐活林 / 寇豆码 / 严过关）
**任务类型**：feature + refactor
**状态**：完成
**关联文件**：
- `web/latest/v2.0-alpha.html`（3891 → 4135 行，+244 行）

## 本次目标

合并推进两组剩余未完成项：
1. **建议引擎扩展**：多人 CO₂ 预测 + 室外气象开窗建议 + CO₂ 历史趋势
2. **交互增强**：循环扇摇头周期滑块 + 参数统一常量区

## 已做变动

### 组1：建议引擎扩展

**1.1 多人 CO₂ 累积预测**
- 新增 `numOccupants` 变量（1-8），侧边栏滑块
- CO₂ 生成、人体热量、湿源全部乘以 `numOccupants`
- 新增建议规则：人数 ≥ 4 且 CO₂ > 800 → 预测超标时间

**1.2 室外气象开窗建议**
- 规则A：室外 PM2.5 < 35 + 温度 18-28°C + CO₂ > 800 + TVOC < 500 → 建议开窗
- 规则B：室外 PM2.5 > 75 或温度极端 → 建议关窗用新风
- 规则C：有开窗且室外 PM2.5 > 50 → 警告污染渗入

**1.3 CO₂ 历史趋势分析**
- 新增 `co2History` 数组（60 秒滑动窗口）
- 新增 `getCO2Trend()` 函数（30 秒窗口 ppm/min）
- 3 条趋势规则：>200 danger / >80 warning / <-50 info

### 组2：交互增强

**2.1 摇头周期滑块**
- 新增 `circulatorOscPeriod`（循环扇 360° 一圈时间）+ `fanOscPeriod`（风扇 ±45° 往返周期）
- 侧边栏滑块 5-60s，全局生效
- 替换硬编码 oscSpeed：`360 / circulatorOscPeriod` 和 `90 / fanOscPeriod`

**2.2 参数统一常量区**
- 新增 `const C` 对象：CO₂/湿度/温度/PM2.5/TVOC 全部阈值
- 遍历 stepSimulation、updateHUD、calculateFreshnessIndex、calculateComfortScore、evaluateSuggestions、粒子系统、热力图全面替换

### BugFix（QA 发现，已修复）
- Bug#1：规则A温度 22-26 → 18-28（TEMP_OPEN_WINDOW_MIN/MAX）
- Bug#2：规则B 5/35 硬编码 → C.TEMP_EXTREME_LOW/HIGH
- Bug#3：规则C PM2.5 35 → 50（PM25_OPEN_WINDOW_MAX）
- Bug#4：粒子公式 60/600 → C.HUM_HIGH_THRESHOLD/CO2_GOOD

## 文件级变动清单

| 文件 | 动作 | 说明 |
|------|------|------|
| `web/latest/v2.0-alpha.html` | 修改 | v2.8→v2.9: 3891→4135行, +244行 |

## 验证结果

- QA 一轮验证：5/6 项通过，3 个中低严重度 Bug
- BugFix 回归：4/4 修复通过，IS_PASS: TRUE
- 版本号 v2.9 三处更新（title/h1/meta comment）

## 给下一个 AI 工具的交接

- 当前核心文件：`web/latest/v2.0-alpha.html`
- 已完成：全部 P0/P1 需求（v2.0→v2.9 经过 7 次迭代）
- 不要重复做：PMV 已验证最优、常量区已统一、建议引擎含 CO₂ 趋势和开窗建议
- 下一步建议：多房间联动（REQ-21）、在线天气 API 接入、循环扇位置优化建议
- 风险：多人 CO₂ 预测基于固定代谢率，未考虑人员差异
