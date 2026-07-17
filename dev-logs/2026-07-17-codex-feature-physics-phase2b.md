# Phase 2B 净化器、动态验证与时间步修复开发日志

**日期**：2026-07-17  
**开发者**：Codex  
**工具**：Codex  
**任务类型**：feature / bugfix / validation  
**状态**：完成  
**关联需求**：P1-09、P1-11、Phase 2B  
**关联版本**：v3.0  
**关联文件**：
- `index.html`
- `web/latest/v2.0-alpha.html`
- `scripts/build/build_phase2_environment.py`
- `scripts/validation/physics_reference.py`
- `scripts/validation/validate_physics_dynamic.py`
- `scripts/validation/validate_physics.py`
- `scripts/validation/validate_pmv_v28.py`
- `scripts/validation/run_validation.py`

## 1. 开发目标

把已有但不可操作的净化器半成品接成完整产品链路；增加独立动态物理参考验证；消除沙盘模拟速度对 30/60/120 Hz 显示刷新率的依赖，并修复真实浏览器回归发现的高风速 PMV 数值发散。

## 2. 实现结果

### 2.1 空气净化器

- 组件工厂新增空气净化器，可在画布中添加、拖动、选择和删除。
- 新增 CADR `0–600 m³/h` 调节，步长 `25 m³/h`，默认 `250 m³/h`。
- `0` 明确代表关闭；修复 `c.cadr || 250` 导致 0 被错误替换为默认值的问题。
- 颗粒物按 `CADR / V` 一阶去除 PM1.0、PM2.5、PM10，不错误去除 CO₂、TVOC 或水汽。
- 功率模型为运行时 `8 + 0.12 × CADR` W；默认 250 m³/h 为 38 W，关闭为 0 W。
- 补齐预设、游戏配置预览、智能建议、状态兼容、运行诊断、录制表格和 CSV 字段。
- 修正录制表头原先只有 PM2.5、数据行却输出 PM1/PM2.5/PM10 的列错位。

### 2.2 动态参考验证

新增独立 Python 解析参考层，覆盖：

1. CO₂ 指数混合；
2. PM/CADR 指数衰减；
3. 冷热边界单调且不越界；
4. 精确一阶积分的步长分割不变性；
5. 饱和凝结水质量守恒与 RH 上限；
6. 流量账本字段及自动泄压闭合。

该验证已接入 `run_validation.py --profile target`。

### 2.3 刷新率无关的模拟时钟

沙盘不再在每次 `requestAnimationFrame` 固定推进 `1/60 × timeSpeed` 秒。现采用真实帧间隔累积器，并按 1/60 秒真实时间固定补步；因此 30/60/120 Hz 下推进速度一致。后台标签切回最多补算 15 步（0.25 秒真实时间），避免长时间挂起后一次性爆量推进。

### 2.4 高风速 PMV 稳定性

真实浏览器加载“净化器+循环扇”预设时，循环扇 3 档对应约 1.5 m/s，旧服装表面温度固定点迭代会发散并产生 `NaN PMV`。已改为在 `[-50, 80]°C` 物理求解区间内二分求根，并增加非有限值兜底。PMV 门禁扩展到 1.0/1.5 m/s，共 10/10 通过。

## 3. 验证结果

- PMV/PPD ISO 7730：10/10 PASS，包含循环扇 2、3 档高风速用例。
- 目标物理集成：8/8 PASS。
- 动态物理参考：6/6 PASS。
- 代表城市天气：16 城 × 12 月 PASS。
- 浏览器净化器默认功率：250 m³/h → 38 W。
- 浏览器关闭等价：新增净化器开启时系统 138 W，CADR=0 后回到原配置 100 W，设备显示 0 W。
- 浏览器高风速预设：PMV `-1.3`，不再 NaN；流量误差 `0.000000 m³/h`，有限性 `true`，控制台 0 error/warning。
- 两个交付 HTML SHA-256 一致。
- 评分目标验证仍为 0/3，这是尚未执行的 Phase 3，不属于本轮回归。

## 4. 未完成事项

- [ ] 以开口表面风压系数和高度差求解多开口压力网络，替代当前简化压力分配。
- [ ] 增加真实浏览器轨迹 oracle，对应用本体的 CO₂/PM/温度长轨迹做数值比对；当前动态层是独立解析参考。
- [ ] 执行 Phase 3：评分档案、按持续时间加权和安全闸门。
- [ ] 评估净化器电功率是否作为室内显热回注；当前只计电耗，不加热房间。

## 5. 文件级变动清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `index.html` | 修改 | 净化器全链路、刷新率时钟、PMV 稳定求根、录制字段 |
| `web/latest/v2.0-alpha.html` | 修改 | 与入口同步 |
| `scripts/build/build_phase2_environment.py` | 修改 | 保持生成器与统一物理引擎一致 |
| `scripts/validation/physics_reference.py` | 新增 | 独立动态解析参考函数 |
| `scripts/validation/validate_physics_dynamic.py` | 新增 | 6 项动态参考门禁 |
| `scripts/validation/validate_physics.py` | 修改 | 净化器与刷新率集成门禁 |
| `scripts/validation/validate_pmv_v28.py` | 修改 | 稳定求根及高风速用例 |
| `scripts/validation/run_validation.py` | 修改 | target 接入动态参考门禁 |

## 6. 给下一个 AI 工具的交接

- 当前 Phase 2 完成约 85%，下一条主线是多开口压力网络和应用本体动态轨迹验证。
- 不要恢复 `c.cadr || DEFAULT`，否则 CADR=0 会再次失效。
- 不要把净化器写成 CO₂ 或 TVOC 去除设备；当前 CADR 只适用于颗粒物。
- 不要恢复按 rAF 次数推进模拟时间。
- Phase 3 验证 0/3 是明确待办，不要把它误报成本轮回归失败。

