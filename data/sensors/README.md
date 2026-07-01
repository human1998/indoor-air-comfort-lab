# 传感器接入协议说明

本目录用于存放传感器实时采集数据（Phase 5 功能，当前暂不使用）。

## 支持的接入方式

### 方式一：HTTP Polling

设备每隔固定时间（如 10s）向本地或公网地址推送数据：

```json
POST /api/sensor-data
{
  "device_id": "sensor-001",
  "timestamp": 1719744000,
  "temp": 27.3,
  "humidity": 65,
  "pm25": 18,
  "co2": 890,
  "pressure_diff": 8.5
}
```

### 方式二：MQTT over WebSocket

- Broker 地址：本地 Mosquitto 或云端 MQTT 服务
- Topic 格式：`room/{room_id}/sensors`
- 消息格式：同上 JSON 结构

### 支持的传感器型号（建议）

| 品牌 | 型号 | 支持参数 |
|------|------|---------|
| 青萍 | CGS1 | 温度、湿度、CO₂、PM2.5 |
| 小米 | MJWSD05MMC | 温度、湿度 |
| 君盟 | ZMAi-90 | PM2.5、CO₂、温湿度 |

## 数据文件格式

存储在本目录的历史数据文件格式：

```
{YYYY-MM-DD}_{device_id}.json
```

---

_传感器功能对应需求：REQ-17（传感器接入，Phase 5）_
