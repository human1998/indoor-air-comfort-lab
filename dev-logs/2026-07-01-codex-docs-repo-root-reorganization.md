# 仓库根目录整理与 GitHub 结构固定

**日期**：2026-07-01  
**工具**：Codex  
**执行者**：AI Agent  
**任务类型**：docs  
**状态**：完成  
**关联需求**：根目录清理、GitHub 仓库命名、后续 AI 路径规范  
**关联版本**：仓库结构整理  
**关联文件**：
- `README.md`
- `AGENT.md`
- `docs/REPO-STRUCTURE.md`
- `docs/AI-COLLABORATION.md`
- `docs/changelog.md`
- `.gitignore`

## 本次目标

整理项目根目录，给出适合 GitHub 的英文仓库名，并固定后续文件放置规则，避免继续在根目录堆放散文件。

## 已做变动

- 建议 GitHub 仓库名使用 `indoor-air-comfort-lab`。
- 将根目录构建脚本迁移到 `scripts/build/`。
- 将验证脚本迁移到 `scripts/validation/`。
- 将旧原型迁移到 `archive/prototypes/`。
- 将重复旧需求文档迁移到 `archive/legacy-docs/`。
- 重写 `AGENT.md`，改成仓库级规则，而不是阶段性开发草稿。
- 新增 `docs/REPO-STRUCTURE.md`，统一说明当前路径和未来新文件位置。
- 新增 `.gitignore`，忽略本地记忆与 Finder 垃圾文件。

## 文件级变动清单

| 文件 | 动作 | 说明 |
|------|------|------|
| `scripts/build/` | 新增目录并迁入文件 | 统一放置构建脚本 |
| `scripts/validation/` | 新增目录并迁入文件 | 统一放置验证脚本 |
| `archive/prototypes/` | 新增目录并迁入文件 | 归档旧原型 HTML |
| `archive/legacy-docs/` | 新增目录并迁入文件 | 归档重复旧文档 |
| `README.md` | 修改 | 改成 GitHub 入口文档 |
| `AGENT.md` | 修改 | 改成仓库规则与路径规则 |
| `docs/REPO-STRUCTURE.md` | 新增 | 持久化路径地图 |
| `docs/AI-COLLABORATION.md` | 修改 | 接入 `docs/REPO-STRUCTURE.md` |
| `docs/changelog.md` | 修改 | 追加本次仓库整理记录 |
| `.gitignore` | 新增 | 忽略 `.DS_Store` 与 `.workbuddy/` |

## 验证结果

- 已确认根目录只保留入口文档和主目录，不再有构建脚本、验证脚本、旧原型、重复旧需求文档。
- 已确认 `README.md`、`AGENT.md`、`docs/REPO-STRUCTURE.md` 三者之间路径口径一致。
- 已确认协同文档读序中加入 `docs/REPO-STRUCTURE.md`。

## 未完成事项

- [ ] 如后续还要上传 GitHub，建议补一个英文 `LICENSE`。
- [ ] 如后续引入更多工具链，可在 `scripts/` 下继续细分子目录。

## 给下一个 AI 工具的交接

- 当前核心文件：`web/latest/v2.0-alpha.html`
- 当前路径规则：先读 `README.md`、`AGENT.md`、`docs/REPO-STRUCTURE.md`
- 不要重复做：不要再把新脚本、新原型、新旧文档直接放回根目录。
- 下一步建议：若继续 GitHub 准备工作，可补仓库简介、许可证、首个发布说明。
- 风险：历史 `dev-logs/` 里仍会出现旧脚本路径，这是历史记录，正常保留，不应批量重写。
