# Phase 2A 统一物理引擎与守恒状态

**日期**：2026-07-17  
**工具**：Codex  
**执行者**：AI Agent  
**任务类型**：refactor / physics / validation  
**状态**：完成；Phase 2 总体约 65%  
**关联需求**：`dev-plans/2026-07-17-codex-proposal-system-audit-and-upgrade.md` Phase 2  
**关联版本**：v4.0-alpha  
**关联文件**：
- `index.html`
- `web/latest/v2.0-alpha.html`
- `scripts/build/build_phase2_environment.py`
- `scripts/validation/validate_physics.py`

## 本次目标

消除沙盘 `stepSimulation()` 与游戏 `stepSimulationCore()` 两套求解器漂移，建立共享 `stepEnvironment()`；把湿度、流量、热容量和设备功率改成可追踪的守恒状态，同时维持现有单文件应用、保存/录制和游戏入口。

## 已做变动

### 1. 统一求解器

- 删除游戏专用 `stepSimulationCore()`；沙盘与游戏统一调用 `stepEnvironment(dt, options)`。
- 沙盘保留薄适配器 `stepSimulation()`；游戏批处理改用 1 秒物理步长，线性过程使用指数积分。
- 游戏不再每个物理子步操作 HUD；视觉层读取同一求解器诊断结果。
- 风扇摇头改为使用真实 `dt`，不再固定假设 60 fps。

### 2. 热湿与边界

- 新增 `indoorHumidityRatio`（kg/kg 干空气）作为水汽守恒状态，RH 改为由温度、气压和含湿量派生。
- 加入饱和含湿量边界和 `condensateKg`，超过 100%RH 的水汽进入凝结量，不靠 95%RH 硬截断掩盖。
- 新风采用显式显热/潜热回收效率，不再免费把送风温度夹到 18–28°C。
- 温度模型加入 12 倍空气热容的等效建筑/家具热容量，并用指数解更新，避免开窗或空调导致分钟级剧烈跳变。

### 3. 流量与污染物

- 建立统一进风、排风、开口交换、自然渗透、相邻空间交换和自动泄压账本。
- `reliefIn/reliefOut` 自动补足体积流量，所有标量共用同一闭合流量。
- PM1/PM2.5/PM10、CO2、TVOC 使用同一线性源汇框架，浓度保持非负。
- 单区单开口不再把风压或热压直接叠加成持续室内净压；二者只影响双向交换速度，修复极端场景数千 m³/h 的伪单向流。

### 4. 实际功率与能耗

- 空调区分 `acThermalPowerW` 和 `acElectricalPowerW`，按制冷/制热 COP、室内风机和待机功率计算耗电。
- 新风机、普通风扇和循环扇统一暴露 `electricalPowerW`。
- 总能耗按 `P × dt / 3,600,000` 每个物理步积分；游戏不再按采样间隔和额定制冷量估算电费。
- 保存、录制和 CSV 增加含湿量、凝结水、实际电功率和累计电能字段。

## 文件级变动清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `index.html` | 修改 | 统一求解器、守恒热湿/流量、实际功率、诊断和录制字段 |
| `web/latest/v2.0-alpha.html` | 同步 | 与发布入口保持字节一致 |
| `scripts/build/build_phase2_environment.py` | 新增 | 可重复执行的 Phase 2A 双引擎替换和入口同步脚本 |
| `scripts/validation/validate_physics.py` | 修改 | 参考规律和目标集成均从 3 项扩展为 6 项 |

## 验证结果

- JavaScript 语法：通过。
- Phase 0：旧行为描述、PMV、独立物理和评分参考全部通过。
- Phase 1：代表城市与气象 UI 全部通过。
- 物理目标集成：6/6 通过；评分目标仍为 Phase 3 的 0/3。
- 两个 HTML SHA-1 一致。
- 浏览器默认场景：有限值 `true`，流量误差 `0.000000 m³/h`，设备功率 `124.50 W`，无控制台错误。
- 50°C/80%RH、60× 极端边界约 72 秒模拟：室温约 24.5→25.0°C，进排风均约 1268 m³/h，未出现过冲、NaN 或无限增长。
- 开启制冷后：空调显示约 1132 W 实际电功率，总设备功率约 1256 W；与 3500 W 热侧制冷量明确分离。
- 游戏模式：同一求解器正常推进到约 0.3 h，状态有限、流量闭合、控制台无错误。

## 未完成事项

- [ ] Phase 2B 增加可交互独立净化器组件及 CADR 控件。
- [ ] 用多开口压力网络替代当前单区等效开口模型，并进行流量标定。
- [ ] 增加冷边界、CO2 解析解、PM/CADR、不同 dt 和沙盘/游戏同轨迹的动态自动测试。
- [ ] 校准相邻房间开门交换、等效热容量、热回收效率和设备功率曲线。
- [ ] 将调试用物理诊断进一步做成用户可查看的“模型信息”面板。

## 给下一个 AI 工具的交接

- 当前唯一物理入口是 `stepEnvironment()`；不要恢复或复制第二套游戏求解器。
- `indoorHumidityRatio` 是水汽单一事实源，`indoorHumidity` 仅作为显示/兼容字段。
- `lastEnvironmentDiagnostics.flows` 是 HUD、录制和后续验证的流量来源。
- Phase 2B 应先实现净化器与动态解析解验证，再调整压力/交换参数；不要用新的硬 clamp 代替守恒。
- Phase 3 仍需重构综合分和游戏分，当前 `target` 唯一失败项是评分 0/3。
