# v2.8 三大可视化增强功能

**日期**：2026-07-01
**工具**：WorkBuddy
**执行者**：AI Agent（齐活林 / 寇豆码 / 严过关）
**任务类型**：feature
**状态**：完成
**关联文件**：
- `web/latest/v2.0-alpha.html`（3691 → 3891 行）

## 本次目标

基于用户选择的"可视化增强组"，在 v2.0-alpha.html 中实现三功能：
1. 粒子密度控制（低200/中620/高1000）
2. 图层开关面板（粒子/风向箭头/热力图/室外风 独立开关）
3. 湿度/CO₂ 粒子可视化（高湿蓝色水汽粒子 + 高CO₂黄绿闷气粒子）

## 已做变动

### 1. 粒子密度控制
- 新增 `particleDensityLevel` + `particleMaxCount` + `DENSITY_MAP` + `outdoorMaxCounts`
- 侧边栏 "3.5 颗粒物图层" 内增加 3 按钮密度选择器
- `updateParticles()` 硬编码 620 → `particleMaxCount`，室外粒子按密度缩放
- 函数：`setParticleDensity()` / `updateDensityBtn()`

### 2. 图层开关面板
- 新增 `showParticleLayer` / `showFanArrowLayer` / `showHeatmapLayer` / `showOutdoorWindLayer`
- 侧边栏增加 4 按钮图层开关（粒子|风向|热力图|室外风）
- renderScene() 中所有渲染逻辑受图层开关控制
- 物理模拟不受开关影响，仅控制渲染
- 函数：`toggleLayer()` / `updateLayerBtns()`

### 3. 湿度/CO₂ 粒子可视化
- 湿度 >60%：生成蓝色水汽粒子（rgba(96,165,250), 半径3-4, life 120-220）
- CO₂ >600ppm：生成黄绿闷气粒子（rgba(250,204,21), 半径2.5-3.5, life 200-350, 人体附近优先）
- 墙壁反弹逻辑：humidity/co2 粒子不从门窗逃逸
- 受密度控制和粒子图层开关控制

### 4. 集成
- 5 个新增状态变量纳入保存/加载/预设系统
- 后向兼容兜底（旧数据缺失新字段用默认值）
- 版本号升级至 v2.8
- 移动端 CSS 适配

## 文件级变动清单

| 文件 | 动作 | 说明 |
|------|------|------|
| `web/latest/v2.0-alpha.html` | 修改 | v2.7.1→v2.8: 3691→3891行, 200行增量 |

## 验证结果

- QA 验证 IS_PASS: YES
- 45+ 检查项全部通过
- 0 阻塞性 Bug
- 仅 1 处命名差异（`setParticleDensity` vs 需求文档中的 `setDensity`），非功能性

## 给下一个 AI 工具的交接

- 当前核心文件：`web/latest/v2.0-alpha.html`
- 已完成：粒子密度三档控制、4 个独立图层开关、湿度/CO₂ 粒子可视化
- 不要重复做：密度切换和图层开关逻辑已完备且经过 QA 验证
- 下一步建议：循环扇摇头周期可调滑块、粒子密度新增"极高"档
- 风险：湿度/CO₂ 粒子生成概率可能需要根据实际使用反馈微调阈值
