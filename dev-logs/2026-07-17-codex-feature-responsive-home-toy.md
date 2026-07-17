# 响应式全屋空气模拟与 bilibili Toy 发布开发日志

**日期**：2026-07-17  
**开发者**：Codex  
**工具**：Codex  
**任务类型**：feature / refactor / validation / release  
**状态**：核心 MVP 完成；外部平台预览待执行  
**关联需求**：REQ-18、REQ-19、REQ-21  
**关联版本**：v4.0-alpha

## 1. 开发目标

修复手机 HUD 覆盖房间和 iPad 卡片拉伸；在保留默认单房间行为的基础上提供多房间户型、逐房间设备状态和跨房间压力/污染物输运；准备可上传的 bilibili Toy ZIP 与三张封面。

## 2. 核心实现

### 2.1 响应式布局

- 主区域拆为 header、status、stage、advice 四个网格区域，不再让 HUD 绝对覆盖 Canvas。
- 手机默认紧凑 HUD；可切换完整或隐藏状态，偏好按设备/方向保存。
- 600–1099px 平板使用主画布加 280–330px 状态栏，HUD 卡片宽度有上限。
- Canvas 由 `ResizeObserver` 按真实容器尺寸重算，不再固定减去 120px。

### 2.2 多房间模型

- 新增 `HomeModel schemaVersion: 3`，默认把旧状态包装为一个房间。
- 支持客厅、主卧、次卧/书房、厨房、卫生间、走廊和自定义模板；限制 1–6 个轴对齐矩形房间。
- 新房可通过门或开放通道连接到既有房间；连接在两侧房间镜像显示并同步开度、宽高。
- 总览绘制房间评分、温度、CO₂、PM2.5 和跨房间净流向；点击房间进入原有详细组件编辑页面。

### 2.3 多区物理

- 外窗、外门、围护泄漏和房间连接统一为压力网络边。
- 使用阻尼 Newton、中心差分 Jacobian 和高斯消元求解逐房间压力；近零压差大开口使用更细的数值尺度。
- 对温度、含湿量、CO₂、TVOC、PM1、PM2.5 和 PM10 使用供体侧浓度做跨房间输运；开放通道增加双向交换项。
- 当前前台房间继续走成熟单房间详细求解，后台房间走轻量源汇模型；避免前台室外交换被重复计算。

### 2.4 Toy 与发布包

- `ToyBridge` 统一封装能力检测、动作埋点、用户资料、视频跳转、云存储和成绩提交；当前排行榜不启用。
- 云档固定分块，每块小于 SDK 1KB 限制，使用 manifest、checksum、commit；损坏或不完整时拒绝应用。
- 封面复制到 `assets/images/bilibili-toy/`；构建器生成 5.12 MiB ZIP，并检查入口、路径和 20 MiB 上限。

## 3. 验证结果

- 原 release 静态门禁：10/10。
- 原 release 桌面/移动 Chrome：7/7。
- 新响应式、多房间、压力网络和 Toy 云档 Chrome：6/6。
- Toy ZIP：根目录 `index.html`，共 4 个文件，5.12 MiB。
- `index.html` 与 `web/latest/v2.0-alpha.html` 构建后字节一致。

## 4. 已知边界

- 高级户型拖移、网格吸附、任意相邻墙选择和非矩形/复式空间未进入本次矩形房间 MVP。
- 后台房间采用轻量源汇模型，详细粒子和风扇射流只渲染/求解当前房间；不宣称为专业 CFD。
- B站发布后台、登录态云档、App WebView、Safari 与 iPad 真机需要用户在真实平台完成最终预览。
- 未自动上传、未发布、未固定最终 slug，也未启用排行榜。

## 5. 主要文件

| 文件 | 动作 | 说明 |
|---|---|---|
| `index.html` / `web/latest/v2.0-alpha.html` | 修改 | 新布局、入口集成、HomeModel 与 Toy 模块内嵌 |
| `src/app/home-lab.js` | 新增 | 户型、房间、连接、多区求解和总览 |
| `src/platform/toy-bridge.js` | 新增 | Toy SDK 降级适配层 |
| `scripts/build/embed_app_modules.py` | 新增 | 源模块注入双 HTML 入口 |
| `scripts/build/build_bilibili_toy.py` | 新增 | Toy ZIP 构建与门禁 |
| `scripts/validation/validate_home_lab_browser.py` | 新增 | 三视口与多房间真实 Chrome 门禁 |
| `assets/images/bilibili-toy/*` | 新增 | 16:9、4:3、3:4 封面 |
| `docs/bilibili-toy-release.md` | 新增 | 发布信息、构建和人工检查单 |

## 6. 给下一个工具的交接

- 源模块修改后必须先运行 `python3 scripts/build/embed_app_modules.py`。
- 发布前运行 `python3 scripts/validation/run_validation.py --profile release` 和 `python3 scripts/build/build_bilibili_toy.py`。
- 不要把排行榜打开，除非已固定场景、榜位与挑战时长。
- 不要在未通过 B站预览的情况下把后台发布状态写成完成。
