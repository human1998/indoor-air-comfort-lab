# 2025 中国代表城市月度室外边界数据

## 当前状态

**16 个代表城市、每城 12 个月共 192 条运行时数据已生成、校验并注入两个 HTML 入口。**

直接访问 Copernicus CDS/ADS 需要个人令牌。为避免凭据阻塞，当前运行时采用 Open-Meteo 提供的公开 API 交付通道，并把两类模型数据的性质分别披露：

- 温度、相对湿度、10 m 风和地表气压：Open-Meteo Historical Weather API，显式选择 ERA5 再分析；
- PM2.5、PM10：Open-Meteo Air Quality API，显式选择 CAMS Global 预报归档；
- 月统计：对 API 返回的 2025 年小时序列求算术月平均，风向使用小时风矢量的月平均；
- 空间取点：冻结行政城市中心坐标的最近网格点；
- 单位：°C、%RH、µg/m³、m/s、气象来向角度、hPa。

ERA5 天气是网格再分析；PM 数据是 CAMS Global 预报归档，**不是 EAC4 再分析，也不是城市监测站实测均值**。两者均适合交互模拟的统一室外边界，但不能用于空气质量达标判定，也不能表达道路或城区内部的污染差异。

## 代表城市集合

`../../geography/china-representative-cities.json` 已冻结 16 城，包含：

- 稳定显示顺序 `display_order`；
- 六位行政区划代码；
- 用于再分析网格取点的城市中心经纬度。
- 地形区、气候区、选择轴线和代表性说明。

城市选择覆盖哈尔滨至三亚、喀什至哈尔滨，并包含内蒙古高原、塔里木/准噶尔/关中/四川盆地、青藏/黄土/云贵高原、长江平原与三角洲、东南沿海、珠三角和热带海岛。原 GDP TOP100 清单保留为历史方案资料，不再进入天气构建链。

## 获取和构建（当前公开 API 路径）

公开 API 路径无需 Copernicus 个人令牌。请求响应缓存在 Git 忽略的 `raw-open-meteo/` 中，失败后可以断点重试。

```bash
python3 scripts/build/fetch_open_meteo_weather_2025.py
python3 scripts/validation/validate_weather_2025.py
python3 scripts/build/build_weather_2025.py
python3 scripts/validation/run_validation.py --profile phase1-ui
```

脚本按城市请求 2025 全年数据并聚合为月值；派生的 `monthly.json` 必须恰好包含 16 城 × 12 月 = 192 条记录。直接 Copernicus ERA5 + EAC4 路径仍保留在 `fetch_copernicus_weather_2025.py`，未来配置许可和令牌后可替换当前 PM 归档来源。

## 文件约定

| 文件 | 状态 | 用途 |
|---|---|---|
| `schema.json` | 已更新 | 混合模型归档月度记录 JSON Schema |
| `sources.json` | 已更新 | 当前公开 API 来源、上游模型、处理方法和限制 |
| `raw-open-meteo/` | 已下载、Git 忽略 | 16 城 API 原始 JSON 缓存 |
| `raw/` | 可选、Git 忽略 | 直接 Copernicus NetCDF 下载目录 |
| `monthly.json` | 已生成并验证 | 192 条运行时单一事实源 |

构建器不会接受缺城市、缺月份、越界值、错误单位口径，或未明确区分天气再分析与 PM 预报归档的记录。
