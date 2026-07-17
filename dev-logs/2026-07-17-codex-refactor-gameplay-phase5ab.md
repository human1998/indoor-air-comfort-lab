# Phase 5A/B 场景真实性、公平重开与长周期加速开发日志

**日期**：2026-07-17  
**工具**：Codex  
**执行者**：AI Agent  
**任务类型**：refactor / performance / accessibility / validation  
**状态**：完成  
**关联文件**：
- `index.html`
- `web/latest/v2.0-alpha.html`
- `scripts/validation/validate_gameplay.py`
- `scripts/validation/validate_gameplay_browser.py`
- `scripts/validation/run_validation.py`

## 本次目标

修复游戏场景名实不符、取消或重开继承上一局终态、长周期推演等待数十分钟的问题，为后续运行中决策和事件系统建立可信生命周期。

## 已做变动

- 所有场景显式声明 `cityId`、`month`、`occupants`、`objectives` 和 `constraints`。
- 武汉场景固定绑定行政代码 `420100`；家庭聚会固定4人，并在沙盘没有人体组件时添加仅本局有效的人体源。
- 新增 `buildGameScenarioState()` 和 `applyGameScenario()`；配置预览展示场景实际生效状态，不再读取旧武汉表或切换前月份。
- 新增 `captureGameBaseline()` / `restoreGameBaseline()`，冻结并恢复温湿度、污染物、能耗、时间、城市、设备、空调和人数等完整状态。
- 取消、顶部回沙盘、结算回沙盘与“再来”均恢复开局基线；临时人体和已推进状态不泄漏。
- 场景卡改为原生按钮，场景和时长选择均同步 `aria-pressed`。
- `getGameStepSeconds()` 为24小时/1周/1月返回300/600/900秒；批处理按每帧10ms墙钟预算循环，最多2000步后主动让出。
- 大步长会在评分采样边界拆分，继续保留Phase 3的真实 `durationSeconds` 计权。

## 文件级变动清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `index.html` / `web/latest/v2.0-alpha.html` | 修改 | 场景定义、基线生命周期、有效预览、键盘卡片和自适应批处理 |
| `scripts/validation/validate_gameplay.py` | 新增 | Phase 5静态集成8项门禁 |
| `scripts/validation/validate_gameplay_browser.py` | 新增 | 场景物理、4人源、基线、公平取消、步长一致性和完整时长性能门禁 |
| `scripts/validation/run_validation.py` | 修改 | 新增 `phase5-game` 档案，并接入目标/浏览器回归 |

## 验证结果

- 静态游戏集成：8/8 PASS。
- 真实 Chrome 游戏场景与生命周期：9/9 PASS。
- 4人人体源相对无人体对照产生更高 CO₂；武汉夏冬强制城市与月份且产生不同物理轨迹。
- 300秒加速步长与1秒、900秒基准在温度、湿度、CO₂、PM2.5容差内一致。
- 最终全量真实 Chrome 回归中，完整挑战为24小时 `3.24s`、1周 `1.17s`、1月 `1.74s`，均通过 `≤8秒` 门禁；具体耗时会随机器负载波动。
- 取消运行中的挑战后，城市、月份、温度和人数恢复开局值。

## 未完成事项

- Phase 5C：运行中动作、动作日志和短任务实时决策。
- Phase 5D：确定性事件、事件边界采样、预算和难度约束 HUD。
- Phase 5E：基于全过程行为的成就与具体操作因果反馈。

## 给下一个 AI 工具的交接

- 不要移除游戏基线恢复；新增事件和动作的临时状态也必须在取消/再来时清空。
- 事件调度必须在大步跨越时触发一次并在事件边界拆步，不能依赖某个固定 dt 恰好命中。
- 运行中动作需要写入 `gameActionLog`，后续成就不得只看结算瞬间设备开关。
- 保持 `durationSeconds` 评分权重和8秒长周期性能门禁。
