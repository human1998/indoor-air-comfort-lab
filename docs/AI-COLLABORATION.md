# AI 协同开发记录协议

> 适用于 Codex、WorkBuddy 以及后续加入本项目的其他 AI 工具。目标是让多个工具在同一个项目中协作时，能够快速看懂彼此做过什么、改了哪些文件、还剩什么风险，避免重复修改和互相覆盖。

---

## 1. 基本原则

1. 不批量重命名历史 Markdown，旧记录保持原样。
2. 从本协议建立后，新增计划和日志必须标明 `工具` 字段。
3. 每次实质性修改后必须留下可追踪记录。
4. 同一时间如果两个工具都要改同一个核心文件，必须先看最近一条相关日志。
5. `index.html` 是 GitHub Pages 发布入口；`web/latest/v2.0-alpha.html` 是当前来源快照。修改前必须确认最近的 dev-log 和当前用户反馈。

---

## 2. 推荐文件命名

从 2026-07-01 起，新增记录推荐使用以下命名：

```text
dev-plans/YYYY-MM-DD-{tool}-{type}-{slug}.md
dev-logs/YYYY-MM-DD-{tool}-{type}-{slug}.md
```

字段说明：

| 字段 | 示例 | 说明 |
|------|------|------|
| `tool` | `codex` / `workbuddy` | 本次主要执行工具 |
| `type` | `req` / `decision` / `bugfix` / `feature` / `docs` / `handoff` | 记录类型 |
| `slug` | `fan-oscillation-arrow` | 3 到 6 个英文单词，说明主题 |

示例：

```text
dev-logs/2026-07-01-codex-bugfix-fan-oscillation-arrow.md
dev-plans/2026-07-01-workbuddy-decision-multi-room-airflow.md
dev-logs/2026-07-01-codex-docs-ai-collaboration-protocol.md
```

历史文件无需重命名；查阅时以内容中的 `工具` 字段为准。

---

## 3. 每次工作前必须读取

按顺序读取：

1. `AGENT.md`
2. `README.md`
3. `docs/REPO-STRUCTURE.md`
4. `docs/AI-COLLABORATION.md`
5. `.workbuddy/memory/MEMORY.md`
6. `.workbuddy/memory/YYYY-MM-DD.md`，如果存在
7. 最近 3 条与当前任务相关的 `dev-logs/` 或 `dev-plans/`

如果任务涉及当前网页，还必须搜索最近日志中的：

```text
index.html
v2.0-alpha.html
canvas
render
particle
heatmap
fan
door
window
humidity
CO2
```

---

## 4. 每次工作后的最低记录

每次实质性工作结束后，至少创建或更新一份 `dev-logs/` 或 `dev-plans/` 记录，并包含以下字段：

```markdown
**日期**：YYYY-MM-DD
**工具**：Codex / WorkBuddy
**执行者**：AI Agent
**任务类型**：feature / bugfix / docs / decision / refactor / validation
**状态**：完成 / 部分完成 / 阻塞
**关联文件**：
- `path/to/file`

## 本次目标

## 已做变动

## 文件级变动清单

| 文件 | 动作 | 说明 |
|------|------|------|
| `path` | 新增 / 修改 / 删除 | 说明 |

## 验证结果

## 未完成事项

## 给下一个 AI 工具的交接
```

`给下一个 AI 工具的交接` 必须写得具体，尤其是：

- 下一步该看哪个文件。
- 不要重复修改哪里。
- 当前方案的限制和风险。
- 是否需要用户确认。

---

## 5. 修改同一文件的协作规则

### 5.1 核心 HTML 文件

`index.html` 是最终发布入口，`web/latest/v2.0-alpha.html` 是当前来源快照。任何工具修改前必须先确认：

- 最近一次谁改了它。
- 改的是渲染、物理模型、UI 还是数据管理。
- 是否已有未完成事项。
- 是否存在用户刚反馈的视觉问题。

### 5.2 文档文件

文档只做增量补充，避免大段重写历史内容。除非用户明确要求整理，否则不要批量改旧记录。

### 5.3 `.workbuddy/memory/`

`.workbuddy/memory/` 是 WorkBuddy 的记忆区：

- Codex 可以读取，用于理解上下文。
- 不主动改写旧记忆文件。
- 如果需要同步给 WorkBuddy，优先写到 `dev-logs/` 或 `dev-plans/`，让 WorkBuddy 自行读取。

---

## 6. 冲突处理

发现以下情况时，必须先记录再继续：

| 情况 | 处理 |
|------|------|
| 两个工具对同一逻辑给出不同结论 | 创建 `dev-plans/YYYY-MM-DD-{tool}-decision-{slug}.md` |
| 一个工具的修改让另一个工具的功能失效 | 创建 `dev-logs/YYYY-MM-DD-{tool}-bugfix-{slug}.md` |
| 用户反馈“还是不对” | 创建或更新反馈/bugfix 记录，说明旧方案为什么不够 |
| 需要重构核心文件 | 先写方案，不直接大改 |

---

## 7. 推荐交接句式

每次日志最后建议写：

```markdown
## 给下一个 AI 工具的交接

- 当前发布文件：`index.html`
- 当前来源快照：`web/latest/v2.0-alpha.html`
- 已完成：{一句话说明}
- 不要重复做：{已经处理过的内容}
- 下一步建议：{具体文件/函数/问题}
- 风险：{仍可能存在的问题}
```

这样 Codex 和 WorkBuddy 都可以快速接上，不需要重新扫描整个项目。
