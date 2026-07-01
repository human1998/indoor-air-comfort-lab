# 开发日志 — REQ-07 综合舒适度评分

**日期**：2026-07-01  
**版本**：v2.4  
**范围**：`web/v2-comfort/v2.0-alpha.html`  
**构建**：`build_v2_comfort_score.py`

## 功能描述

将已有物理量（PMV、PM2.5、CO₂、湿度、压差）整合为单一 0-100 综合舒适度评分，分级显示。

## 评分算法

```
子项评分 (0-100)：
  PMV 评分  = max(0, 100 - |PMV| × 33.33)         # PMV=0→100, PMV=±3→0
  PM2.5 评分 = max(0, 100 - PM2.5/150 × 100)       # 0→100, 150→0 (WHO)
  CO₂ 评分   = max(0, 100 - (CO₂-400)/1600 × 100)  # 400→100, 2000→0
  湿度评分   = max(0, 100 × (1 - (|RH-50|/40)²))  # 50%→100 (高斯平方衰减)

加权综合 = PMV × 0.40 + PM2.5 × 0.25 + CO₂ × 0.20 + 湿度 × 0.15
正压加成 = +0.5×正压Pa (上限5分, 仅在正压时生效)
最终评分 = round(clamp(0, 100))

分级 (COMFORT_GRADES)：
  90-100  → 🌟 极佳 (emerald)
  75-89   → 👍 良好 (green)
  60-74   → 😐 一般 (amber)
  40-59   → 😟 较差 (orange)
  0-39    → 😰 恶劣 (red)
```

## 新增 UI

### HUD 顶部仪表盘 (comfortGauge)
- SVG 圆环进度条（周长 213.6，按比例 dasharray）
- 中心大字显示分数，色随等级变
- 右侧 4 条分维度进度条（热舒适/颗粒物/CO₂/湿度）
- absolute 居中定位，pointer-events-none

### 建议面板顶部摘要 (suggScoreBar)
- 圆形 badge 显示分数，12 列数据表格新增第 2 列

## 新增函数

| 函数 | 行 | 说明 |
|------|----|------|
| COMFORT_GRADES | 常量 | 5 级分级定义（min/label/color 等） |
| calculateComfortScore() | JS ~60行 | 4 项子评分 + 加权 + 正压加成 + 分级 |
| renderComfortScore(cs) | JS ~50行 | 渲染仪表盘 + 小条 + 建议面板摘要 |

## 技术决策

1. **PMV 权重 40%**：热舒适是核心体验，其余三项各 20-25%
2. **湿度用高斯平方衰减**：最佳区间宽于线性（40-60% 均 >93 分）
3. **正压加成上限 5 分**：防止极端正压虚高，仅为 bonus
4. **舒适度评分入录制快照**：collectFullState 的 snapshots 中加 `comfortScore` 字段
5. **仪表盘 pointer-events-none**：不阻挡 Canvas 拖拽交互

## 影响评估

| 模块 | 变更 |
|------|------|
| HUD 区域 | 新增独立 comfortGauge 仪表盘（z-20） |
| 建议面板 | 顶部新增分数摘要（suggScoreBar） |
| 录制快照 | snapshot 新增 comfortScore 字段 |
| 录制摘要 | 新增"综合舒适度评分"卡片（5 列→6 列摘要） |
| 录制表格 | 新增第 2 列（时间后、温度前） |
| CSV 导出 | 新增第 2 列 "舒适度评分" |

## 验证

- JS 语法：✅ Node.js new Function
- DOM ID：13 个全部 1 次出现
- 所有历史函数未破坏：✅ calculatePMV / evaluateSuggestions / initDepositionGrid / loadPreset
