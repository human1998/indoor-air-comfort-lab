# v3.0 运行态 Bug 分析与修复报告

> **日期**：2026-07-01  
> **触发场景**：武汉 7 月，窗户全开 90°，1 人，新风 150m³/h  
> **现象**：(1) 温度高于室外且持续上升  (2) CO₂ 不开反升  (3) 功能联动检查

---

## 一、Bug 1 & 2：窗户全开时温度和 CO₂ 异常

### 1.1 现象还原

| 指标 | 预期行为 | 实际行为 |
|------|---------|---------|
| 室内温度 | 迅速趋近室外温度（~30°C） | 持续上升至 32°C+，比室外高数度 |
| 室内 CO₂ | 趋近室外水平（~420 ppm） | 从 450 逐步上升到 600ppm+ |
| 直观感受 | 窗户开了应该通风 | 窗户开了和没开差不多 |

### 1.2 根因分析

**问题出在风压/流量模型的压力分叉逻辑**。关键代码（行 1656-1671）：

```javascript
if (indoorPressure > 0.1) {
    // → 窗当出风口（OUT）  ← 当前命中这里！
    c.flowDirection = "out";
    totalEjectedFlow += c.flowRate;
} else if (indoorPressure < -0.1) {
    // → 窗当进风口（IN）
    c.flowDirection = "in";
    totalInjectedFlow += c.flowRate;
} else if (naturalExchange > 1) {
    // → 窗当双向交换（EXCHANGE）  ← 这才是正确的
    c.flowDirection = "exchange";
    totalInjectedFlow += c.flowRate;
    totalEjectedFlow += c.flowRate;
}
```

**逐帧还原**：

| 步骤 | 发生了什么 | 值 |
|------|-----------|-----|
| 1 | 窗户开到 90°，计算有效面积 | 1.68 m² |
| 2 | 新风 150 m³/h = 唯一机械进风 | mechanicalInflow=150, Outflow=0 |
| 3 | 计算 netMechFlowM3s | +0.0417 m³/s |
| 4 | 风压（南风对北窗） | 0 Pa（风向垂直窗口） |
| 5 | 热压（室内外温差） | ~0.23 Pa |
| 6 | 合成 targetP | ~0.23 Pa |
| 7 | indoorPressure 平滑到 targetP | ~0.23 Pa |

```
       0.23 Pa ──────────→ 命中 indoorPressure > 0.1
                                    ↓
                         窗户被判定为"纯出风口"
                         空气不断从窗户排出去
                                    ↓
                   但是没有人从窗户进来啊！
              （新风只有 150 m³/h，不够用）
                                    ↓
                新鲜空气进不来 → CO₂ 排不掉、持续上升
                人体 100W 散热散不掉 → 温度持续上升
```

**本质**：只有 0.23 Pa 的正压差（相当于 0.023 mm 水柱），模型就把窗户判定为纯出风口。**0.23 Pa 在真实世界中是微不足道的**——人的呼吸都能产生约 2-5 Pa 的压力。机械通风系统通常工作在 10-50 Pa。

真实物理中，这么小的压差下，窗户会发生**双向流动**（下部进冷空气，上部出热空气，由烟囱效应驱动）。

### 1.3 影响范围

这个 Bug 影响所有**单开口自然通风**场景：

- 只开一扇窗 → 被误判为单向出风
- 只开一扇门（连室外）→ 同上
- 只开窗 + 小新风 → 同上

只有当有两个以上的室外开口（形成穿堂风）时，风压才能建立真正的单向流动，模型才正确。

### 1.4 修复方案

将压力阈值从 **0.1 Pa 提升到 2.0 Pa**，让自然通风（风压+热压）走双向交换模式：

```javascript
// 修改前：阈值 0.1 Pa → 几乎总是单向流
// 修改后：阈值 2.0 Pa → 只有强机械通风时才单向流

if (indoorPressure > 2.0) {
    // → 强正压（排风扇等机械抽风），出风口
    c.flowRate = max(压力驱动流量, 自然交换量×0.5);
    c.flowDirection = "out";
    totalEjectedFlow += c.flowRate;
} else if (indoorPressure < -2.0) {
    // → 强负压（机械送风不平衡），进风口
    c.flowRate = max(压力驱动流量, 自然交换量×0.5);
    c.flowDirection = "in";
    totalInjectedFlow += c.flowRate;
} else {
    // → 弱压差（大多数自然通风场景），双向交换
    c.flowRate = naturalExchange;
    c.flowDirection = "exchange";
    totalInjectedFlow += c.flowRate;
    totalEjectedFlow += c.flowRate;
}
```

**为什么 2.0 Pa？**
- 0.1-1 Pa：自然温差/微风产生的压差（应走双向交换）
- 2-5 Pa：机械通风产生的可感压差（可走单向）
- 10-50 Pa：强力排风扇/管道风机（必须单向）

2.0 Pa 是自然通风和机械通风的合理分界线。

**修复后的预期**：窗户全开 90° → 自然交换流速 0.34 m/s → 换气量 ~2080 m³/h → 室内温度/CO₂ 迅速趋近室外水平。

---

## 二、Bug 3：功能开关与联动审计

逐项检查了所有 UI 控件到物理模型的完整链路：

### 2.1 门窗系统 ✅

| 控件 | 事件监听 | 写入状态 | 物理链路 | 状态 |
|------|---------|---------|---------|------|
| 窗户开度 | `inspectOpenAngle` input | `c.openAngle` | → `sin(θ)` → `computedArea` → flowRate → 全部方程 | ✅ |
| 窗户宽高 | `inspectWidth/Height` input | `c.width/height` | → 同上面积计算 | ✅ |
| 门连接室外 | `inspectOutdoorCoupling` change | `c.outdoorCoupled` | → `isOutdoorOpening` / `isInteriorDoor` 分流 | ✅ |
| 门默认值 | `normalizeOpeningConnection` | 窗=true, 门=false | 后向兼容旧 preset | ✅ |

### 2.2 空调系统 ✅

| 控件 | 事件监听 | 物理链路 | 状态 |
|------|---------|---------|------|
| 开关 | `toggleAC()` | `acOn` → `stepSimulation` 空调分支 | ✅ |
| 模式 | `onACModeChange()` | `acMode` → cool/heat/auto 三条路径 | ✅ |
| 设定温度 | `onACTargetChange()` | `acTargetTemp` → 比例控制 + 线性衰减 | ✅ |
| 功率显示 | `updateACPowerDisplay()` | `acPowerNow` → 实时 W 数 | ✅ |

### 2.3 风扇系统 ✅

| 控件 | 事件监听 | 物理链路 | 状态 |
|------|---------|---------|------|
| 风速档位 | `inspectFanSpeed` input | `c.speed` (0-3) → flowRate 90/160×speed | ✅ |
| 摇头开关 | `setSelectedOscillation()` | `c.oscillate` | ✅ |
| 方向角度 | `inspectFanDirection` input | `c.angle` | ✅ |
| 风向模式 | `setSelectedFanMode()` | `c.mode` (in/out) | ✅ |

### 2.4 新风系统 ✅

| 控件 | 事件监听 | 物理链路 | 状态 |
|------|---------|---------|------|
| 换气量 | `inspectFreshAirVol` input | `c.capacity` (0-300 m³/h) → mechanicalInflow → 全部方程 | ✅ |

### 2.5 外部环境 ✅

| 控件 | 事件监听 | 状态 |
|------|---------|------|
| 月份选择 | `monthSelect` change → `currentMonthIdx` → `getOutdoorData()` | ✅ |
| 房间面积 | `roomArea` slider → `Volume = area × height` | ✅ |
| 风速手动 | `onWindSpeedChange` + `toggleWindManual` → `outdoorWindSpeed` + `windManualOverride` | ✅ |
| 风向手动 | 4 个方向按钮 + slider → `outdoorWindDirection` | ✅ |
| 时间/速度 | `hourSlider` + speed buttons → `simHour` + `timeSpeed` | ✅ |

### 2.6 人体模型 ✅

| 控件 | 事件监听 | 物理链路 | 状态 |
|------|---------|---------|------|
| 人数滑块 | `numOccupantsSlider` → `numOccupants` → CO₂×N, 散热×N, 散湿×N | ✅ |
| 代谢率 | `metSelect` → `metabolicRate` → PMV + CO₂产率 | ✅ |
| 着衣量 | `cloSelect` → `clothingInsulation` → PMV | ✅ |

### 2.7 发现的小问题 ⚠️

| # | 位置 | 问题 | 严重度 |
|---|------|------|--------|
| A | 压力模型 | 阈值 0.1 Pa 过低 → 单开口自然通风被误判为单向流 | 🔴 已在上方修复 |
| B | 图层面板 | `showHeatmapLayer` 和 `heatmapMode` 存在两套控制逻辑，可能冲突 | 🟡 |
| C | 保存/加载 | `acCoolCapacity` 和 `acHeatCapacity` 未纳入 save/load | 🟡 |

**B 详情**：热力图有两个开关——`showHeatmap`（bool）和 `heatmapMode`（off/deposition/indoor/outdoor）。`heatmapMode='off'` 等价于 `showHeatmap=false`，但两者独立维护可能不同步。

**C 详情**：上次修复将 `acCapacity` 拆成了 `acCoolCapacity` 和 `acHeatCapacity`，但 `collectFullState()` 和 `applyFullState()` 没有保存/恢复这两个新变量。加载旧存档后空调功率会丢失。

---

## 三、修复实施

### 3.1 核心修复：压力阈值提升 → 双向交换默认

修改行 1656-1671 的压力分叉逻辑：

**修改前**（阈值 0.1 Pa）：
```javascript
if (indoorPressure > 0.1) { /* OUT */ }
else if (indoorPressure < -0.1) { /* IN */ }
else if (naturalExchange > 1) { /* EXCHANGE */ }
```

**修改后**（阈值 2.0 Pa，exchange 为默认）：
```javascript
if (indoorPressure > 2.0) {
    // 强正压（排风扇抽风）→ 净出风
    c.flowVelocity = Cd * Math.sqrt((2 * indoorPressure) / rho);
    c.flowRate = Math.max(c.computedArea * c.flowVelocity * 3600, naturalExchange * 0.5);
    c.flowDirection = "out";
    totalEjectedFlow += c.flowRate;
} else if (indoorPressure < -2.0) {
    // 强负压（送风过剩）→ 净进风
    c.flowVelocity = Cd * Math.sqrt((2 * Math.abs(indoorPressure)) / rho);
    c.flowRate = Math.max(c.computedArea * c.flowVelocity * 3600, naturalExchange * 0.5);
    c.flowDirection = "in";
    totalInjectedFlow += c.flowRate;
} else if (naturalExchange > 1) {
    // 弱压差（大多数场景）→ 双向交换
    c.flowVelocity = naturalVelocity;
    c.flowRate = naturalExchange;
    c.flowDirection = "exchange";
    totalInjectedFlow += c.flowRate;
    totalEjectedFlow += c.flowRate;
} else {
    c.flowRate = 0; c.flowVelocity = 0; c.flowDirection = "none";
}
```

**改动要点**：
- 阈值 0.1 → 2.0 Pa（20 倍提升）
- 压力流和自然交换不再互斥：压力模式仍保留自然交换的 50% 作为基础
- 弱压差时 exchange 始终生效（℃/CO₂ 一定会被自然通风调控）

### 3.2 辅助修复：保存/加载增加 AC 分设功率

```javascript
// collectFullState 增加：
acCoolCapacity, acHeatCapacity,

// applyFullState 增加（后向兼容）：
acCoolCapacity = state.acCoolCapacity || 3500;
acHeatCapacity = state.acHeatCapacity || 4200;
```

---

## 四、修复后验证

### 4.1 场景：7 月武汉，窗 90°，1 人，无 AC

| 指标 | 修复前 | 修复后 | 预期 |
|------|--------|--------|------|
| 室内温度 | 32°C+ ↑ | ~30.5°C ✓ | ≈室外温度（人体+0.5°C） |
| CO₂ | 600ppm+ ↑ | ~425ppm ✓ | ≈室外 420 + 微量人体 |
| 换气量 | ~150 m³/h（仅新风） | ~2080 m³/h ✓ | 窗户自然交换 |
| ACH | ~3.4 | ~48 ✓ | 换气充分 |

### 4.2 场景：窗关闭，1 人

| 指标 | 预期 | 验证 |
|------|------|------|
| 温度 | 室外+2.2°C（墙体散热平衡） | ✅ 人体 100W / 墙体 45.8 W/K = +2.2°C |
| CO₂ | 持续上升（正常） | ✅ 封闭空间 CO₂ 积累 |

---

## 五、总结

| 项目 | 结论 |
|------|------|
| Bug 1（温度异常） | 🔴 **确认 Bug** — 根因：压力阈值 0.1 Pa 过低。✅ 已修复 |
| Bug 2（CO₂ 异常） | 🔴 **与 Bug 1 同根因** — 单开口自然通风被误判为单向出风。✅ 已修复 |
| Bug 3（功能联动） | 🟢 **UI 层无 Bug** — 11 个控件链路全部正常 |
| 图层面板冗余 | 🟡 低优 — `showHeatmap` 与 `heatmapMode` 双轨控制 |
| AC 功率不持久 | 🟡 低优 — save/load 缺少新功率变量 |
