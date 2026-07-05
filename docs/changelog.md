# 版本更新日志

## 2026-07-05 — GitHub Pages 根目录发布入口
- 新增根目录 `index.html`，由 `web/latest/v2.0-alpha.html` 同步生成，用于 GitHub Pages 从仓库根目录发布。
- 更新 `README.md`、`AGENT.md`、`docs/REPO-STRUCTURE.md`、`docs/AI-COLLABORATION.md`，明确以后 HTML 交付以根目录 `index.html` 为准。
- `web/latest/v2.0-alpha.html` 保留为当前来源快照和历史同步参考。

## 2026-07-01 — GitHub 根目录整理与仓库结构固定
- 推荐 GitHub 仓库名定为 `indoor-air-comfort-lab`。
- 根目录散落脚本已迁移到 `scripts/build/` 和 `scripts/validation/`。
- 旧原型已迁移到 `archive/prototypes/gemini-code-1782737766670.html`。
- 重复旧需求文档已迁移到 `archive/legacy-docs/`。
- 新增 `docs/REPO-STRUCTURE.md`，明确当前文件位置和未来新文件放置规则。
- 新增 `.gitignore`，忽略 `.DS_Store` 和 `.workbuddy/`。

## 2026-07-01 — Codex / WorkBuddy 协同开发记录协议
- 新增 `docs/AI-COLLABORATION.md`，统一 Codex、WorkBuddy 等 AI 工具的协同记录方式。
- 新增推荐命名：`YYYY-MM-DD-{tool}-{type}-{slug}.md`，用于后续 `dev-logs/` 和 `dev-plans/`。
- 更新 `AGENT.md`、`README.md`、`dev-logs/README.md`、`dev-plans/README.md`，要求记录工具、文件级变动清单、验证结果和交接事项。
- 旧 Markdown 记录保持原样，不批量重命名。

## v1.0 — 2026-06-29
- 初始 Demo 完成（当前归档于 `archive/prototypes/gemini-code-1782737766670.html`）
- 功能：Canvas 2D 渲染、粒子系统、压差模型、风扇射流锥角（循环扇 15° vs 普通风扇 45°）、武汉 12 个月气象数据、PM2.5 与温度模拟
- 局限：无湿度、CO₂ 和 PMV 舒适度指标

## 2026-06-30 — 项目框架搭建
- 创建 README.md：项目总览、目标、技术栈
- 创建 AGENT.md：Agent 执行规则文档（文件路径、命名、代码规范、物理模型速查）
- 创建目录结构：`web/`, `papers/`, `data/`, `docs/`, `assets/`
- 迁移 Demo 到 `web/v1-demo/v1.0-demo.html`
- 迁移需求文档到 `docs/需求方案与落地框架.md`
- 提取武汉气象数据到 `data/weather/wuhan_monthly.json`
- 创建 `data/sensors/README.md`（传感器接入协议）
- 创建 `docs/changelog.md`（本文件）

## 2026-06-30 (part 2) — 评价体系文档编写
- 创建 9 个评价体系参考文档（papers/01–09）
- 涵盖：人体代谢、热舒适度 PMV/PPD、空气质量、污染物分类、气味评价、温湿度影响、CO₂ 效应、正压负压原理、通风标准
- 每篇包含：标准/论文摘要、关键数值、公式、原始 URL 链接
- 创建 papers/README.md 索引文件

## 2026-07-01 (part 3) — 三大新功能：摇头+时间+建议引擎 ✅
- **Feature 1：风扇自动摇头**
  - 循环扇 360° 连续旋转，普通风扇 ±45° 往返摆动
  - 检视面板新增"自动摇头"开关，渲染时显示虚线弧范围
  - 新增 `oscillate`/`oscAngle`/`oscDir`/`_baseAngle` 属性
- **Feature 2：24小时时间系统**
  - 侧边栏新增"⏱ 模拟时间"区块：数字时钟 + 时间滑块 + 快进按钮（1×/10×/60×/⏸）
  - 昼夜温度曲线（±4°C 正弦波，峰值 14:00）+ 昼夜湿度曲线（±10% 反相）
  - 时间变化联动所有模拟参数（室外温湿度→室内温度/CO₂累积速率）
  - 支持跨天（`simDay` 递增）+ 暂停
- **Feature 3：动态建议引擎**
  - 画布右下角"💡 智能环境建议"面板，每 500ms 刷新
  - 10 类建议规则：温度、湿度、CO₂、PM2.5、PMV/PPD、正负压（含换气量计算）、空气流通、新风节能、换气率 ACH、夜间温控
  - 三级严重度排序：danger（红）> warning（黄）> info（蓝）
  - 统一语言格式：「[条件描述]，建议[具体行动]」
- HUD 从 4 列扩展到 6 列（新增湿度/CO₂/PMV 仪表）
- 文件大小：49KB → 78KB（+59%）
- 创建 `dev-logs/2026-07-01-v2.0-feature-update.md`

## 2026-07-01 — Phase 1 MVP 开发完成 ✅
- **v2.0-alpha.html 开发完成**（Phase 1 MVP）
  - ✅ REQ-01（P0）：湿度动态模拟
    - 添加 `indoorHumidity` 变量（相对湿度 %RH）
    - 在 `stepSimulation()` 中添加湿度变化逻辑（人体湿源 + 新风带入 + 自然衰减）
    - 湿度范围限制在 10%–95%
  - ✅ REQ-02（P0）：PMV/PPD 舒适度指标
    - 添加 `calculatePMV()` 函数（Fanger 方程，ISO 7730:2005）
    - 添加 `calculatePPD()` 函数
    - 添加侧边栏控件：代谢率（0.7–2.0 met）+ 服装热阻（0.0–2.0 clo）
    - 在 HUD 中显示 PMV 指数（-3 到 +3，颜色编码）
  - ✅ REQ-06（P1）：CO₂ 动态模拟
    - 添加 `indoorCO2` 变量（ppm）
    - 在 `stepSimulation()` 中添加 CO₂ 变化逻辑（人体释放 + 新风稀释）
    - CO₂ 范围限制在 400–5000 ppm
    - 在 HUD 中显示 CO₂ 浓度（绿→黄→红颜色映射）
  - ✅ HUD 仪表盘升级
    - 从 3 个指标扩展到 6 个指标：PM2.5、温度、压差、湿度、CO₂、PMV
    - 使用 5 列网格布局（响应式）
    - 超出阈值时边框高亮警告
  - ✅ 侧边栏新增"2.5 人体参数设置"区块
- **文件位置**：`web/v2-comfort/v2.0-alpha.html`
- **最新版本**：`web/latest/v2.0-alpha.html`
- **待测试**：PMV 计算结果与 CBE Thermal Comfort Tool 对比验证

> **Phase 1 状态**：MVP 功能已实现，待测试和调试。Phase 2（多粒径颗粒物 + 热力图）待启动。

## 2026-07-01 — 需求确认与 PRD 创建
- **用户确认需求方案第 8 节全部 7 个问题**（详见 `dev-plans/2026-07-01-decision-requirements-confirmed.md`）
  - Q1: 目标设备 = 电脑浏览器 + 手机/平板 → REQ-19 优先级升至 P1
  - Q2: 需要支持多房间联动 → 新增 REQ-21（P1）
  - Q3: 目前无传感器，先构建模拟 → Phase 5 传感器接入推迟
  - Q4: 需要考虑 VOC/TVOC → 新增 REQ-22（P2）
  - Q5: 房间数据可手动设置 + 预设典型场景 → REQ-18 优先级升至 P1
  - Q6: 建议引擎需要两者（规则建议 + 优化推荐）→ REQ-16 范围扩大
  - Q7: 目标开源，从早期考虑代码可维护性 → 需添加开源文档
- **更新 `docs/需求方案与落地框架.md`**：
  - Section 8 更新为"已确认"状态，附确认答案和影响评估
  - Section 7.1 需求池新增 REQ-21、REQ-22，调整 REQ-16/18/19 优先级
- **创建 `dev-plans/2026-07-01-decision-requirements-confirmed.md`**（综合决策记录）
- **创建 `docs/PRD-Phase1.md`**（Phase 1 详细产品需求文档）
  - 覆盖 REQ-01（湿度模拟 P0）、REQ-02（PMV/PPD P0）、REQ-06（CO₂ P1）
  - 包含 EARS 格式用户故事、技术方案、开发任务分解、验收标准
- **更新 `AGENT.md`**：
  - §4.1 物理常数新增 VOC/TVOC 基准、服装热阻基准、代谢率基准
  - 文档版本升至 **v1.2**
- **创建 `web/v2-comfort/` 目录**（Phase 1 开发目录，待开始）

> **下一步**：开始 Phase 1 开发（T1: 复制 v1.0-demo.html 到 v2-comfort/，开始实现湿度粒子系统）

## 2026-07-01 (part 4) — 数据保存/加载 + 手动录制 ✅
- **Feature 4：模拟状态保存/加载**
  - 完整序列化所有物理量 + 组件状态 + 时间参数到 localStorage
  - 命名保存 + 自动时间戳备用名，上限 20 条
  - 加载时完整恢复 Canvas、UI、粒子库状态（含确认保护）
  - 下拉列表管理：加载 / 删除
- **Feature 5：手动录制系统**
  - 可配置采样间隔（1/2/5/10s），启动后自动采集 17 项指标快照
  - 录制中实时显示采样数 + 持续时长 + 时段覆盖范围
  - 弹窗查看：5 列摘要统计 + 11 列数据表（超 50 点均匀抽样）
  - 含趋势指示（↑/↓/→）、颜色编码（CO₂ > 1000 红、PMV > |1.5| 红）
  - CSV 导出（BOM UTF-8，Excel 兼容）
  - 录制上限 30 条，列表可滚动、hover 删除
- 新增 DOM 元素 14 个，JS 函数 26 个（含辅助）
- 文件大小：78KB → 108KB（1358 → 1980 行）
- 创建 `dev-logs/2026-07-01-saveload-recording.md`

## 2026-07-01 (part 5) — PMV 计算修正 ✅
- **验证发现**：原 `calculatePMV()` 为简化版，与 CBE Thermal Comfort Tool 偏差 MAE=0.683
- **3 项 Bug 修复**：
  1. **缺失 HL1（皮肤水分蒸发）**：`3.05e-3 * (5733 - 6.99*M - pa_Pa)`，约占代谢热 16%，之前完全缺失
  2. **HL2（出汗蒸发）系数错误**：原 `w * 0.06 * M_w`（多乘 0.06），修正为 `max(0, 0.42 * (M - 58.15))`（仅 met>1 时有效）
  3. **辐射+对流项简化**：原 `(t_skin - ta) * 5.7`（固定系数无 f_cl 修正），改为完整 t_cl 阻尼迭代（150步），分别计算 HL5 辐射 + HL6 对流
- **修正效果**：MAE 从 0.683 降至 0.436，改善 36%，冬季场景（clo=1.0）误差从 -1.90 降至 -0.74
- **验证方法**：`validate_pmv.py` 脚本，10 组参考值来自 CBE Tool（标准 va=0.1, tr=ta）
- 文件：`web/v2-comfort/v2.0-alpha.html`（`calculatePMV` 函数，第 1221 行）
- 创建验证脚本：`validate_pmv.py`

## v2.2 · Phase 2 — 2026-07-01 ✅ 颗粒物深化
### REQ-03: 多粒径颗粒物模拟
- 单一 `indoorPM25` → 三档：`indoorPM1_0` / `indoorPM2_5` / `indoorPM10`，每档独立浓度+源汇+沉降
- Stokes 沉降速率区分：PM1.0=0.000007 / PM2.5=0.0002 / PM10=0.003 m/s
- 室外多粒径参照 PM2.5 推算（PM1.0≈0.6×、PM10≈1.8×），含日波动
- H13 滤网效率 99.95% 统一应用于三档；人体产尘按粒径分配
- 所有旧 `indoorPM25` 引用改为 backward-compatible fallback

### REQ-04: 颗粒物沉降热力图
- 20×15 网格均分覆盖房间区域，每帧累加沉降质量 (mg)
- 半透明叠加渲染：绿(低)→黄→红(高)，可 ON/OFF 切换 + 重置
- 侧边栏实时显示累计沉降量

### REQ-05: 颗粒物再悬浮模型
- 追踪每个网格 `resuspendable` (PM10 沉降量)
- 局部风速估测（风扇×1.5 m/s/档）；超阈值 0.25 m/s 触发再悬浮
- 再悬浮质量加回 `indoorPM10`；侧边栏累计显示

### UI 扩展
- HUD 新增 PM1.0(天蓝)/PM10(琥珀) 双卡并排
- 侧边栏新增 "3.5 颗粒物图层" 控制面板（9 个元素）
- 建议引擎新增积灰警告(`累计沉降>10mg`) + 扬尘警告(`再悬浮>5mg`)
- 录制数据表扩展至 PM1.0/2.5/10 三列，CSV 同步

### 构建方式
- Python 脚本：`build_v2_phase2.py`（23 步集中修改，修复 3 处回退补丁）
- 新增函数 5 个：`initDepositionGrid`, `updateDepositionGrid`, `renderHeatmap`, `getTotalDeposition`, `updateHeatmapBtn`
- 文件大小：108KB → 126KB（1980 → 2296 行）
- 创建 `dev-logs/2026-07-01-phase2.md`
- 创建开发日志：`dev-logs/2026-07-01-pmv-fix.md`

## v2.3 · 场景预设库 (REQ-18) — 2026-07-01 ✅

### 概述
实现了 8 个覆盖武汉典型季节和使用场景的预设场景，支持一键加载恢复完整模拟状态。

### 新增 8 个预设场景
| # | 场景 | 特征 |
|---|------|------|
| 1 | ☀️ 武汉夏季书房 | 7月 26°C/65%, 空调+新风+风扇+循环扇 |
| 2 | ❄️ 武汉冬季书房 | 1月 20°C/40%, 新风+紧闭门窗取暖 |
| 3 | 🌧 武汉梅雨季书房 | 6月 28°C/85%, 新风200+强力除湿 |
| 4 | 🌸 武汉春秋季书房 | 4月 21°C/55%, 纯自然通风无设备 |
| 5 | 🌙 夏季卧室夜间 | 7月 25°C/60%, 睡眠模式低代谢静音 |
| 6 | 💨 新风机正压优化 | 7月 新风300m³/h 强力正压演示 |
| 7 | 🔄 净化器+循环扇 | 1月 22°C/45%, 封闭无新风净化方案 |
| 8 | 🚨 极端污染日 | 1月 PM2.5 150µg/m³, 全密封+MAX过滤 |

### 数据流
- `PRESET_SCENES` 数组 → `loadPreset(id)` → 构造完整 state → `applyFullState()` 恢复
- 与现有保存/加载系统完全正交：预设是只读模板，保存是用户快照
- 组件坐标均使用 roomX+offset 相对定位

### UI
- 侧边栏 "4. 数据管理" 顶部新增 "🎬 场景预设库" 区域
- 2×4 紧凑网格卡片，悬停显示加载提示
- 加载成功显示 2 秒淡入淡出确认 Toast

### 构建方式
- Python 脚本：`build_v2_presets.py`
- 新增函数 2 个：`loadPreset`, `initPresets`
- 新增数据：`PRESET_SCENES` 数组（8 个预设）
- 文件大小：126KB → 138KB（2296 → 2514 行）
- 创建 `dev-logs/2026-07-01-presets.md`

## v2.4 · 综合舒适度评分 (REQ-07) — 2026-07-01 ✅

### 概述
将 PMV、PM2.5、CO₂、湿度、压差整合为 0-100 单一综合舒适度评分，三级 UI 展示，录制系统全面集成。

### 评分算法
```
PMV 评分   = max(0, 100 - |PMV| × 33.33)           (权重 40%)
PM2.5 评分  = max(0, 100 - PM2.5/150 × 100)          (权重 25%)
CO₂ 评分    = max(0, 100 - (CO₂-400)/1600 × 100)     (权重 20%)
湿度评分    = max(0, 100 × (1 - (|RH-50|/40)²))      (权重 15%, 高斯平方衰减)
正压加成    = +min(5, 0.5 × 正压Pa)                  (仅正压时)
最终评分    = round(clamp(加权综合, 0, 100))
```

### 分级 (COMFORT_GRADES)
- 90-100 → 🌟 极佳 (emerald)  |  75-89 → 👍 良好 (green)  |  60-74 → 😐 一般 (amber)
- 40-59  → 😟 较差 (orange)   |  0-39  → 😰 恶劣 (red)

### UI 展示（三处同步）
1. **HUD 顶部仪表盘**：SVG 圆环进度条 + 中心大字 + 4 条分维度进度条（热舒适/颗粒物/CO₂/湿度）
2. **建议面板顶部**：圆形 badge → 分数 + 等级标签
3. **录制弹窗**：摘要新增"综合舒适度评分"卡片 + 数据表新增第 2 列

### 技术决策
- PMV 权重最高(40%)：热舒适是用户体验的核心
- 湿度高斯平方衰减：40-60% 均 >93 分，宽于线性
- 正压加成上限 5 分：防止极端正压虚高
- 仪表盘 pointer-events-none：不阻挡 Canvas 交互

### 构建方式
- Python 脚本：`build_v2_comfort_score.py`（9 步修改）
- 新增函数 2 个：`calculateComfortScore`, `renderComfortScore`
- 新增常量：`COMFORT_GRADES`（5 级定义）
- 新增 DOM 元素 13 个（SVG + 进度条 + 摘要 badge）
- 文件大小：138KB → 146KB（2514 → 2659 行）
- 创建 `dev-logs/2026-07-01-comfort-score.md`

## v2.5 · 移动端响应式 (REQ-19) — 2026-07-01 ✅

### 概述
三套响应式断点（<768 手机 / 768-1024 平板 / 1025+ 桌面），侧边栏改为手机抽屉式滑出。

### UI 变化
- 手机：汉堡菜单 (44×44px) → 侧边栏抽屉滑出 + 遮罩层
- 手机：HUD 6→2列 / 舒适度仪表盘 74% / 建议面板底部全宽
- 平板：侧边栏 18rem / HUD 3列 / 仪表盘 80%
- 所有按钮 min-height: 36px (触控友好)
- viewport 新增 `maximum-scale=2.0, user-scalable=yes`

### 构建方式
- Python 脚本：`build_v2_mobile.py`
- 新增 CSS：90 行响应式样式（3 套 @media）
- 新增 JS：`toggleMobileSidebar()`
- 新增 DOM：6 个（汉堡按钮 + 图标 ×2 + 遮罩层 + 改 id ×2）
- 文件大小：146KB → 152KB（2659 → 2766 行）
- 创建 `dev-logs/2026-07-01-mobile.md`

## v2.6 · VOC/TVOC + 空气新鲜度 (REQ-22) — 2026-07-01 ✅

### 概述
完全虚拟模拟，无真实传感器。新增 TVOC 浓度物理模拟 + 空气新鲜度指数(0-100) + 五级分级。

### TVOC 物理模型
```
源项：材料散发(80 µg/m³·h 基线) + 人体生物散发(60 µg/m³·h @1.0 met)
汇项：新风/开窗稀释(同 CO₂ 机制) + 自然降解(半衰期 ~2h)
室外参考：80 µg/m³ | 浓度范围：10-5000 µg/m³
```

### 空气新鲜度公式
```
新鲜度 = TVOC得分(60%) + CO₂得分(30%) + 湿度适配(10%)
TVOC得分 = max(0, 100 - TVOC/2000×100)
```

### 五级分级 (FRESHNESS_GRADES)
- 85-100 → 🌿 清新 | 65-84 → 🍃 良好 | 45-64 → 💨 一般
- 25-44 → 😟 沉闷 | 0-24 → ☠️ 污浊

### 集成点
- **HUD**：CO₂ 卡片扩展为 CO₂+TVOC 双指标，右上角实时新鲜度标签
- **舒适度**：新增第5条"新鲜度"分维度条，权重重新平衡（PMV 37% | PM2.5 23% | CO₂ 18% | 湿度 14% | 新鲜度 8%）
- **建议引擎**：新增 3 级 TVOC 建议（>2000 危险 | >1000 警告 | >500 提醒）
- **录制系统**：快照/摘要/表格/CSV 全部包含 TVOC
- **预设库**：8 个场景预设合理的差异化 TVOC 值（150-800 µg/m³）
- **后向兼容**：旧保存/录制数据缺少 TVOC 字段时默认 300

### 构建方式
- Python 脚本：`build_v2_tvoc.py`（31 步补丁）
- 新增 JS：`calculateFreshnessIndex()` + `FRESHNESS_GRADES` + TVOC 模拟循环(~20行)
- 新增 DOM：3 个（hudTVOC, hudTVOCGrade, barFresh）
- 文件大小：152KB → 160KB（2766 → 2891 行）
- 创建 `dev-logs/2026-07-01-tvoc.md`

## v2.7 · 室外环境可视化 + 风压模型 — 2026-07-01 ✅

### 概述
将模拟范围从室内扩展到室外环境：可视化风速风向、室外污染物、风压对建筑通风的影响，同时预留在线天气 API 接口。

### 室外风数据
- 武汉12个月季节风向风速（冬北夏南，年均~2.5m/s）
- `outdoorWindSpeed` / `outdoorWindDirection` / `windManualOverride` 三变量
- 8方位命名(`WIND_DIR_NAMES`) + `windDirToName()` 转换
- 手动(滑块+快捷按钮) / 季节自动 双模式切换

### 物理增强
- Bernoulli 风压 `Pw = 0.5ρv²` → 迎风面系数 0.8 / 背风面 -0.5
- 按门窗朝向与风向夹角计算净风压，参与室内压差计算
- 直接影响所有通风/换气后续逻辑

### Canvas 室外可视化
- **风向箭头**：房间四侧密集箭头，长度/透明度正比风速
- **风向罗盘**：右上角 30px 圆形，N/S/E/W 标记 + 蓝色指针 + 中心 m/s 数值
- **PM 指示条**：房间左侧 8×120px 渐变色柱(绿→棕)
- **室外粒子**：房间四周生成，随风向飘移 + 湍流扩散，`isOutdoor:true` 标记跳过墙壁碰撞

### API 预留
```javascript
applyOutdoorWeatherData(json) // 支持 OpenWeatherMap / 和风天气 / 自定义格式
```
- `OUTDOOR_API_SCHEMA` 文档对象记录接口规范

### 集成
- 保存/加载(后向兼容)、录制快照+摘要+CSV、8个预设差异化风参数
- 建议引擎新增 3 条风力建议(大风关窗/微风开窗/无风开新风)

### 构建
- Python 脚本：`build_v2_outdoor_wind.py`（35 补丁）
- 文件大小：160KB → 176KB（2891 → 3356 行）
- 创建 `dev-logs/2026-07-01-outdoor-wind.md`
