# Phase 1 城市数据接口与手动室外边界

**日期**：2026-07-17  
**开发者**：AI Agent  
**工具**：Codex  
**任务类型**：feature / data / validation  
**状态**：已完成（100%）；192 条月度数据已生成、验证并注入运行时  
**关联需求**：`dev-plans/2026-07-17-codex-proposal-system-audit-and-upgrade.md` Phase 1  
**关联版本**：v4.0-alpha  
**关联文件**：
- `index.html`
- `web/latest/v2.0-alpha.html`
- `data/weather/2025/`
- `data/economy/city-gdp-top100-2025.sources.json`
- `data/economy/city-gdp-top100-2025.json`
- `data/geography/china-representative-cities.json`
- `scripts/build/build_city_gdp_top100_2025.py`
- `scripts/build/fetch_copernicus_weather_2025.py`
- `scripts/build/fetch_open_meteo_weather_2025.py`
- `scripts/build/build_weather_2025.py`
- `scripts/validation/validate_weather_2025.py`
- `scripts/validation/validate_weather_ui.py`

---

## 1. 开发目标

在不把模型数据冒充站点实测、也不把预报归档冒充 EAC4 再分析的前提下，完成 16 个地形/气候代表城市数据包、手动测试模式、来源追踪、保存/录制兼容和自动验证。直接 Copernicus 下载链路保留，当前运行时通过公开 Open-Meteo API 获取 ERA5 天气再分析与 CAMS Global PM 预报归档。

## 2. 已实现

### 2.1 数据模式和界面

- 新增“城市数据 / 手动测试”两种室外边界模式。
- 城市模式保留武汉旧版示例，但醒目标注“非2025实测”，不再把它伪装成权威历史数据。
- 手动模式支持温度、相对湿度、PM2.5、PM10、风速和气象来向角度。
- 手动模式使用恒定边界，不叠加城市模式的合成昼夜曲线。
- 显示数据来源、质量标志和当前数据状态。

### 2.2 输入与状态联动

- `0°C`、`0 µg/m³`、`0 m/s` 和 `0°` 均按合法值处理，不再被 `value || oldValue` 吞掉。
- UI 输入范围与求解器保护范围分离，越界或非有限数不会覆盖当前边界。
- `applyOutdoorWeatherData()` 现在可以实际覆盖温度、湿度、PM2.5、PM10和风参数；和风天气风速由 km/h 转换为 m/s。
- 保存/加载包含数据模式、城市代码和手动边界。
- 录制及 CSV 增加室外 PM10、数据模式、城市、来源和质量标志。

### 2.3 数据工程

- 新增正式 JSON Schema、数据来源登记和 GDP 清单来源登记。
- `validate_weather_2025.py` 要求恰好 16 城 × 12 月、显示顺序 1-16、地形/气候元数据、单位/范围/来源/质量标志完整。
- `build_weather_2025.py` 只在目标数据全部通过后，才把压缩数据包同步注入两个 HTML 入口。
- 新增 `phase1-ui` 验证通道。
- 冻结 16 城代表样本、六位行政区划代码、城市中心经纬度、地形区、气候区和选择理由。
- 新增 Copernicus 官方请求脚本：ERA5 提供温度/露点/风/气压，EAC4 提供 PM2.5/PM10。
- 下载范围限制到中国城市包络；原始 NetCDF 被 Git 忽略，派生月表才允许进入运行时。
- 转换器已用临时合成 NetCDF 及 ZIP 响应验证，能够生成并通过 16 城 × 12 月 = 192 条完整性门禁。
- UI 和 Schema 已从 `observed` 统一改为 `reanalysis`，防止把网格再分析误称为城市站点观测。
- 新增无需个人令牌的 Open-Meteo 获取器，完成 16 城全年原始响应缓存、小时序列月聚合和断点重试。
- 生成 `monthly.json` 共 192 条记录，所有字段覆盖率均为 100%；注入两个 HTML 入口后 SHA-1 一致。
- 运行时改为 `mixed_model_archive`：天气明确标记 `reanalysis`，PM 明确标记 `forecast_archive`，质量标志为 `model_archive`。

## 3. 数据源决策与核验结论

### 3.1 当前直接可用路径：Open-Meteo + Copernicus 上游模型

- Open-Meteo Historical Weather API 显式选择 ERA5，提供 2025 小时温度、相对湿度、10 m 风和地表气压。
- Open-Meteo Air Quality API 显式选择 CAMS Global，提供 PM2.5/PM10 预报归档。
- 当前 PM 数据不是 EAC4 再分析，也不是监管监测站观测；UI、Schema、录制和来源卡均明确披露。
- 直接 CDS/ADS 的 ERA5 + EAC4 下载脚本继续保留，未来有个人令牌和许可时可作为可替换的数据升级路径。

### 3.2 原中国气象局路径（不再阻塞首期）

“中国地面气象观测历史数据集（月值）”包含 1995 年以来的温度、气压、湿度和风等要素，更新至 2026 年；平台标明共享级别为“教育科研实名注册用户访问”。当前未取得用户授权下载文件，因此仓库没有提交任何推测值。

### 3.3 原生态环境部 / 中国环境监测总站路径（不再阻塞首期）

2025 月报公开了全国 339 城总体结果、168 个重点城市范围及部分城市/区域明细，但报告本身不提供 TOP100 每城每月完整 PM2.5/PM10 表。不能仅凭公开月报生成 1200 条城市 PM 记录。

### 3.4 城市范围调整

用户将范围从 GDP TOP100 调整为 16 个中国代表城市。样本纬度覆盖哈尔滨至三亚，经度覆盖喀什至哈尔滨，并覆盖东北/华北平原、内蒙古/青藏/黄土/云贵高原、塔里木/准噶尔/关中/四川盆地、长江流域、东南沿海、珠三角与热带海岛。原 GDP 清单保留为历史资料，不再驱动构建。

## 4. 验证结果

- JavaScript 语法：通过。
- Python 编译：通过。
- `phase1-ui`：代表城市覆盖矩阵 4/4、界面/来源语义 6/6，共 10/10 通过。
- `phase0` 回归/参考规律：全部通过。
- `index.html` 与 `web/latest/v2.0-alpha.html`：SHA-1 一致。
- 数据完整性：16 城 × 12 月 = 192 条，所有记录覆盖率 100%，PM2.5 不大于 PM10。
- 数据范围：温度 −17.11–32.15°C、RH 25.19%–88.26%、PM2.5 5.09–130.24 µg/m³、PM10 5.51–559.87 µg/m³、风速 1.01–5.26 m/s、气压 605.55–1026.72 hPa。
- 浏览器实际验证：16 城选择完整；三亚 1 月与哈尔滨 1 月切换、来源卡、质量标志和数值联动通过；控制台无错误。
- 保存/加载字段已通过静态集成门禁；截图 OCR 未启用，因为公开 API 直接获取成功。

## 5. 完成清单

- [x] 用户确认采用 Copernicus/ECMWF 权威再分析替代源。
- [x] 冻结 16 个代表城市、地形/气候说明、行政代码和取点坐标。
- [x] 完成 ERA5/EAC4 官方请求、转换、单位换算和来源披露。
- [x] 建立 Open-Meteo 公开交付路径，规避个人令牌阻塞。
- [x] 生成并验证正式 `monthly.json` 的 192 条记录。
- [x] 城市选择框扩展为 16 个代表城市并完成浏览器验证。
- [x] 明确披露 PM 为 CAMS Global 预报归档，未标成 EAC4 或站点实测。

## 6. 文件级变动清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `index.html`、`web/latest/v2.0-alpha.html` | 修改 | 数据模式、手动边界、来源展示、保存/录制/CSV 字段 |
| `data/weather/2025/README.md` | 新增 | 权威来源、访问边界和导入流程 |
| `data/weather/2025/schema.json` | 新增 | 192 条代表城市目标数据 Schema |
| `data/weather/2025/sources.json` | 新增 | ERA5/EAC4 来源、DOI、处理方法、许可状态和模型限制 |
| `data/economy/city-gdp-top100-2025.sources.json` | 新增 | GDP 排名核验规则和当前状态 |
| `scripts/build/build_weather_2025.py` | 新增 | 验证后注入两个 HTML 入口 |
| `scripts/build/build_city_gdp_top100_2025.py` | 新增 | 从冻结榜单和行政边界生成100城清单 |
| `scripts/build/fetch_copernicus_weather_2025.py` | 新增 | 下载 ERA5/EAC4、最近网格取点并生成192条月表 |
| `scripts/build/fetch_open_meteo_weather_2025.py` | 新增 | 公开 API 下载 ERA5/CAMS Global、缓存并生成192条月表 |
| `scripts/validation/validate_weather_ui.py` | 新增 | Phase 1 界面、零值、来源字段和入口同步门禁 |
| `scripts/validation/validate_representative_cities.py` | 新增 | 16 城唯一性、经纬跨度、地形/气候多样性和锚点门禁 |
| `scripts/validation/run_validation.py` | 修改 | 增加 `phase1-ui` profile |

## 7. 给下一个 AI 工具的交接

- 不要把武汉旧值复制 100 份，也不要用固定城市系数生成“2025再分析”。
- 当前 PM 已使用 CAMS Global 预报归档，必须持续标记为 `forecast_archive`，不得改写为 EAC4 或站点观测。
- 更新数据时先重新生成 `monthly.json`，运行验证，再运行构建脚本；不要直接编辑 HTML 大数组。
- `WEATHER_2025_BUNDLE_START/END` 是构建注入边界。
- Phase 1 已完成；Phase 2 的统一物理引擎与守恒修复是下一阶段。

## 8. 参考资料

- 中国气象数据网：<https://m.data.cma.cn/data/cdcindex/cid/6d1b5efbdcbf9a58.html>
- 生态环境部城市空气质量月报：<https://www.mee.gov.cn/hjzl/dqhj/cskqzlzkyb/>
- 国家统计局城市发展报告：<https://www.stats.gov.cn/sj/sjjd/202606/t20260603_1963868.html>
- ERA5 月平均单层再分析：<https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-monthly-means>
- CAMS EAC4 月平均再分析：<https://ads.atmosphere.copernicus.eu/datasets/cams-global-reanalysis-eac4-monthly>
- EAC4 文档：<https://confluence.ecmwf.int/spaces/CKB/pages/83395896/CAMS%2BReanalysis%2Bdata%2Bdocumentation>
- Open-Meteo Historical Weather API：<https://open-meteo.com/en/docs/historical-weather-api>
- Open-Meteo Air Quality API：<https://open-meteo.com/en/docs/air-quality-api>
