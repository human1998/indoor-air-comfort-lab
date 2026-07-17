# Phase 6A 发布准备与桌面/移动端验证日志

**日期**：2026-07-17  
**工具**：Codex  
**执行者**：AI Agent  
**任务类型**：validation / release / accessibility / docs  
**状态**：完成；外部实机校准继续作为 Phase 6B  
**关联文件**：
- `index.html`
- `web/latest/v2.0-alpha.html`
- `scripts/build/embed_tailwind_css.py`
- `scripts/build/tailwind-input.css`
- `scripts/validation/validate_release_readiness.py`
- `scripts/validation/validate_release_browser.py`
- `scripts/validation/run_validation.py`
- `README.md`
- `README_CN.md`
- `papers/03-空气质量评价体系.md`
- `papers/04-空气污染物分类与来源.md`
- `papers/README.md`

## 本次目标

将 Phase 0–5 的可运行成果收束为无需外部运行时依赖的单文件发布物，建立发布静态门禁与真实 Chrome 桌面/移动端冒烟测试，并明确不能在当前机器上替代完成的实机验收边界。

## 已做变动

- 将 Tailwind 浏览器 CDN 改为构建期生成并内嵌的压缩 CSS；应用直接打开或离线运行时不再依赖外部脚本。
- 统一网页标题、主标题和双语 README 的 `v4.0-alpha` 版本标识。
- 加入 data URI favicon，消除本地服务默认 `/favicon.ico` 404。
- Canvas 交互从鼠标事件改为 Pointer Events，并加入方向键移动、Delete/Backspace 删除、Esc 取消选择及指针捕获。
- 为 Canvas、游戏进度、状态反馈和结果区补充键盘焦点、ARIA live/progress 语义与结算焦点管理。
- 加入 `100dvh`、安全区 inset、移动端 44px 触控目标和 Canvas 最小尺寸保护；390×844 视口无横向溢出。
- 删除发布物中的 `console.log`；CSV 下载对象 URL 改为延迟回收，降低浏览器过早回收风险。
- 新增 10 项发布静态门禁与 7 项真实 Chrome 桌面/移动端冒烟测试，并接入统一 `release` 档案。
- 更新 GB 3095—2026、GB/T 18883—2022 的当前状态、实施日期和适用边界；项目综合分继续明确为教学比较分，不冒充监管 AQI。

## 文件级变动清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `index.html` / `web/latest/v2.0-alpha.html` | 修改 | 内嵌 CSS、版本统一、触控/键盘/ARIA/安全区和下载兼容修复 |
| `scripts/build/embed_tailwind_css.py` | 新增 | 固定 Tailwind 3.4.17，构建并内嵌发布 CSS |
| `scripts/build/tailwind-input.css` | 新增 | Tailwind 构建入口 |
| `scripts/validation/validate_release_readiness.py` | 新增 | 自包含、元数据、移动触控、免责声明、DOM 和验证接线门禁 |
| `scripts/validation/validate_release_browser.py` | 新增 | 真实 Chrome 桌面/移动端、游戏恢复、有限值和存储异常冒烟测试 |
| `scripts/validation/run_validation.py` | 修改 | 新增 `release` 验证档案 |
| `README.md` / `README_CN.md` | 修改 | 构建方式、浏览器基线和发布验证命令 |
| `papers/03-空气质量评价体系.md` 等 | 修改 | 现行空气质量标准和分阶段限值说明 |

## 验证结果

- `phase0`、`phase1-ui`、`phase4-ui`、`phase5-game`、`target`、`browser`、`release` 七个统一验证档案全部以零失败结束。
- 发布静态门禁 10/10、发布真实 Chrome 冒烟 7/7；完整浏览器物理 9/9、评分 6/6、游戏场景 9/9、互动决策 7/7、事件预算 7/7、反馈成就 6/6。
- 24小时/1周/1月完整策略推演在最终浏览器回归中分别约 4.00/2.21/3.85 秒，均低于 8 秒门禁。
- `git diff --check` 通过；`index.html` 与 `web/latest/v2.0-alpha.html` 字节一致，SHA-1 均为 `8bcff09a8c425c91305e5cd199d53edbe6042cee`。
- Chrome 150 可用于真实浏览器自动化；桌面主流程、城市/手动气象、引导、游戏开始/取消/恢复及有限数值均纳入门禁。
- Chrome 390×844 移动视口无横向溢出，结果内容可滚动。
- localStorage 被阻止时，引导仍按回退路径运行，不阻断应用启动。
- Safari 26.5 与 `safaridriver` 已安装，但本机未建立 Remote Automation 会话，因此不能标记为 Safari 已验证。
- Microsoft Edge 和 Firefox 未安装；Edge 及真实 iOS/iPadOS 触控仍需外部设备验收。

## 未完成事项

- Phase 6B：Safari 桌面真实流程、iPhone/iPad 真机触控与安全区、Edge 桌面流程。
- Phase 6B：与 NIST CONTAM 或公开可复现多区基准案例进行外部数值对比，并记录输入、容差和偏差来源。
- 可选：5 人新手可用性测试；该项不能用自动化冒烟测试替代。

## 给下一个 AI 工具的交接

- 发布入口和来源快照必须保持字节一致；修改 HTML 后先运行构建脚本再机械同步。
- 不要重新引入浏览器 Tailwind CDN；新增动态 class 后需重新运行 `embed_tailwind_css.py`。
- 不要把 Chrome 移动视口等同于 iPhone/iPad 真机验证，也不要把已安装 Safari 等同于已通过测试。
- 下一步优先收集 Safari/iOS/Edge 实机证据，再执行 CONTAM 基准对比；若基准输入不可公开复现，应保留为待验证而不是主观调参。
