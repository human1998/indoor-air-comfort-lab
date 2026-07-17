# 开发日志目录

> 本目录记录项目开发过程中的所有技术变动、决策和实现细节。

---

## 目录用途

`dev-logs/` 用于记录**开发过程中的技术细节**，包括：
- 代码实现的具体步骤
- 遇到的问题和解决方案
- 技术选型的决策过程
- 性能优化记录
- Bug 修复过程

---

## 文件命名规范

从 `docs/AI-COLLABORATION.md` 建立后，新增开发日志优先使用带工具名的格式：

```
{YYYY-MM-DD}-{tool}-{类型}-{简短描述}.md
```

**示例：**
- `2026-07-01-codex-bugfix-fan-arrow.md` — Codex 修复循环扇箭头
- `2026-07-01-workbuddy-feature-multi-room-flow.md` — WorkBuddy 实现多房间气流

历史文件可以继续保留旧命名，不需要批量重命名。

旧格式仍可识别：

```
{YYYY-MM-DD}-{功能模块}-{简短描述}.md
```

**示例：**
- `2026-07-01-humidity-simulation.md` — 湿度模拟功能开发日志
- `2026-07-02-pmv-calculation.md` — PMV 计算过程日志
- `2026-07-03-bugfix-particle-collision.md` — 粒子碰撞 Bug 修复

---

## 日志内容模板

每个开发日志应包含以下结构：

```markdown
# {功能名称} 开发日志

**日期**：YYYY-MM-DD  
**开发者**：{AI Agent / 用户姓名}  
**工具**：Codex / WorkBuddy / 其他  
**任务类型**：feature / bugfix / docs / decision / refactor / validation  
**状态**：完成 / 部分完成 / 阻塞  
**关联需求**：REQ-XXX  
**关联版本**：v{X.Y}
**关联文件**：
- `path/to/file`

---

## 1. 开发目标

{描述本次开发要达成的目标}

## 2. 实现过程

### 2.1 物理模型
{描述使用的物理公式、参数来源}

### 2.2 代码实现
{关键代码逻辑说明}

### 2.3 测试验证
{测试方法和结果}

## 3. 遇到的问题

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| {问题1} | {原因} | {方案} |

## 4. 未完成事项

- [ ] {待完成项1}
- [ ] {待完成项2}

## 5. 文件级变动清单

| 文件 | 动作 | 说明 |
|------|------|------|
| `path/to/file` | 新增 / 修改 / 删除 | {说明} |

## 6. 给下一个 AI 工具的交接

- 当前核心文件：`{文件路径}`
- 已完成：{一句话说明}
- 不要重复做：{已经处理过的内容}
- 下一步建议：{具体文件/函数/问题}
- 风险：{仍可能存在的问题}

## 7. 参考资料

- {标准/论文名称} — {链接}
```

---

## 自动写入规则

### Agent 自动写入触发条件

以下情况 **必须** 自动创建或更新开发日志：

| 触发条件 | 动作 | 文件位置 |
|---------|------|----------|
| 创建新 HTML 版本 | 创建新日志文件 | `dev-logs/{日期}-v{版本号}-release.md` |
| 实现新的物理模型 | 创建新日志文件 | `dev-logs/{日期}-{模型名}.md` |
| 修复 Bug | 创建新日志文件 | `dev-logs/{日期}-bugfix-{简述}.md` |
| 需求变更 | 更新对应日志 | 追加到相关日志文件 |
| 性能优化 | 创建新日志文件 | `dev-logs/{日期}-optimization-{简述}.md` |

### 自动写入流程

```
Step 1: 判断本次开发的性质（新功能/修复/优化）
Step 2: 按照命名规范生成文件名
Step 3: 使用模板填充内容，必须写明工具、文件级变动清单和交接事项
Step 4: 写入 dev-logs/ 目录
Step 5: 在 AGENT.md 的当日工作记录中附上日志链接
```

---

## 与 changelog.md 的区别

| 文档 | 面向读者 | 内容粒度 | 更新频率 |
|------|---------|---------|---------|
| `docs/changelog.md` | 用户/产品经理 | 版本级、功能级 | 每个版本发布时 |
| `dev-logs/*.md` | 开发者 | 代码级、实现级 | 每次开发会话 |

**简单来说：**
- `changelog.md` 回答 "加了什么功能"
- `dev-logs/` 回答 "怎么实现的、遇到了什么问题"

---

## 当前日志索引

| 日期 | 文件 | 内容简述 |
|------|------|---------|
| 2026-07-17 | `2026-07-17-codex-feature-responsive-home-toy.md` | 手机/iPad HUD 非遮挡布局、HomeModel、多区压力/污染物输运、ToyBridge、云档与发布 ZIP |
| 2026-07-17 | `2026-07-17-codex-feature-onboarding-timeline-responsive-ui.md` | 一屏引导、只读全过程时间线回放、游戏字号/卡片与手机/平板响应式优化 |
| 2026-07-17 | `2026-07-17-codex-validation-release-readiness-phase6a.md` | Phase 6A：自包含发布物、触控/键盘/无障碍收口、真实 Chrome 桌面/移动端发布门禁与外部实机边界 |
| 2026-07-17 | `2026-07-17-codex-feature-game-feedback-phase5e.md` | Phase 5E：15/60分钟操作后相关变化、全过程行为成就证据与公平性边界；Phase 5完成 |
| 2026-07-17 | `2026-07-17-codex-feature-game-events-phase5d.md` | Phase 5D：确定性场景事件、运行时数据源隔离、能耗/峰值预算HUD与结算披露 |
| 2026-07-17 | `2026-07-17-codex-feature-game-decisions-phase5c.md` | Phase 5C：互动决策点、运行中设备动作、动作审计日志和快速模式兼容 |
| 2026-07-17 | `2026-07-17-codex-refactor-gameplay-phase5ab.md` | Phase 5A/B：场景真实性、游戏基线恢复、有效预览和长周期自适应批处理 |
| 2026-07-17 | `2026-07-17-codex-feature-onboarding-phase4.md` | Phase 4：首次使用引导、永久帮助入口、键盘/移动端可用性及真实浏览器验证；Phase 5审计完成 |
| 2026-07-17 | `2026-07-17-codex-refactor-scoring-phase3.md` | Phase 3：沙盘/游戏显式评分档案、时长加权、面积能耗归一和严重暴露安全门控 |
| 2026-07-17 | `2026-07-17-codex-refactor-pressure-network-phase2c.md` | Phase 2C：多开口风压/热压网络、设备显热回注及真实应用轨迹验证；Phase 2完成 |
| 2026-07-17 | `2026-07-17-codex-feature-physics-phase2b.md` | 系统升级 Phase 2B：净化器全链路、动态解析验证、刷新率无关时钟与高风速 PMV 稳定性；Phase 2约85% |
| 2026-07-17 | `2026-07-17-codex-refactor-physics-phase2a.md` | 系统升级 Phase 2A：统一沙盘/游戏求解器，加入含湿量、闭合流量、有效热容量与实际设备功率；Phase 2约65% |
| 2026-07-17 | `2026-07-17-codex-feature-weather-boundary-phase1.md` | 系统升级 Phase 1 完成：16城×12月数据、手动边界、公开 API 链路、混合模型来源披露及浏览器验证 |
| 2026-07-17 | `2026-07-17-codex-validation-phase0-baseline.md` | 系统升级 Phase 0：冻结旧行为并建立气象、物理、评分和 PMV 自动验证门禁 |

---

> **维护规则**：每次完成实质性开发工作后，Agent 必须在本目录下创建对应日志文件，并在 `docs/changelog.md` 中追加简要说明。
