# PRD — Phase 1：湿度 + 舒适度 MVP

> **文档版本**：v1.0  
> **创建日期**：2026-07-01  
> **文档状态**：已确认，待开发  
> **关联需求**：REQ-01（P0）、REQ-02（P0）、REQ-06（P1）  
> **开发周期**：2 周

---

## 1. 产品概述

### 1.1 背景

当前 Demo（`web/v1-demo/v1.0-demo.html`）已实现：
- Canvas 2D 渲染框架
- 粒子系统（PM2.5 可视化）
- 压差模型（正压/负压）
- 风扇射流锥角区分（循环扇 15° vs 普通风扇 45°）
- 武汉 12 个月气象数据

**核心缺口**：
- 有温度和 PM2.5，但**无湿度**
- **无 CO₂ 动态模拟**
- **无人体舒适度综合指标**（PMV/PPD）

这使得模拟还停留在"空气流动可视化"层面，尚未到达"环境评估工具"层面。

### 1.2 目标

Phase 1 完成后，Demo 升级为 **"室内环境综合评估平台 MVP"**：
- 用户能看到**温湿度联动**的粒子系统
- 用户能看到**PMV/PPD 舒适度评分**
- 用户能看到**CO₂ 浓度变化**
- 用户能基于这些数据做出**科学的设备选择决策**

### 1.3 成功指标

- [ ] 湿度模拟正确反映人体感知（不是简单显示百分比）
- [ ] PMV 计算符合 ISO 7730:2005 标准
- [ ] CO₂ 模拟能反映密闭房间浓度上升趋势
- [ ] HUD 仪表盘清晰展示 5 个关键指标（温度、湿度、PM2.5、CO₂、PMV）
- [ ] 性能：60 FPS（粒子数 ≤ 5000）

---

## 2. 用户故事（EARS 格式）

### 2.1 湿度动态模拟（REQ-01，P0）

**作为**用户，**我希望**在模拟中看到湿度动态变化，**以便**理解湿度对人体舒适度和污染物沉降的影响。

**验收标准**：
- [ ] **Given** 模拟运行，**When** 室内有湿源（人体/加湿器/开窗），**Then** 湿度粒子（蓝色）应从湿源位置向周围扩散
- [ ] **Given** 室内有干源（空调除湿/新风机），**When** 设备运行，**Then** 湿度应逐渐降低
- [ ] **Given** 室外湿度不同，**When** 开窗或新风机引入室外空气，**Then** 室内湿度应向室外湿度趋近
- [ ] **Given** 湿度 > 60%，**Then** 应显示"潮湿"警告（霉菌风险）
- [ ] **Given** 湿度 < 30%，**Then** 应显示"干燥"警告（静电风险）

**技术实现要点**：
- 湿度用**蓝色半透明粒子**表示（区别于 PM2.5 的灰色粒子）
- 湿度扩散遵循**热湿耦合方程**（参考 `papers/06-温度湿度对空气质量的影响.md`）
- 湿度对 PM2.5 沉降速率有影响（高湿度 → 颗粒物吸湿增长 → 沉降加速）

---

### 2.2 PMV/PPD 舒适度指标（REQ-02，P0）

**作为**用户，**我希望**看到基于 ISO 7730 标准的 PMV/PPD 舒适度评分，**以便**量化评估室内环境是否舒适。

**验收标准**：
- [ ] **Given** 模拟运行，**When** 用户输入 6 个参数（空气温度、MRT、风速、湿度、代谢率、服装热阻），**Then** 系统应实时计算 PMV 和 PPD
- [ ] **Given** PMV 计算结果，**Then** 应显示为 -3 到 +3 的区间（冷 → 热）
- [ ] **Given** PPD 计算结果，**Then** 应显示为 0% 到 100% 的百分比（不满意百分比）
- [ ] **Given** PMV 在 -0.5 到 +0.5 之间，**Then** 应显示"舒适"（绿色）
- [ ] **Given** PMV < -0.5 或 > +0.5，**Then** 应显示"不舒适"（黄色/红色）
- [ ] **Given** 用户未输入参数，**Then** 系统应使用默认值（代谢率 1.0 met = 静坐，服装热阻 0.5 clo = 夏季薄衣）

**技术实现要点**：
- PMV 计算公式参见 `papers/02-人体热舒适度评价体系.md` §2.1
- 需要**两个新控件**（侧边栏）：
  - 代谢率选择器（0.7 met = 睡眠，1.0 met = 静坐，1.3 met = 轻度办公，2.0 met = 中度活动）
  - 服装热阻输入框（0.5 clo = 夏季，1.0 clo = 春秋，1.5 clo = 冬季）
- PMV/PPD 计算结果应显示在 **HUD 仪表盘**（右上角）

---

### 2.3 CO₂ 动态模拟（REQ-06，P1）

**作为**用户，**我希望**看到 CO₂ 浓度动态变化，**以便**理解通风不足对人体认知的影响。

**验收标准**：
- [ ] **Given** 模拟运行，**When** 室内有人员（CO₂ 源），**Then** CO₂ 浓度应从 400 ppm（室外）逐渐上升
- [ ] **Given** CO₂ 浓度，**Then** 应以粒子颜色表示（400 ppm = 绿色，1000 ppm = 黄色，1500 ppm = 红色）
- [ ] **Given** 新风机运行，**When** 引入室外空气（400 ppm），**Then** 室内 CO₂ 浓度应下降
- [ ] **Given** CO₂ > 1000 ppm，**Then** 应显示"通风不足"警告（认知功能下降）
- [ ] **Given** CO₂ > 1500 ppm，**Then** 应显示"严重通风不足"警告（严重认知损害）

**技术实现要点**：
- CO₂ 用**绿色→黄色→红色粒子**表示（颜色映射参见 `papers/07-二氧化碳浓度对人体感受的影响.md` §2.2）
- CO₂ 上升速度公式：ΔCO₂ = (人数 × 18 L/h) / 房间体积 × Δt（参见 `papers/01-人体代谢率与发热量.md` §3.3）
- CO₂ 浓度应显示为 **HUD 仪表盘** 的一个新指标

---

### 2.4 HUD 仪表盘优化（优化项）

**作为**用户，**我希望**在 HUD 上看到所有关键指标，**以便**快速评估室内环境。

**验收标准**：
- [ ] **Given** 模拟运行，**Then** HUD 应显示以下 5 个指标：
  - 温度（°C）
  - 湿度（%RH）
  - PM2.5（μg/m³）
  - CO₂（ppm）
  - PMV（舒适度评分）
- [ ] **Given** 鼠标悬停在指标上，**Then** 应显示该指标的含义和推荐范围
- [ ] **Given** 指标超出推荐范围，**Then** 该指标应以红色高亮显示

**技术实现要点**：
- HUD 布局参见当前 Demo 的右上角
- 需要新增湿度、CO₂、PMV 三个指标的显示
- 推荐使用 **Tailwind CSS** 快速构建 HUD（当前 Demo 已使用）

---

## 3. 非功能需求

### 3.1 性能

| 指标 | 要求 | 测试方法 |
|------|------|---------|
| 帧率 | ≥ 60 FPS | Chrome DevTools Performance 面板 |
| 粒子总数 | ≤ 5000 | 控制台输出粒子数 |
| PMV 计算延迟 | < 16 ms | performance.now() 测量 |
| 内存占用 | < 200 MB | Chrome Task Manager |

### 3.2 兼容性

| 浏览器 | 最低版本 | 说明 |
|--------|---------|------|
| Chrome | 90+ | 主要测试环境 |
| Edge | 90+ | Chromium 内核，同 Chrome |
| Safari | 14+ | WebKit 内核，需测试 |
| Firefox | 88+ | Gecko 内核，需测试 |
| 移动端 | iOS Safari 14+，Android Chrome 90+ | 响应式适配（Phase 3 完成） |

### 3.3 代码质量

- 所有物理常数集中定义在 `PHYSICS` 常量对象中（参见 `AGENT.md` §4.1）
- 所有物理计算函数添加 JSDoc 注释
- 所有需求文档中的 EARS 语句在代码中添加注释引用

---

## 4. 技术方案

### 4.1 湿度模拟实现

**核心公式**（热湿耦合）：

```
湿度变化率 = 
  + 湿源释放速率（人体：40-80 g/h，加湿器：可设置）
  + 新风带入湿度（室外绝对湿度 × 新风量）
  - 除湿速率（空调/新风机）
  - 墙壁/窗户冷凝（当表面温度 < 露点温度）
```

**数据结构**：

```javascript
// 湿度粒子
{
  x: number,          // X 坐标 (m)
  y: number,          // Y 坐标 (m)
  vx: number,         // X 方向速度 (m/s)
  vy: number,         // Y 方向速度 (m/s)
  rh: number,         // 相对湿度 (%)
  life: number,       // 剩余寿命 (s)
  source: 'human' | 'humidifier' | 'outdoor' | 'ac'  // 来源
}

// 湿度场（网格化）
humidityField[x][y] = {
  rh: number,         // 相对湿度 (%)
  temp: number,       // 温度 (°C) — 用于计算绝对湿度
  dewPoint: number    // 露点温度 (°C)
}
```

**与现有代码的集成**：
- 在 `particles` 数组中添加湿度粒子（用 `type: 'humidity'` 区分）
- 在 `updateParticles()` 函数中添加湿度扩散逻辑
- 在 `drawParticles()` 函数中添加湿度粒子渲染（蓝色半透明）

---

### 4.2 PMV/PPD 计算实现

**核心公式**（ISO 7730:2005）：

参见 `papers/02-人体热舒适度评价体系.md` §2.1

**代码实现**：

```javascript
// PMV 计算函数（纯 JavaScript 实现）
function calculatePMV(M, W, I_cl, f_cl, t_a, t_r, t_cl, p_a, h_c, v) {
  // M = 代谢率 (W/m²)
  // W = 外部功 (W/m²)，通常设为 0
  // I_cl = 服装热阻 (m²·°C/W)
  // f_cl = 服装面积系数
  // t_a = 空气温度 (°C)
  // t_r = 平均辐射温度 (°C)
  // t_cl = 服装表面温度 (°C) — 需要迭代求解
  // p_a = 水蒸气分压 (Pa)
  // h_c = 对流换热系数 (W/(m²·°C))
  // v = 风速 (m/s)
  
  // ... Fanger 方程实现（参见 papers/02）...
  
  return PMV;  // -3 到 +3
}

function calculatePPD(PMV) {
  return 100 - 95 * Math.exp(-0.03353 * Math.pow(PMV, 4) - 0.2179 * Math.pow(PMV, 2));
}
```

**与现有代码的集成**：
- 在侧边栏添加**两个新控件**：
  - 代谢率选择器（下拉菜单）
  - 服装热阻滑块（0.0-2.0 clo）
- 在 `drawHUD()` 函数中添加 PMV/PPD 显示
- 在每帧更新时调用 `calculatePMV()` 和 `calculatePPD()`

---

### 4.3 CO₂ 模拟实现

**核心公式**：

参见 `papers/07-二氧化碳浓度对人体感受的影响.md` §3.1

**代码实现**：

```javascript
// CO₂ 浓度变化率 (ppm/s)
function calculateCO2Rate(n_people, V_room, Q_in, CO2_out, CO2_in) {
  const G = n_people * 0.018;  // CO₂ 释放速率 (m³/s)
  const ventilation = (Q_in / V_room) * (CO2_out - CO2_in);  // 通风稀释 (ppm/s)
  const delta = (G / V_room) * 1e6 + ventilation;  // 总变化率 (ppm/s)
  return delta;
}

// CO₂ 粒子
{
  x: number,
  y: number,
  co2: number,        // CO₂ 浓度 (ppm)
  color: string        // 颜色（绿色→黄色→红色）
}
```

**与现有代码的集成**：
- 在 `particles` 数组中添加 CO₂ 粒子（用 `type: 'co2'` 区分）
- 在 `updateParticles()` 函数中添加 CO₂ 浓度变化逻辑
- 在 `drawParticles()` 函数中添加 CO₂ 粒子渲染（颜色映射）
- 在 `drawHUD()` 函数中添加 CO₂ 浓度显示

---

## 5. 开发任务分解

### 5.1 任务列表

| 任务编号 | 任务名称 | 预估工时 | 依赖 | 状态 |
|---------|---------|---------|------|------|
| T1 | 创建 `web/v2-comfort/` 目录，复制 v1.0-demo.html 为 v2.0-alpha.html | 0.5d | 无 | 待开始 |
| T2 | 实现湿度粒子系统（数据结构 + 渲染） | 1d | T1 | 待开始 |
| T3 | 实现湿度扩散逻辑（热湿耦合） | 1d | T2 | 待开始 |
| T4 | 实现 PMV/PPD 计算函数（Fanger 方程） | 2d | T1 | 待开始 |
| T5 | 实现侧边栏控件（代谢率 + 服装热阻） | 1d | T4 | 待开始 |
| T6 | 实现 CO₂ 粒子系统（数据结构 + 渲染） | 1d | T1 | 待开始 |
| T7 | 实现 CO₂ 浓度变化逻辑 | 1d | T6 | 待开始 |
| T8 | 优化 HUD 仪表盘（新增湿度、CO₂、PMV） | 1d | T3, T5, T7 | 待开始 |
| T9 | 性能优化（粒子数控制、计算优化） | 1d | T8 | 待开始 |
| T10 | 测试与调试 | 1d | T9 | 待开始 |
| **合计** | | **10.5d** | | |

### 5.2 开发顺序

```
Day 1-2: T1 + T2 + T3 (湿度粒子系统)
Day 3-5: T4 + T5 (PMV/PPD 计算 + 控件)
Day 6-7: T6 + T7 (CO₂ 粒子系统)
Day 8: T8 (HUD 优化)
Day 9: T9 (性能优化)
Day 10: T10 (测试与调试)
```

---

## 6. 验收标准（Definition of Done）

- [ ] 所有 EARS 语句对应的功能已实现
- [ ] PMV 计算结果与 CBE Thermal Comfort Tool 对比，误差 < 5%
- [ ] CO₂ 上升速度与实际房间测量对比，误差 < 10%
- [ ] 湿度模拟能正确反映人体感知（不是简单显示百分比）
- [ ] HUD 仪表盘清晰展示 5 个关键指标
- [ ] 性能：60 FPS（粒子数 ≤ 5000）
- [ ] 代码已添加 JSDoc 注释
- [ ] `dev-logs/2026-07-XX-v2.0-release.md` 已创建
- [ ] `docs/changelog.md` 已更新
- [ ] `web/latest/` 已更新为 v2.0-alpha.html

---

## 7. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| PMV 计算复杂，迭代求解可能性能差 | 帧率下降 | 使用查表法或简化公式（参见 ASHRAE 55 简化版） |
| 湿度模拟需要绝对湿度 ↔ 相对湿度转换 | 开发延期 | 预先实现 `absoluteHumidity()` 和 `relativeHumidity()` 工具函数 |
| CO₂ 粒子与 PM2.5 粒子混淆 | 用户体验差 | 使用不同颜色和大小区分（CO₂ = 小绿色粒子，PM2.5 = 大灰色粒子） |
| 侧边栏空间不足 | UI 混乱 | 使用折叠面板或标签页组织控件 |

---

## 8. 附录：参考资料

1. **ISO 7730:2005** — Ergonomics of the thermal environment — Analytical determination and interpretation of thermal comfort using calculation of the PMV and PPD indices
2. **ASHRAE Standard 55-2017** — Thermal Environmental Conditions for Human Occupancy
3. **CBE Thermal Comfort Tool** — https://comfort.cbe.berkeley.edu/
4. **`papers/01-人体代谢率与发热量.md`** — 人体代谢率与发热量
5. **`papers/02-人体热舒适度评价体系.md`** — 人体热舒适度评价体系
6. **`papers/07-二氧化碳浓度对人体感受的影响.md`** — 二氧化碳浓度对人体感受的影响
7. **`papers/06-温度湿度对空气质量的影响.md`** — 温度湿度对空气质量的影响

---

> **下一步**：确认本 PRD 后，Agent 将开始 Phase 1 开发，并按照 `AGENT.md` §5.6 规则自动写入 `dev-logs/`。
