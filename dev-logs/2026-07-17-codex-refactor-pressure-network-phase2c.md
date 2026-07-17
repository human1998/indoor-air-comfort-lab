# Phase 2C 多开口压力网络与真实轨迹验证开发日志

**日期**：2026-07-17  
**工具**：Codex  
**执行者**：AI Agent  
**任务类型**：refactor / validation / bugfix  
**状态**：完成  
**关联文件**：
- `index.html`
- `web/latest/v2.0-alpha.html`
- `scripts/build/build_phase2_environment.py`
- `scripts/validation/physics_reference.py`
- `scripts/validation/validate_physics.py`
- `scripts/validation/validate_physics_dynamic.py`
- `scripts/validation/validate_physics_browser.py`
- `scripts/validation/run_validation.py`

## 本次目标

完成 Phase 2 剩余的多开口压力网络、应用本体动态轨迹 oracle 和室内设备显热回注，使压力、开口流量和机械送风在单区模型中形成可验证的闭环。

## 已做变动

- 每个外开口根据房间立面方位计算风压系数：迎风最高 `+0.60`，背风最低 `-0.30`。
- 按开口中心高度和室内外温差计算热浮力压力。
- 以 `机械净风量 + Σ开口有符号风量 = 0` 为残差，在 `[-100,100] Pa` 内二分求解单区压力。
- 开口净流量与双向交换量分离：净流决定方向，交换量同时进入进/出账本。
- 单开口无机械风时仍保持双向交换；配合 150 m³/h 新风时自动形成约 150 m³/h 净排风。
- 开口速度和压力均有上限；求解超容量时由 relief 处理并标记 `solverSaturated`。
- 诊断新增开口交换量、区域压力、求解残差和饱和状态。
- 风扇、净化器等室内设备用电按显热回注；新风机按 50% 室内热比例回注。
- 修复构建脚本检测到统一引擎后直接跳过替换的问题，避免脚本和交付 HTML 分叉。

## 验证结果

- 目标物理集成：10/10 PASS。
- 独立动态参考：7/7 PASS。
- 真实 Chrome 应用轨迹：9/9 PASS。
- 10 m/s 相对立面：一进一出，压力残差小于 `0.001 m³/h`。
- 单开口 + 150 m³/h 新风：开口净排约 150 m³/h，relief 接近 0。
- 极端风温：所有值有限，区域压力不超过 ±100 Pa，速度不超过 1.5 m/s。
- 两个 HTML 入口由构建脚本同步。

## 文件级变动清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `index.html` / `web/latest/v2.0-alpha.html` | 修改 | 多开口压力网络和设备显热 |
| `scripts/build/build_phase2_environment.py` | 修改 | 压力网络源代码与可重复同步逻辑 |
| `scripts/validation/physics_reference.py` | 修改 | 独立压力网络参考解 |
| `scripts/validation/validate_physics_dynamic.py` | 修改 | 穿堂风、机械平衡和饱和验证 |
| `scripts/validation/validate_physics_browser.py` | 新增 | 真实应用物理/压力轨迹 9 项 |
| `scripts/validation/run_validation.py` | 修改 | 新增 browser 验证档案 |

## 未完成事项

- 多房间压力节点和真实建筑缝隙分布仍属于后续高级模型；当前是单区网络。
- 太阳辐射、墙面温度和冷桥仍未进入模型。

## 给下一个 AI 工具的交接

- Phase 2 已完成；不要恢复“所有开口同向”或把双向交换当净流量。
- `scripts/build/build_phase2_environment.py` 是统一引擎的可重复同步源，修改引擎后必须运行并核对两个 HTML 哈希。
- 后续以 `run_validation.py --profile browser` 作为真实应用物理门禁。

