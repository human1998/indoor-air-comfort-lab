# Phase 5D 确定性事件与资源预算开发日志

**日期**：2026-07-17  
**工具**：Codex  
**执行者**：AI Agent  
**任务类型**：feature / gameplay / validation  
**状态**：完成  
**关联文件**：
- `index.html`
- `web/latest/v2.0-alpha.html`
- `scripts/validation/validate_game_events.py`
- `scripts/validation/validate_game_events_browser.py`
- `scripts/validation/run_validation.py`

## 本次目标

为每个挑战增加可复现且可审计的过程扰动和资源约束，同时确保游戏事件不会篡改或误述 ERA5/CAMS 气象源数据。

## 已做变动

- 6 个场景分别加入高温、寒潮、阵风、雾霾、强湿和聚会人数峰值事件，事件用总时长比例定义，因此 24 小时、1 周和 1 月保持相同玩法结构。
- 事件起止点进入物理批处理的精确拆步边界；即使单步跨过完整事件，开始和结束仍按顺序各写入一次。
- 室外温度、湿度、颗粒物和风速扰动只作用于 `getOutdoorData()` 的返回副本，不修改 `WEATHER_2025_BUNDLE` 或手动边界原值。
- 事件后的室外数据保留基础值和来源，并增加 `eventModifierApplied`；界面明确写明“游戏扰动 · 非气象实测”。
- 人数峰值会真实改变人体源项，事件结束恢复场景基础人数；取消/重置会清空事件、修饰器、边界键和峰值状态。
- 每个场景新增 `energyBudgetKWhM2Day` 与 `maxPeakPowerW`，运行 HUD 展示累计能耗、按已过天数计算的允许量、峰值功率和风险条。
- 游戏评分使用场景能耗预算覆盖默认月份预算；结算展示触发事件、峰值是否超限及数据性质说明。
- 事件效果只在边界转换时重算，避免长周期每个物理步重复更新 DOM。

## 文件级变动清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `index.html` / `web/latest/v2.0-alpha.html` | 修改 | 事件定义、边界调度、运行 HUD、场景预算和结算披露 |
| `scripts/validation/validate_game_events.py` | 新增 | Phase 5D 静态集成 8 项门禁 |
| `scripts/validation/validate_game_events_browser.py` | 新增 | 真实 Chrome 事件、数据隔离、预算和取消恢复验证 |
| `scripts/validation/run_validation.py` | 修改 | 将 Phase 5D 接入 `phase5-game`、`target` 和 `browser` 档案 |

## 验证结果

- Phase 5D 静态集成：8/8 PASS。
- 真实 Chrome 事件与预算：7/7 PASS。
- 大步跨越事件开始/结束时，转换顺序、时间和幂等性正确。
- 高温/雾霾事件改变运行时边界，但注入的气象数据对象保持不变。
- 人数事件结束恢复基础人数；取消后事件、预算峰值及瞬态状态清空。
- 完整统一回归结果见本轮最终交付与 `run_validation.py` 输出。

## 未完成事项

- Phase 5E：让成就读取全过程动作/事件轨迹，替换部分“结算瞬间状态”判定。
- Phase 5E：为每次动作提供 15/60 分钟后的温度、CO₂、PM2.5、能耗因果反馈。
- Phase 6：跨浏览器、移动设备和校准基准的发布前验收。

## 给下一个 AI 工具的交接

- 成就不得只读取结算瞬间的 `acOn` 等状态，应基于 `gameActionLog`、事件日志和持续时间判断。
- 因果反馈应比较动作前快照与后续固定时间窗，明确“相关变化”而非宣称严格实验因果。
- 新增事件必须同时声明数据类型、边界比例、资源约束，并扩展两条 Phase 5D 验证器。
- 保持两个 HTML 入口机械同步；任何游戏路径仍必须调用统一 `stepEnvironment()`。
