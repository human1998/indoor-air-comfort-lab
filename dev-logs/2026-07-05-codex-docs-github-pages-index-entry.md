# GitHub Pages 根目录 index.html 发布入口

**日期**：2026-07-05  
**工具**：Codex  
**执行者**：AI Agent  
**任务类型**：docs  
**状态**：完成  
**关联需求**：GitHub Pages 从仓库根目录托管 HTML 网页  
**关联文件**：
- `index.html`
- `web/latest/v2.0-alpha.html`
- `README.md`
- `AGENT.md`
- `docs/REPO-STRUCTURE.md`
- `docs/AI-COLLABORATION.md`
- `docs/changelog.md`

## 本次目标

让 GitHub Pages 可以直接从仓库根目录发布网页，并把后续 HTML 交付规则改为根目录 `index.html`。

## 已做变动

- 从 `web/latest/v2.0-alpha.html` 复制生成根目录 `index.html`。
- 更新 `README.md`，将入口说明改为 `index.html`。
- 更新 `AGENT.md`，明确 `index.html` 是 GitHub Pages 发布文件。
- 更新 `docs/REPO-STRUCTURE.md`，明确未来交付 HTML 应放在根目录 `index.html`。
- 更新 `docs/AI-COLLABORATION.md`，让 Codex / WorkBuddy 修改网页时优先检查 `index.html`。
- 更新 `docs/changelog.md` 记录本次发布入口调整。

## 文件级变动清单

| 文件 | 动作 | 说明 |
|------|------|------|
| `index.html` | 新增 | GitHub Pages 根目录发布入口，由 `web/latest/v2.0-alpha.html` 同步生成 |
| `README.md` | 修改 | 当前入口改为 `index.html` |
| `AGENT.md` | 修改 | AI 规则改为以根目录 `index.html` 为交付文件 |
| `docs/REPO-STRUCTURE.md` | 修改 | 未来 HTML 交付规则改为根目录 `index.html` |
| `docs/AI-COLLABORATION.md` | 修改 | 协同规则加入 `index.html` |
| `docs/changelog.md` | 修改 | 追加 GitHub Pages 根目录发布入口记录 |

## 验证结果

- 已确认根目录存在 `index.html`。
- 已确认 `index.html` 与 `web/latest/v2.0-alpha.html` 字节大小一致。
- 已确认文档入口已从 `web/latest/v2.0-alpha.html` 调整为 `index.html`。

## 给下一个 AI 工具的交接

- 当前发布文件：`index.html`
- 当前来源快照：`web/latest/v2.0-alpha.html`
- 以后 HTML 交付：优先更新根目录 `index.html`。
- 如果继续保留历史版本，再同步一份到 `web/latest/` 或 `web/v2-comfort/`。
- 不要只修改 `web/latest/v2.0-alpha.html` 后忘记同步 `index.html`。
