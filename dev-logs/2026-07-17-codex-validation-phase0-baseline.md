# 系统升级 Phase 0：基线与验证门禁

**日期**：2026-07-17  
**开发者**：AI Agent  
**工具**：Codex  
**任务类型**：validation / refactor  
**状态**：完成  
**关联需求**：`dev-plans/2026-07-17-codex-proposal-system-audit-and-upgrade.md` Phase 0  
**关联版本**：v4.0-alpha  
**关联文件**：
- `scripts/validation/fixtures/legacy-baseline-2026-07-17.json`
- `scripts/validation/validation_common.py`
- `scripts/validation/validate_baseline.py`
- `scripts/validation/validate_weather_2025.py`
- `scripts/validation/validate_physics.py`
- `scripts/validation/validate_scoring.py`
- `scripts/validation/validate_pmv_v28.py`
- `scripts/validation/run_validation.py`

---

## 1. 开发目标

在修改气象、物理引擎和评分之前，建立两条互不混淆的验证通道：

1. 旧行为基线：只记录 2026-07-17 当前实现，不把旧结果声明为正确答案。
2. 目标正确性：验证 TOP100 数据完整性、物理守恒、模式一致性、评分采样不变性和安全门禁。

## 2. 实现过程

### 2.1 旧行为冻结

- 冻结 `index.html` 和 `web/latest/v2.0-alpha.html` 的 SHA-1。
- 记录当前两套物理入口、武汉内嵌气候、旧综合分权重和 P0 已知缺陷。
- 基线夹具明确写入 `not a correctness oracle`，防止后续为通过回归而保留错误模型。

### 2.2 目标验证框架

- 气象：要求 100 城 × 12 月、GDP 排名 1-100、字段/单位/范围/来源/质量标志完整。
- 物理：先建立指数混合的有界性、步长不变性和污染物非负性测试；目标集成检查统一 `stepEnvironment`、含湿量状态和实际电功率接口。
- 评分：建立按持续时间加权、重复时长不变性和严重暴露安全门禁测试；目标集成检查评分档位、样本持续时间和安全门禁接口。
- 总入口：`run_validation.py` 支持 `phase0` 和 `target` 两个 profile。

### 2.3 PMV 验证门禁

旧脚本的问题不是 HTML PMV 公式已被证实错误，而是手抄“CBE”参考值无法由记录输入复现，并且脚本即使输出 `IS_PASS: NO` 仍返回退出码 0。

新脚本使用声明完整输入的独立 ISO 7730 Fanger 参考实现，在产品当前适用范围内对 PMV 和 PPD 做数值比对；任何用例失败都会返回退出码 1。

## 3. 验证结果

执行：

```bash
python3 scripts/validation/run_validation.py --profile phase0
```

结果：

- 旧行为基线：6/6 通过。
- PMV/PPD：8/8 通过，PMV 最大误差小于 0.001。
- 独立物理规律：3/3 通过。
- 独立评分规律：3/3 通过。
- 总退出码：0。

执行目标集成验证：

```bash
python3 scripts/validation/run_validation.py --profile target
```

退出码为 1，且准确指出尚未实施的内容：TOP100 数据文件、统一物理求解器、含湿量、实际功率、评分档位、持续时间字段和安全门禁。该失败是 Phase 0 的预期结果。

## 4. 遇到的问题

| 问题 | 原因 | 解决方案 |
|---|---|---|
| PMV 日志与脚本结论矛盾 | 旧脚本没有非零失败退出码，参考表输入不可复现 | 运行时生成同输入参考值，并用 `SystemExit` 返回真实状态 |
| 旧行为与正确性容易混淆 | 只有一套“回归测试”会固化旧缺陷 | 分成 `phase0` 描述性基线和 `target` 规范性目标 |

## 5. 未完成事项

- [ ] Phase 1 提交正式 2025 TOP100 城市数据并让气象目标验证通过。
- [ ] Phase 2 让物理目标集成验证通过。
- [ ] Phase 3 让评分目标集成验证通过。
- [ ] 最终发布前补浏览器和实机运行态测试。

## 6. 文件级变动清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `scripts/validation/fixtures/legacy-baseline-2026-07-17.json` | 新增 | 冻结描述性旧行为 |
| `scripts/validation/validation_common.py` | 新增 | 共用路径、断言、函数提取和报告工具 |
| `scripts/validation/validate_baseline.py` | 新增 | 校验冻结基线与入口同步 |
| `scripts/validation/validate_weather_2025.py` | 新增 | TOP100 月度数据目标验证 |
| `scripts/validation/validate_physics.py` | 新增 | 参考规律与目标物理集成验证 |
| `scripts/validation/validate_scoring.py` | 新增 | 参考规律与目标评分集成验证 |
| `scripts/validation/validate_pmv_v28.py` | 重写 | 可复现参考输入与正确退出码 |
| `scripts/validation/run_validation.py` | 新增 | 两条验证通道统一入口 |
| `README.md`、`README_CN.md` | 修改 | 增加验证命令 |
| `AGENT.md`、`dev-logs/README.md`、`docs/changelog.md` | 修改 | 登记本阶段实施记录 |

## 7. 给下一个 AI 工具的交接

- 当前业务入口仍是 `index.html`，本阶段没有修改模拟逻辑。
- Phase 1 应先冻结 GDP 城市口径和来源许可，再生成 `data/weather/2025/monthly.json`。
- 不要为了让 `validate_baseline.py` 永久通过而回退新实现；它只用于 Phase 0 快照。
- 每完成一个目标模块，应运行对应 validator，再运行 `run_validation.py --profile target` 查看剩余缺口。

## 8. 参考资料

- ISO 7730:2005，Fanger PMV/PPD 计算框架。
- `dev-plans/2026-07-17-codex-proposal-system-audit-and-upgrade.md`。
