# AI 协同开发记录协议补充

**日期**：2026-07-01  
**工具**：Codex  
**执行者**：AI Agent  
**任务类型**：docs  
**状态**：完成  
**关联需求**：多 AI 工具协同开发记录规范  
**关联版本**：项目文档规范 v1.2  
**关联文件**：
- `docs/AI-COLLABORATION.md`
- `AGENT.md`
- `README.md`
- `dev-logs/README.md`
- `dev-plans/README.md`

---

## 1. 本次目标

为 Codex 和 WorkBuddy 同时参与项目开发建立统一记录协议，避免两个 AI 工具重复修改同一文件、遗漏对方的上下文，或无法判断当前 HTML / 文档的最新状态。

## 2. 已做变动

- 新增 `docs/AI-COLLABORATION.md`，作为多 AI 协作的中心协议。
- 更新 `AGENT.md`，把协同协议加入每次进入项目的必读清单。
- 更新 `README.md`，在目录结构和自动写入规则中加入协同协议入口。
- 更新 `dev-logs/README.md`，新增带工具名的日志命名规则和交接模板。
- 更新 `dev-plans/README.md`，新增带工具名的计划命名规则和文件级影响预估。

## 3. 文件级变动清单

| 文件 | 动作 | 说明 |
|------|------|------|
| `docs/AI-COLLABORATION.md` | 新增 | Codex / WorkBuddy 协同记录协议 |
| `AGENT.md` | 修改 | 新增必读协议、命名规范、协同规则，版本升至 v1.2 |
| `README.md` | 修改 | 目录结构加入协同协议，自动写入规则加入多 AI 提示 |
| `dev-logs/README.md` | 修改 | 日志模板加入工具、任务类型、文件级变动、交接事项 |
| `dev-plans/README.md` | 修改 | 计划模板加入工具、状态、文件级影响、交接事项 |

## 4. 验证结果

- 已确认项目内存在 `.workbuddy/memory/`，但未改写旧记忆文件。
- 旧 Markdown 文件未重命名，避免破坏历史索引。
- 新规则采用向前兼容方式：旧命名仍有效，新记录推荐带工具名。

## 5. 未完成事项

- [ ] 后续 Codex / WorkBuddy 新增日志时，应按 `YYYY-MM-DD-{tool}-{type}-{slug}.md` 命名。
- [ ] 如果 WorkBuddy 有自己的固定日志格式，可在 `docs/AI-COLLABORATION.md` 中补充兼容字段。

## 6. 给下一个 AI 工具的交接

- 当前协同入口：`docs/AI-COLLABORATION.md`
- 已完成：建立 Codex / WorkBuddy 的统一记录协议和模板入口。
- 不要重复做：不要批量重命名历史 Markdown，不要直接改写 `.workbuddy/memory/` 旧文件。
- 下一步建议：之后每次改 `web/latest/v2.0-alpha.html` 前，先读最近 3 条相关 `dev-logs/`。
- 风险：如果 WorkBuddy 不读取 `AGENT.md` 或 `README.md`，仍可能漏掉协议；建议用户在 WorkBuddy 任务开头明确要求读取 `docs/AI-COLLABORATION.md`。
