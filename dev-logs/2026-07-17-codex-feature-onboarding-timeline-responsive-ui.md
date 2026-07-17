# 一屏引导、时间线回放与响应式 UI 开发日志

**日期**：2026-07-17  
**开发者**：Codex  
**工具**：Codex  
**任务类型**：feature / UI / validation  
**状态**：完成（Safari/iOS/Edge 实机仍为发布前外部验收项）  
**关联计划**：`dev-plans/2026-07-17-codex-proposal-onboarding-timeline-ui.md`  
**关联版本**：v4.1-alpha 规划项（当前公开版本标识未调整）

## 1. 开发目标

- 把首次使用引导从 6 步技术说明收敛为一屏可操作入口。
- 在游戏配置增加第三种“时间线回放”，让环境、设备、事件、功率与能耗随游标同步变化。
- 提升游戏区字号、卡片与按钮可读性，减少手机 HUD/建议/图例对 Canvas 的遮挡，并让平板侧栏改为抽屉。

## 2. 实现结果

### 2.1 一屏引导

- 使用“选环境 → 调设备 → 看变化”解释页面最短路径。
- 提供“开始自由试验”和“直接进入挑战”两个主入口。
- 保留首次仅显示一次、永久帮助入口、Esc、焦点陷阱、背景 inert、焦点恢复和 localStorage 异常回退。
- 存储键升级为 `iaq_onboarding_seen_v2`，旧版已读状态不会阻止新版引导首次展示。

### 2.2 游戏时间线

- 新增 `timeline` 推演方式；继续复用统一 `stepEnvironment()`、快速批处理和现有评分路径。
- 时间线从模拟 0 秒开始采样，并记录温度、湿度、CO₂、PM2.5、TVOC、PMV/PPD、室外边界、人数、空调、开口、新风、净化、当前/峰值功率与累计能耗。
- 新增全屏回放层，支持播放/暂停、拖动、逐点前后查看、0.5×/1×/2×和事件/操作标记跳转。
- 回放只读，不调用 `stepEnvironment()` 或 `applyFullState()`，关闭后回到成绩单且恢复主界面可操作状态。

### 2.3 字体、卡片与响应式

- 游戏配置关键正文提升至 12–14px，选项和开始按钮扩大触控面积。
- 手机只保留四项主要 HUD；建议面板默认折叠并提供 44px 展开按钮；次要图例隐藏，减少 Canvas 遮挡。
- 768–1099px 侧栏使用 320px 抽屉，主画布保持全宽；HUD 收敛为四项主要指标。
- 手机时间线使用 `100dvh` 全屏纵向布局；所有时间线按钮、滑块、选择器和标记至少 44px 高。
- 增加 `prefers-reduced-motion` 适配，减少动画时仍可手动操作回放。

## 3. 验证结果

- `phase0`：通过。
- `phase1-ui`：通过。
- `phase4-ui`：静态 6/6，真实 Chrome 6/6。
- `phase5-game`：原有游戏、决策、事件、反馈门禁全部通过；新增时间线静态 6/6、真实 Chrome 6/6。
- `target`：通过。
- `browser`：物理、评分、游戏、决策、事件、反馈与时间线真实 Chrome 回归全部通过。
- `release`：静态 10/10，桌面/390×844 真实 Chrome 冒烟 7/7。
- 真实 Chrome 24h/1周/1月完整推演：约 7.65s / 3.24s / 3.46s，均满足 8 秒门禁。
- 人工真实浏览器检查：1440×900 游戏配置/回放、390×844 一屏引导/主画布/全屏时间线通过。
- `index.html` 与 `web/latest/v2.0-alpha.html` 机械同步；内嵌 Tailwind CSS 已重新生成。

## 4. 文件级变动清单

| 文件 | 动作 | 说明 |
|------|------|------|
| `index.html` | 修改 | 引导、时间线、游戏 UI、手机/平板响应式 |
| `web/latest/v2.0-alpha.html` | 同步 | 与发布入口保持字节一致 |
| `scripts/validation/validate_onboarding*.py` | 修改 | 改为一屏引导静态/真实浏览器门禁 |
| `scripts/validation/validate_game_timeline*.py` | 新增 | 时间线静态与真实浏览器门禁 |
| `scripts/validation/run_validation.py` | 修改 | 时间线接入 Phase 5、target、browser |
| `scripts/validation/validate_release_readiness.py` | 修改 | 发布门禁确认新增验证器已接入 |
| `README.md` / `README_CN.md` | 修改 | 更新引导、第三种推演方式和移动端行为 |
| `dev-plans/2026-07-17-codex-proposal-onboarding-timeline-ui.md` | 修改 | 记录批准、实现与验收状态 |

## 5. 外部验收边界

- 当前自动化与人工验证基于真实 Chrome；Safari、iPhone/iPad 真机和 Edge 仍需发布前实机检查。
- 本轮没有修改物理模型、评分权重、场景预算或公开版本号。

## 6. 交接

- 时间线展示入口：`openGameTimelinePlayback()`。
- 样本构建入口：`captureGameTimelineSample()`。
- 引导入口：`openOnboardingGuide()` / `chooseOnboardingMode()`。
- 后续如果做可分叉的“回到过去重新决策”，不能直接扩展当前只读游标，需单独设计状态分支和重算公平性。
