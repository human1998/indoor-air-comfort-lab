# 2026-07-01 Bugfix: v2.0-alpha 房间画布空白

## 问题现象

`web/latest/v2.0-alpha.html` 打开后，顶部 HUD 能更新，但主 Canvas 只显示外框，不显示房间、墙体、网格和组件；右下建议面板长期停留在“系统评估中...”。

## 根因

1. `evaluateSuggestions()` 中直接引用 `isHumanActive`，但该变量只在 `stepSimulation()` 内部局部定义，没有传入建议引擎，也不是全局状态。建议引擎首次运行时会触发 `ReferenceError`，导致动画循环中断。
2. 主循环此前没有错误隔离，`stepSimulation()`、热力图、室外风等辅助模块任一异常都会阻止后续 `renderScene()` 绘制房间。
3. 保存按钮缺少 `id="saveBtn"`，点击保存时会触发空引用错误。
4. Canvas resize 使用连续 `ctx.scale(dpr, dpr)`，多次 resize 后可能叠加缩放，改为 `ctx.setTransform(...)` 重置 DPR 变换。

## 修复内容

- 在 `evaluateSuggestions()` 内部重新计算 `hasHumanActive`，替代未定义的 `isHumanActive`。
- 为主循环增加 `stepSimulation()` 和 `renderScene()` 的独立 try/catch，避免非核心模块拖死房间绘制。
- 为 `renderOutdoorWind()` 和 `renderHeatmap()` 增加局部错误隔离。
- 初始化后立即执行一次 `renderScene()`，保证首屏先有房间画面。
- 补齐保存按钮 `id="saveBtn"`。
- Canvas 尺寸更新时使用 `ctx.setTransform(dpr, 0, 0, dpr, 0, 0)`。

## 验证

- 内联脚本语法检查通过。
- `getElementById(...)` 静态引用检查通过，除动态创建的 `presetToast` 外无缺失 id。

