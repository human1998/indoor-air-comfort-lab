# 开发日志：模拟数据保存/加载 + 手动录制

**日期**：2026-07-01  
**版本**：v2.0-alpha（增强）  
**关联需求**：REQ-05（历史数据管理）、REQ-16（建议引擎附属记录需求）

---

## 概述

新增两大数据管理功能，使得模拟从"一次性运行"升级为"可持续研究"：用户可保存/恢复完整模拟状态，也可在操作后启动录制采集全指标时间序列。

---

## Feature 4：模拟状态保存/加载

### 需求背景
用户设置了复杂的房间参数、时间、组件配置后，希望保存该场景以便后续复用，无需每次重新配置。

### 实现方案

**存储层**：`localStorage`，key=`iaq_sim_saves`，存储 JSON 数组。

**序列化范围**（完整状态快照）：
```
currentMonthIdx, roomArea, roomHeight,
indoorPressure, indoorPM25, indoorTemp, indoorHumidity, indoorCO2,
PMV, PPD, metabolicRate, clothingInsulation,
simHour, simDay, timeSpeed, simPaused,
components[] (完整 array，含所有属性)
```

**UI 交互**：
- 侧边栏 Section 4「数据管理」，输入框 + 💾 保存按钮
- 未输入名称时自动生成时间戳名称（如「模拟快照 2026-07-01 10:06」）
- 下拉列表显示所有已保存状态（名称 + 模拟天数+时间）
- 📂 加载按钮 + 🗑 删除按钮（未选中时置灰禁用）
- 上限 20 条，超出自动覆盖最早记录

**加载恢复流程**：
1. 反序列化所有全局变量
2. 恢复 `components` 数组
3. 重新计算 Canvas 尺寸（`updateCanvasDimensions()`）
4. 同步环境指标 UI（`syncEnvironmentMetrics()`）
5. 更新时间显示（`updateTimeDisplay()`）
6. 更新速度按钮状态（`updateSpeedButtons()`）
7. 清理粒子库、检视面板

### 关键函数
| 函数 | 职责 |
|------|------|
| `collectFullState()` | 序列化当前全部模拟状态 |
| `applyFullState(state)` | 反序列化并恢复模拟状态 |
| `getAllSavedStates()` | 从 localStorage 读取保存列表 |
| `saveSavedStates(list)` | 写入 localStorage（含上限控制） |
| `saveSimulation()` | 用户触发保存 |
| `loadSimulation()` | 用户触发加载（含确认弹窗） |
| `deleteSavedState()` | 删除指定保存 |
| `refreshSavedStatesList()` | 刷新下拉列表选项 |
| `onSavedStateSelected()` | 下拉选择变化 → 控制按钮启用/禁用状态 |

---

## Feature 5：手动录制系统

### 需求背景
用户改变某个参数（如打开窗户、启动风扇）后，希望记录接下来一段时间内所有环境指标的变化曲线。

### 实现方案

**存储层**：`localStorage`，key=`iaq_sim_recordings`，存储 JSON 数组，上限 30 条。

**录制数据结构**：
```json
{
  "id": "rec_...",
  "startTime": 1719800000000,
  "endTime": 1719800030000,
  "simStartHour": 8.5,
  "simStartDay": 1,
  "simEndHour": 12.0,
  "simEndDay": 1,
  "snapshots": [
    {
      "t": 1719800000000,
      "simHour": 8.5, "simDay": 1,
      "indoorTemp": 25.3, "indoorHumidity": 62.0,
      "indoorCO2": 850, "indoorPM25": 35.0,
      "indoorPressure": 0.5, "PMV": 0.3, "PPD": 8.0,
      "outdoorTemp": 30.2, "outdoorHumidity": 75.0,
      "outdoorPM25": 45.0,
      "totalInflow": 120, "totalOutflow": 100,
      "ACH": 0.8, "occupants": 1, "volume": 75
    }
  ]
}
```

**采样指标（17 项）**：
- 室内：温度、湿度、CO₂、PM2.5、压差、PMV、PPD
- 室外：温度、湿度、PM2.5
- 系统：总进风量、总排风量、换气次数 ACH、人员数量、房间体积

**采样间隔**：可配置 1s / 2s（默认）/ 5s / 10s

**数据查看（弹窗）**：
- 5 列摘要统计：平均温度、平均湿度、CO₂峰值、平均 PMV/PPD、压差范围，含首尾趋势指示（↑/↓/→）
- 11 列详细数据表：序号、模拟时间、T_in、RH_in、CO₂、PM2.5、ΔP、PMV、PPD、T_out、ACH
- 超 50 采样点时自动均匀抽样展示 50 行
- 颜色编码：CO₂ > 1000ppm 红色、PMV > |1.5| 红色

**CSV 导出**：
- BOM UTF-8 编码（Excel 兼容）
- 16 列表头，中文列名
- 文件名格式：`IAQ_Recording_{id}.csv`

**UI 交互**：
- 侧边栏「📊 数据录制」区块
- 🔴 开始录制 / ⏹ 停止录制 按钮
- 录制中：显示已采样数 + 持续时间 + 时段覆盖
- 录制列表：可滚动，hover 显示删除按钮，点击打开详细弹窗
- 弹窗内：📥 导出 CSV + 🗑 删除此录制

### 关键函数
| 函数 | 职责 |
|------|------|
| `toggleRecording()` | 启动/停止录制切换 |
| `startRecording()` | 初始化录制对象，启动定时器，采集首个采样点 |
| `stopRecording()` | 停止定时器，采集末点，保存到 localStorage |
| `recordSnapshot()` | 采集当前所有指标为一个快照，更新实时状态 |
| `viewRecording(id)` | 打开弹窗展示录制摘要+表格 |
| `buildRecordingTable(rec)` | 构建录制数据的 HTML 展示 |
| `exportRecordingCSV()` | 导出当前查看的录制为 CSV 文件 |
| `deleteRecordingById(id)` | 删除指定录制 |
| `refreshRecordingsList()` | 刷新侧边栏录制列表 |
| `initDataManagement()` | 初始化：加载保存列表 + 录制列表 |
| `loadAllRecordings()` / `saveAllRecordings()` | localStorage 读写封装 |

### 辅助统计函数
| 函数 | 职责 |
|------|------|
| `avgStat(snaps, key)` | 计算指定指标的平均值 |
| `maxStat(snaps, key)` | 计算指定指标的最大值 |
| `minStat(snaps, key)` | 计算指定指标的最小值 |
| `round2(v)` | 四舍五入到 2 位小数 |

---

## 技术决策记录

| 决策 | 选项 | 选择 | 理由 |
|------|------|------|------|
| 存储方案 | localStorage / IndexedDB / 后端 | localStorage | 单文件无需服务端，数据量小（<5MB） |
| 保存上限 | 20 条 | ✅ | 每条约 10KB，总计约 200KB |
| 录制上限 | 30 条 | ✅ | 每条约 5-50KB，总计约 1.5MB |
| 录制采样间隔 | 1s/2s/5s/10s 可配置 | ✅ | 平衡精度与存储 |
| CSV 编码 | UTF-8 BOM | ✅ | Excel 直接打开不乱码 |
| 弹窗中超多数据处理 | 均匀抽样 50 行 | ✅ | 避免 DOM 过大卡顿 |

---

## 影响评估

- **文件大小**：78KB → 108KB（+38%）
- **行数**：1358 → 1980（+46%）
- **新增 DOM 元素**：14 个
- **新增 JS 函数**：26 个（含辅助）
- **localStorage 新增 key**：2 个（`iaq_sim_saves`、`iaq_sim_recordings`）
- **向后兼容**：完全兼容，仅新增功能，不改变现有行为

---

## 待优化

- [ ] 录制数据可视化图表（折线图替代纯表格）
- [ ] 保存/录制数据对比功能（加载两个录制并行查看）
- [ ] 录制时自动标注用户操作（"开窗"、"启动风扇"等事件标记）
- [ ] IndexedDB 迁移（当数据量增大时）
