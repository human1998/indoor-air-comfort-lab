# Phase 4 首次使用引导与帮助入口开发日志

**日期**：2026-07-17  
**工具**：Codex  
**执行者**：AI Agent  
**任务类型**：feature / accessibility / validation  
**状态**：完成  
**关联文件**：
- `index.html`
- `web/latest/v2.0-alpha.html`
- `scripts/validation/validate_onboarding.py`
- `scripts/validation/validate_onboarding_browser.py`
- `scripts/validation/run_validation.py`

## 本次目标

为高信息密度的交互程序提供一次性、可跳过且可随时重播的首次使用说明，并保证不会改变用户当前的沙盘或游戏状态。

## 已做变动

- 新增 6 步模态引导：两种玩法、室外边界、搭建房间、运行与判读、游戏流程、保存与模型边界。
- 首次访问自动显示；跳过、Esc 或完成均写入版本化 `iaq_onboarding_seen_v1`，之后不再自动阻断。
- 模式切换旁新增常驻“?”入口，允许随时从第 1 步重播，不强制切换模式。
- 对模型定位作明确说明：2025 月度值不是实时站点观测，程序不替代传感器、医疗建议或法规合规判断。
- 增加 dialog 语义、ARIA 标题/描述/进度、Tab 焦点陷阱、背景 inert、Esc 关闭和焦点恢复。
- 移动端按钮保证至少 44px，移动抽屉补 `aria-expanded`/`aria-controls` 和 Esc 关闭；模式按钮同步 `aria-pressed`。
- localStorage 读写均捕获异常，存储被禁用时只影响未来自动显示，不阻断应用或关闭操作。

## 文件级变动清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `index.html` / `web/latest/v2.0-alpha.html` | 修改 | 引导界面、生命周期、存储、键盘和移动端可访问性 |
| `scripts/validation/validate_onboarding.py` | 新增 | 6项静态集成门禁 |
| `scripts/validation/validate_onboarding_browser.py` | 新增 | 首次显示、持久化、重播、移动端和存储异常的真实 Chrome 验证 |
| `scripts/validation/run_validation.py` | 修改 | 新增 `phase4-ui` 验证档案 |
| `README.md` / `README_CN.md` | 修改 | 使用入口与验证命令 |
| `dev-plans/2026-07-17-codex-proposal-system-audit-and-upgrade.md` | 修改 | Phase 4 完成状态与 Phase 5 审计结论 |

## 验证结果

- Phase 4 静态集成：6/6 PASS。
- 真实 Chrome 引导工作流：6/6 PASS。
- 已验证首次显示、前后翻页、完成持久化、刷新不重弹、帮助重播、Esc、焦点恢复。
- 390×844 移动端无横向/纵向溢出，弹窗内全部按钮高度至少 44px。
- 模拟 localStorage 写入异常后，引导仍可关闭。
- 两个活动 HTML 的 SHA-1 一致。

## 未完成事项

- Phase 5 尚未实施；只读审计已确认场景真实性、等待时长、重开公平性、运行决策、事件/预算及成就判定问题。
- 游戏场景卡目前仍不是原生按钮，键盘可用性将在 Phase 5 场景重构时一并修复。

## 给下一个 AI 工具的交接

- Phase 4 已完成；不要把引导改为每次启动都出现，也不要在重播时调用 `switchAppMode()`。
- Phase 5 先实现 `buildGameScenarioState/applyGameScenario`、`captureGameBaseline/restoreGameBaseline` 和统一预览，再优化批处理速度。
- 家庭聚会必须真正应用 4 人源，武汉场景必须绑定 `cityId=420100`，取消/再来默认恢复开局基线。
- 长周期加速不得破坏 Phase 3 的 `durationSeconds` 权重和安全暴露积分。
