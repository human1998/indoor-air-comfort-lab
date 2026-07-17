# bilibili Toy 发布交付说明

更新时间：2026-07-17

## 发布信息

- 推荐 slug：`indoor-air-comfort-lab`（首次发布前仍需在后台最终确认，发布后不应再改）
- 推荐标题：`灰尘从哪来？室内空气舒适模拟器`
- 入口：ZIP 根目录 `index.html`
- 主封面：`assets/images/bilibili-toy/cover-16x9.png`
- 备用卡片封面：`assets/images/bilibili-toy/cover-4x3.png`
- 竖版传播图：`assets/images/bilibili-toy/cover-3x4.png`
- 产品说明：教学与方案比较模型，不是传感器实测、专业 CFD 或合规检测工具。

## 构建

```bash
python3 scripts/build/embed_app_modules.py
python3 scripts/build/build_bilibili_toy.py
```

输出为 `dist/bilibili-toy/indoor-air-comfort-lab-v4.0-alpha.zip`。构建器会检查：

- 根目录存在 `index.html`；
- 入口与仓库发布入口字节一致；
- 不含本机绝对路径、`file://` 或 localhost 依赖；
- 三张封面使用稳定 ASCII 文件名；
- ZIP 小于 20 MiB。

## Toy SDK 行为

- 非 B站环境不加载 SDK，核心模拟、本地存档和旧版游戏保持可用。
- B站环境按能力检测启用动作埋点与当前户型云同步。
- 云存储使用固定分块、manifest、checksum 和 commit；读取校验失败时不应用数据，本地存档不被覆盖。
- 排行榜保持关闭；在固定挑战、榜位和时长前不提交成绩。
- 视频跳转接口已封装，但没有配置 BV 号，因此当前界面不展示跳转按钮。

## 尚需在发布后台人工完成

1. 确认 slug、标题、简介和内容声明。
2. 上传 ZIP，分别预览手机 App WebView、手机浏览器、iPad 和 PC。
3. 用 `cover-16x9.png` 作为首选封面，检查平台实际裁切；必要时改用 4:3 备用图。
4. 用已登录账号实测云同步；未登录时应看到降级提示，且本地模拟不受影响。
5. 预览通过后再点击发布；本仓库构建流程不会自动上传或发布。
