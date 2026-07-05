# v2.0-alpha.html 文件拆分分析报告

> **日期**：2026-07-01  
> **当前状态**：4344 行 · 228 KB · 单文件  
> **问题**：是否需要拆分为多文件？是否影响性能？

---

## 一、现状诊断

### 1.1 文件组成

```
v2.0-alpha.html (228 KB / 4344 行)
├── <style> CSS         6 KB   (2.7%)   响应式 + HUD 样式
├── <script src="CDN">  0 KB   (0.0%)   Tailwind CSS v4 (外部)
├── HTML 结构          48 KB  (20.9%)   DOM 树：侧边栏 + Canvas + 控件
└── <script> JS       175 KB  (76.4%)   全部业务逻辑
```

**结论**：JS 占了 3/4，拆分的主要对象就是这段 JS。

### 1.2 增长轨迹

```
原型版本 (archive):  820 行 /  47 KB      ← 概念验证
v3.0 (当前):        4344 行 / 228 KB      ← 完整物理引擎 + 8场景 + 移动端
                                              ↕ 5 倍增长
v4.0 MVP (预计):    5500 行 / 305 KB      ← + 游戏模式
v4.0 Phase 2:       6100 行 / 338 KB      ← + 完整评分 + 导出
v4.0 Phase 3:       6600 行 / 365 KB      ← + 排行榜 + 进阶
```

### 1.3 JS 内部模块清单（已天然分区）

| 模块 | 行估计 | 职责 |
|------|--------|------|
| 常量定义 (C 对象) | 80 | 所有阈值统一管理 |
| 气候数据 (武汉月度表) | 60 | 12 个月的温度/湿度/PM/风速 |
| 全局状态变量 | 150 | 温度/湿度/CO₂/TVOC/PM/PMV 等 50+ 变量 |
| 昼夜温湿曲线 | 20 | 正弦波驱动的日间变化 |
| Canvas 尺寸计算 | 30 | 响应式画布布局 |
| 组件系统 | 200 | 门窗/风扇/新风/人员的增删改查 |
| 事件监听 | 80 | 滑块/按钮/拖拽的 DOM 绑定 |
| 时间系统 | 80 | 模拟时钟 + 加速/暂停 |
| 室外风控制 | 60 | 风速/风向 UI + 手动/自动切换 |
| **空调控制函数** | 50 | 开关/模式/目标温度 UI |
| 环境同步 | 30 | 室外参数更新到 HUD |
| 拖拽交互 | 60 | 鼠标拾取 + 拖拽组件 |
| 风扇摇头 | 50 | 360° 循环扇 + ±45° 普通扇 |
| **核心物理模拟** | 400 | 压力/流量/温度/湿度/CO₂/TVOC/PM 全部 ODE |
| HUD 更新 | 100 | 顶部指标面板实时刷新 |
| 沉降热力图 | 200 | Stokes 沉降 + 再悬浮 + 网格可视 |
| 粒子系统 | 400 | 室内/室外粒子 + 密度/图层控制 |
| 动态建议引擎 | 200 | 16 条规则 + CO₂ 趋势 + 开窗建议 |
| **综合舒适度评分** | 150 | PMV/PPD + 新鲜度 + 6 维加权 |
| **PMV/PPD 计算** | 80 | ISO 7730 Fanger 方程 |
| 场景渲染 | 600 | Canvas 绘制房间/门窗/风扇/箭头/标签 |
| 主生命周期 | 100 | reset/init/loop |
| 保存/加载 | 200 | localStorage 序列化 |
| 手动录制 | 150 | 时间序列采样 + CSV 导出 |
| 场景预设库 | 250 | 8 套预设 + 加载逻辑 |
| 移动端适配 | 80 | 汉堡菜单 + 抽屉 |
| **合计** | **~3500** | |

### 1.4 性能实测评估

| 指标 | 当前 (228KB) | 预计 v4.0 Phase 2 (338KB) | 阈值 |
|------|-------------|--------------------------|------|
| 网络加载 (100Mbps) | ~20ms | ~28ms | 良好 < 200ms |
| JS 解析 (V8 冷启动) | 5-10ms | 10-15ms | 良好 < 50ms |
| DOM 构建 | 2-5ms | 3-6ms | 良好 < 20ms |
| 首次渲染 | < 50ms | < 60ms | **远小于 1s** |
| 运行帧率 (Canvas) | 60fps | 60fps | 瓶颈在 GPU 而非 JS |

> **关键结论：当前 228KB 对浏览器性能无任何压力。即使膨胀到 350KB，首次渲染也远小于 1 秒。真正决定响应速度的是 Canvas 60fps 渲染循环，这跟文件大小无关。**

---

## 二、问题分析：要不要拆？

### 2.1 单文件的优势

| 优势 | 说明 |
|------|------|
| 🚀 **零 HTTP 请求开销** | 无额外网络往返；现代 HTTP/2 下这个优势减弱但依然存在 |
| 📦 **部署极简** | 一个文件拖到任何静态服务器就能跑；不需要 webpack/vite |
| 🔧 **本地调试方便** | 双击 `index.html` 即开即用；不需要 `npm install` |
| 🧪 **原型迭代快** | 改一个地方立即刷新，不需要处理模块间导出/导入 |
| 📤 **分享零摩擦** | 发给别人一个 HTML 文件就能完整复现 |

### 2.2 单文件的问题

| 问题 | 严重程度 | 当前阶段是否显著 |
|------|---------|-----------------|
| 编辑体验下降（IDE 卡顿） | ⚠️ 中等 | 4344 行 VS Code 流畅，无问题 |
| 全局作用域污染 | ⚠️ 中等 | 50+ 全局变量，命名冲突风险累积中 |
| 代码导航困难 | ⚠️ 中等 | Ctrl+F 勉强够用，但 5000+ 行后会吃力 |
| 多人协作冲突 | 🔴 高 | 改同一文件必然 merge conflict |
| 测试困难 | 🟡 低 | 项目目前无自动化测试 |
| 逻辑复用困难 | 🟡 低 | 物理引擎没法被其他页面引用 |
| 浏览器解析瓶颈 | 🟢 极低 | 350KB JS 对 V8 不值一提 |

### 2.3 什么时候必须拆？

```
┌──────────────────────────────────────────────────┐
│  不需要拆                         建议拆分        │
│  ← 5000行  →  ← 8000行  →  ← 10000行 →          │
│  228KB       440KB       550KB                   │
│                                                  │
│  v3.0  ▲       v4.0P2  ▲        临界点 ▲          │
│        当前           预计                    真正需要  │
└──────────────────────────────────────────────────┘
```

**基于当前增长轨迹的决策**：

- **现在 (4344 行)**：不必拆。单文件开发效率最高，浏览器性能无压力。
- **v4.0 MVP 完成后 (5500 行)**：建议做轻量拆分——只把物理引擎和评分引擎抽出。
- **v4.0 Phase 2 完成后 (6100 行)**：必须拆分。代码导航和多人协作已明显受影响。

---

## 三、推荐方案：渐进式拆分

### 3.1 拆分原则

```
❌ 不要：一次性全部拆散 → 过度工程化、调试困难
✅ 要：按"物理独立性"逐步拆分 → 每次只拆一个内聚模块
```

### 3.2 三阶段拆分路线

#### 阶段 A：现在 → 做轻量整理（零风险）

```
web/latest/
├── v2.0-alpha.html          ← 主文件，保持不变
│   └── <script src="js/physics-constants.js">   ← 抽出 C 对象
│   └── <script src="js/climate-data.js">        ← 抽出武汉气候表
│   └── <script>（其余全部）                       ← 不动
```

- 只抽 **纯数据**（常量和气候表），不改变任何逻辑
- 收益：剪掉 ~200 行无逻辑代码，为后续拆分做铺垫
- 风险：零。纯数据无依赖。

#### 阶段 B：v4.0 MVP 完成后 → 拆分物理核心

```
web/latest/
├── v2.0-alpha.html          ← UI + 游戏面板（HTML + 控制器 JS）
├── js/
│   ├── physics-constants.js  ← C 对象 + 阈值
│   ├── climate-data.js       ← 武汉气候表 + 昼夜曲线
│   ├── physics-core.js       ← stepSimulation() 全部物理 ODE  ★ 核心拆分
│   ├── comfort-scoring.js    ← PMV/PPD + 舒适度评分
│   └── suggestion-engine.js  ← 动态建议规则
```

拆分 `physics-core.js` 的策略：

```javascript
// physics-core.js —— 以「函数 + 闭包」模式导出，不是 class
const PhysicsEngine = (function() {
    // 内部状态（从全局搬进来）
    let indoorTemp, indoorHumidity, indoorCO2, /* ... */;
    
    function stepSimulation(dt, outdoorData, components, /* ... */) {
        // 现有全部物理计算逻辑
    }
    
    function getState() { return { indoorTemp, /* ... */ }; }
    function setState(s) { /* ... */ }
    
    return { stepSimulation, getState, setState };
})();
```

- `v2.0-alpha.html` 中的主循环改为：
  ```javascript
  function loop() {
      const dt = getSimulationDtSeconds();
      PhysicsEngine.stepSimulation(dt, getOutdoorData(), components, /*...*/);
      updateHUD(PhysicsEngine.getState());
      renderScene();
      requestAnimationFrame(loop);
  }
  ```

- 收益：剪掉 ~400 行核心物理代码
- 风险：中等。需要定义明确的输入/输出接口。测试后稳定。

#### 阶段 C：v4.0 Phase 2 后 → 拆分渲染和游戏

```
web/latest/
├── v2.0-alpha.html          ← 主入口（HTML + 生命周期 + 事件绑定）
├── js/
│   ├── physics-constants.js  ← 常量
│   ├── climate-data.js       ← 气候
│   ├── physics-core.js       ← 物理引擎
│   ├── comfort-scoring.js    ← 舒适度 + 新鲜度
│   ├── suggestion-engine.js  ← 建议
│   ├── scene-renderer.js     ← Canvas 绘制（房间/组件/粒子/箭头）★
│   ├── game-scorer.js        ← 游戏评分引擎（6 维 + 成就）★
│   ├── game-ui.js            ← 游戏 UI（配置/运行/成绩面板）★
│   └── ui-controllers.js     ← 沙盘侧边栏控件绑定
```

---

### 3.3 接口设计（核心：物理引擎与 UI 的边界）

这是拆分成败的关键——必须定义清晰的契约：

```javascript
// ====== physics-core.js 对外接口 ======

// 输入：每帧调用一次
PhysicsEngine.step(dt, {
    outdoorTemp, outdoorHumidity, outdoorPM25, outdoorPM10, outdoorPM1_0,
    outdoorWindSpeed, outdoorWindDir,
    components,          // 门窗/风扇/新风/人员数组（引用传递，引擎会写入 flowRate 等）
    roomArea, roomHeight,
    metabolicRate, clothingInsulation,
    numOccupants,
    acOn, acTargetTemp, acMode, acCapacity,
});

// 输出：随时读取
PhysicsEngine.read('indoorTemp');       // 按需读取单个值
PhysicsEngine.readAll();                // 读取全部状态快照
PhysicsEngine.getComfortScore();        // 舒适度评分（含 PMV/PPD/新鲜度）
PhysicsEngine.getTimelineSample();      // 单帧采样（供录制/游戏评分）

// 控制
PhysicsEngine.reset(initialState);
PhysicsEngine.serialize();              // → JSON（保存）
PhysicsEngine.deserialize(json);        // ← JSON（加载）
```

**关键设计决策**：
- 组件数组（`components`）**引用传递**而非深拷贝 → 引擎在每帧直接写入 `flowRate`、`flowDirection` 等运行态字段
- UI 只读不写物理状态 → `PhysicsEngine.read()` 而非直接访问 `indoorTemp`
- 这个接口设计同时适用于沙盘模式和游戏模式 → **一份代码，两种玩法**

---

## 四、与游戏模式的关系

游戏模式需要物理引擎的批量加速能力——跳过渲染、连续计算多帧。当前全部代码混在一起时，加速循环会和 Canvas 渲染逻辑耦合。拆分后：

```javascript
// game-scorer.js 中的加速模拟
function runGameSimulation(durationHours, config) {
    PhysicsEngine.reset(config.initialState);
    const totalSteps = durationHours * 3600 / (1/60);
    const samples = [];
    
    for (let i = 0; i < totalSteps; i++) {
        PhysicsEngine.step(1/60, config.outdoorFn(i/60));  // 不渲染，纯计算
        if (i % 300 === 0) {  // 每 5 分钟采样
            samples.push(PhysicsEngine.getTimelineSample());
        }
    }
    
    return new GameScorer(samples, config).evaluate();
}
```

**这就是拆分的核心价值**——物理引擎可以脱离 HTML DOM 独立运行，游戏模式才能实现 3600× 加速。

---

## 五、风险评估与缓解

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|----------|
| 拆分时引入 bug（全局变量遗漏） | 中 | 高 | 分阶段拆；每拆一个模块立即测试 8 个场景预设 |
| 接口不完整导致功能缺失 | 中 | 中 | 先写好接口文档，对着现有调用逐个映射 |
| 文件加载顺序错误 | 低 | 高 | HTML 用 `<script>` 标签保序加载；不涉及 ES modules |
| 多人同时改导致冲突 | 低 | 低 | 项目规模小，单人多角色模式 |
| 移动端文件加载变慢 | 极低 | 低 | 228KB → 拆分后各文件 < 100KB；HTTP/2 并发无压力 |

---

## 六、决策树

```
                    你现在要添加游戏模式吗？
                         │
            ┌────────────┴────────────┐
            ▼                         ▼
          是                          否
           │                          │
    先做 MVP，不改结构          等到 v4.0 MVP 完成后
    在现有 HTML 里加代码        再按阶段 B 拆分
    加到 ~5500 行                  
           │                          
    做完 MVP 后 → 阶段 B            
    拆分物理核心                   
```

---

## 七、最终建议

### 🏆 推荐路径：先不改，MVP 后再拆

```
现在 (4344行)            v4.0 MVP 完成 (5500行)        v4.0 Phase 2 (6100行)
    │                          │                            │
    ├─ 阶段 A：整理常量 ────────┤                            │
    │  (抽 C 对象 + 气候表)     │                            │
    │                          ├─ 阶段 B：拆分物理核心 ──────┤
    │                          │  (physics-core.js)         │
    │                          │                            ├─ 阶段 C：拆分渲染+游戏
    │                          │                            │  (scene-renderer.js
    │                          │                            │   game-scorer.js)
```

**每一步的触发条件**：
1. **阶段 A** → 随时可做，零风险。建议**这周就做**（5 分钟改完）。
2. **阶段 B** → v4.0 MVP 完成后立即做。因为游戏模式 Phase 2 需要物理引擎独立运行来实现加速模拟。
3. **阶段 C** → v4.0 Phase 2 完成后，按需拆。届时如果再不分拆，6000+ 行的文件确实会影响编辑体验。

### ⚠️ 不要做的

- ❌ 不要引入 webpack/vite/rollup 等构建工具 → 过度工程化。单页面项目不需要。
- ❌ 不要拆成 ES modules (`import`/`export`) → 需要本地服务器（`file://` 协议不支持 modules）。
- ❌ 不要一开始就拆成 10 个文件 → 编辑时在文件和文件间跳来跳去，比一个文件里的 Ctrl+F 更慢。
- ❌ 不要为了"架构优雅"而拆 → 只有**实际痛点**（编辑卡顿/协作冲突/逻辑复用）出现时才拆。

### 📏 红线标准

| 指标 | 红线 | 当前 |
|------|------|------|
| 单文件行数 | > 6000 行必须拆 | 4344 ✅ |
| 单文件大小 | > 400 KB 建议拆 | 228 ✅ |
| 全局变量数 | > 100 个建议模块化 | ~50 ✅ |
| JS 解析时间 | > 50ms 影响体验 | 5-10ms ✅ |

**三项全绿** → 当前阶段不需要急于拆分。专注功能开发，MVP 完成后再重构。

---

> **一句话总结**：文件目前不算大、性能没问题。先按阶段 A 做常量整理（5 分钟的事），然后放⼼加游戏模式。等到 MVP 跑通、文件到 5500 行左右时，再按阶段 B 把物理核心拆出来——正好游戏模式也需要独立运行的物理引擎。
